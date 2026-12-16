#!/usr/bin/env python3
"""
AndroMedia · Otomatik yüz tarama (GitHub Actions üzerinde çalışır)

- index.html içindeki ALBUMLER listesinden Drive klasörlerini bulur (alt klasörler dahil).
- Daha önce taranmış fotoğrafları atlar, sadece yenileri tam çözünürlükte tarar.
- Drive'dan silinmiş fotoğrafların izlerini dosyadan çıkarır.
- Sonucu sitedeki "Beni bul" özelliğinin okuduğu yuzler.json dosyasına yazar.

Yüz izleri, sitedeki tarayıcı modeliyle (face-api) uyumlu 128 sayılık dlib izleridir.
"""
import base64, io, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import requests
from PIL import Image, ImageOps

try:
    import pillow_heif  # iPhone HEIC fotoğrafları için
    pillow_heif.register_heif_opener()
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'yuzler.json')
KEY = os.environ.get('DRIVE_KEY', '').strip()
API = os.environ.get('DRIVE_API_BASE', 'https://www.googleapis.com/drive/v3')
MAX_SIDE = int(os.environ.get('MAX_SIDE', '2400'))       # tarama çözünürlüğü (uzun kenar)
TIME_BUDGET = float(os.environ.get('TIME_BUDGET_MIN', '300')) * 60  # süre dolarsa kaydedip bir sonraki çalışmada devam eder
MIN_FACE = 22                                              # bundan küçük yüzler (piksel) atlanır
IMG_MIME = re.compile(r'^image/(jpeg|png|webp|heic|heif)')

S = requests.Session()


def log(*a):
    print(*a, flush=True)


def q8(vec):
    """face-api tarafıyla aynı biçim: x400, int8, base64"""
    a = np.clip(np.round(np.asarray(vec, dtype=np.float32) * 400), -127, 127).astype(np.int8)
    return base64.b64encode(a.tobytes()).decode('ascii')


def read_config():
    html = open(INDEX, encoding='utf-8').read()
    a = html.find('var ALBUMLER = [')
    b = html.find('\n];', a)
    if a < 0 or b < 0:
        sys.exit('index.html içinde ALBUMLER listesi bulunamadı.')
    block = re.sub(r'/\*[\s\S]*?\*/', '', html[a:b])
    roots = []
    for fid in re.findall(r'drive\.google\.com/drive/folders/([\w-]{10,})', block):
        if fid not in roots:
            roots.append(fid)
    return roots


def api_get(path, params):
    params = dict(params, key=KEY, supportsAllDrives='true')
    for attempt in range(5):
        r = S.get(f'{API}/{path}', params=params, timeout=60)
        if r.status_code in (429, 500, 502, 503):
            time.sleep(2 ** attempt)
            continue
        if not r.ok:
            raise RuntimeError(f'Drive API {r.status_code}: {r.text[:300]}')
        return r.json()
    raise RuntimeError('Drive API yanıt vermedi')


def folder_name(fid):
    try:
        return api_get(f'files/{fid}', {'fields': 'name'}).get('name') or fid
    except Exception:
        return fid


def list_all(fid, path, folders, out, seen_folders):
    if fid in seen_folders:
        return
    seen_folders.add(fid)
    folders[fid] = path
    token = None
    subs = []
    while True:
        p = {'q': f"'{fid}' in parents and trashed=false", 'pageSize': 1000,
             'fields': 'nextPageToken,files(id,name,mimeType,thumbnailLink)',
             'includeItemsFromAllDrives': 'true'}
        if token:
            p['pageToken'] = token
        j = api_get('files', p)
        for f in j.get('files', []):
            if f['mimeType'] == 'application/vnd.google-apps.folder':
                subs.append(f)
            elif IMG_MIME.match(f['mimeType']):
                out[f['id']] = {'n': f['name'], 'p': fid, 'th': f.get('thumbnailLink')}
        token = j.get('nextPageToken')
        if not token:
            break
    for s in subs:
        list_all(s['id'], f"{path} › {s['name']}", folders, out, seen_folders)


def fetch_image(sess, fid, thumb, key, api, max_side):
    """Önce Drive'ın büyük önizlemesini indir (hızlı, kota harcamaz), olmazsa orijinal dosyayı."""
    import random
    errs = []
    if thumb:
        u = re.sub(r'=s\d+(-[a-z0-9-]+)?$', f'=s{max_side}', thumb)
        for attempt in range(3):
            try:
                r = sess.get(u, timeout=60)
                if r.ok and r.headers.get('content-type', '').startswith('image/') and len(r.content) > 2000:
                    return r.content, None
                errs.append(f'önizleme {r.status_code}')
                if r.status_code not in (429, 500, 502, 503):
                    break
            except Exception as e:
                errs.append(f'önizleme {type(e).__name__}')
            time.sleep(1 + attempt + random.random())
    for attempt in range(6):
        try:
            r = sess.get(f'{api}/files/{fid}', params={'alt': 'media', 'key': key, 'supportsAllDrives': 'true'}, timeout=180)
            if r.ok:
                return r.content, None
            reason = ''
            try:
                reason = r.json()['error']['errors'][0].get('reason', '')
            except Exception:
                pass
            errs.append(f'{r.status_code} {reason}'.strip())
            # kota/yoğunluk hatalarında bekleyip yeniden dene; diğerlerinde vazgeç
            if r.status_code in (429, 500, 502, 503) or reason in ('rateLimitExceeded', 'userRateLimitExceeded', 'backendError'):
                time.sleep(min(60, 2 ** attempt) + random.random() * 2)
                continue
            break
        except Exception as e:
            errs.append(type(e).__name__)
            time.sleep(2 + attempt)
    return None, ', '.join(dict.fromkeys(errs)) or 'bilinmeyen hata'


def scan_one(args):
    """Ayrı süreçte çalışır: indir → döndür → küçült → yüzleri bul → izleri çıkar."""
    fid, thumb, key, api, max_side = args
    import face_recognition as fr
    sess = requests.Session()
    data, err = fetch_image(sess, fid, thumb, key, api, max_side)
    if data is None:
        return fid, None, f'indirilemedi ({err})'
    try:
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im).convert('RGB')
        s = min(1.0, max_side / max(im.size))
        if s < 1:
            im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        arr = np.asarray(im)
        # küçük yüzleri de yakalamak için: görüntü küçükse 2 kat büyüterek ara
        ups = 2 if max(im.size) <= 1600 else 1
        locs = fr.face_locations(arr, number_of_times_to_upsample=ups, model='hog')
        locs = [l for l in locs if (l[2] - l[0]) >= MIN_FACE and (l[1] - l[3]) >= MIN_FACE]
        encs = fr.face_encodings(arr, locs, num_jitters=3, model='large') if locs else []
        return fid, [q8(e) for e in encs], None
    except Exception as e:
        return fid, None, f'okunamadı: {e}'


def main():
    t0 = time.time()
    if not KEY:
        sys.exit('DRIVE_KEY tanımlı değil (GitHub → Settings → Secrets and variables → Actions).')
    roots = read_config()
    if not roots:
        log('ALBUMLER listesinde Drive klasörü yok, yapılacak bir şey yok.'); return
    db = {'v': 1, 't': '', 'folders': {}, 'f': {}}
    if os.path.exists(OUT):
        try:
            db = json.load(open(OUT, encoding='utf-8'))
            db.setdefault('folders', {}); db.setdefault('f', {})
        except Exception:
            log('Uyarı: mevcut yuzler.json okunamadı, baştan oluşturulacak.')

    folders, files, seen_folders = {}, {}, set()
    for r in roots:
        list_all(r, folder_name(r), folders, files, seen_folders)
    log(f'{len(roots)} albüm klasörü · {len(folders)} klasör · {len(files)} fotoğraf')

    removed = [k for k in db['f'] if k not in files]
    for k in removed:
        del db['f'][k]
    for k, v in files.items():  # isim/klasör değişikliklerini güncelle
        if k in db['f']:
            db['f'][k]['n'] = v['n']; db['f'][k]['p'] = v['p']
    db['folders'] = folders
    todo = [k for k in files if k not in db['f']]
    log(f'Silinen: {len(removed)} · taranacak yeni fotoğraf: {len(todo)}')

    changed = bool(removed)
    if todo:
        workers = max(1, os.cpu_count() or 2)
        done = faces = 0
        failed = []
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(scan_one, (fid, files[fid].get('th'), KEY, API, MAX_SIDE)): fid for fid in todo}
            for fu in as_completed(futs):
                fid, d, err = fu.result()
                done += 1
                if err:
                    log(f'  ⚠ {files[fid]["n"]}: {err}')
                else:
                    db['f'][fid] = {'p': files[fid]['p'], 'n': files[fid]['n'], 'd': d}
                    faces += len(d); changed = True
                if done % 20 == 0 or done == len(todo):
                    el = time.time() - t0
                    log(f'  {done}/{len(todo)} · {faces} yüz · {el/60:.1f} dk')
                if err:
                    failed.append(fid)
                if time.time() - t0 > TIME_BUDGET:
                    log('Süre sınırına gelindi; kalanlar bir sonraki çalışmada taranacak.')
                    for f in futs:
                        f.cancel()
                    break
    if todo and failed and time.time() - t0 < TIME_BUDGET:
        log(f'İndirilemeyen {len(failed)} fotoğraf yavaşça yeniden deneniyor…')
        time.sleep(30)
        ok = 0
        with ProcessPoolExecutor(max_workers=2) as ex:
            for fid, d, err in ex.map(scan_one, [(f, files[f].get('th'), KEY, API, MAX_SIDE) for f in failed]):
                if err:
                    log(f'  ✗ {files[fid]["n"]}: {err}')
                else:
                    db['f'][fid] = {'p': files[fid]['p'], 'n': files[fid]['n'], 'd': d}; ok += 1; changed = True
        log(f'  Yeniden denemede {ok}/{len(failed)} fotoğraf alındı. Kalanlar bir sonraki çalışmada tekrar denenecek.')
    if changed or not os.path.exists(OUT):
        db['t'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(db, fh, ensure_ascii=False, separators=(',', ':'))
        total = sum(len(v.get('d', [])) for v in db['f'].values())
        log(f'✓ yuzler.json yazıldı: {len(db["f"])} fotoğraf, {total} yüz izi ({os.path.getsize(OUT)//1024} KB)')
    else:
        log('✓ Değişiklik yok.')


if __name__ == '__main__':
    main()
