# AndroMedia · Etkinlik Fotoğraf ve Video Ekibi

**MUN, çalıştay, konser, zirve, kongre ve gala etkinlikleri için fotoğrafçılık, video & kurgu, canlı sosyal medya paylaşımı ve etkinlik IT desteği.**

Canlı site: **https://andromediapr.github.io/andromedia/**

---

## AndroMedia nedir?

AndroMedia; üniversite kulüpleri, kurumlar ve etkinlik düzenleyicileri için çalışan bir etkinlik medya ekibidir. Etkinliğin başında, sırasında ve sonrasında medya sürecinin tamamını ya da ihtiyacınız olan bölümünü üstlenir:

- **Etkinlik fotoğraf çekimi** — MUN, çalıştay, konser, zirve, gala; çekim, renk düzenleme ve dijital teslimat
- **Video çekimi ve kurgu** — aftermovie, tanıtım filmi, dikey Reels/Shorts içerikleri
- **Canlı sosyal medya paylaşımı** — etkinlik devam ederken anlık hikâye, gönderi ve içerik üretimi
- **Etkinlik IT desteği** — etkinlik web sitesi, başvuru/kayıt formları, ekran-sunum düzeni ve teknik altyapı

Teklif ve iletişim: **andromedia.pr@gmail.com** · **+90 546 954 11 05** · [Instagram @andromedia.official](https://www.instagram.com/andromedia.official)

---

## Bu depoda ne var?

Depo, yayındaki sitenin dağıtım paketini içerir:

| Dosya | Açıklama |
| --- | --- |
| `index.html` | Tek dosyada çalışan sitenin tamamı (HTML + CSS + JS + gömülü görseller) |
| `fotograflama.html`, `video-kurgu.html`, `canli-paylasim.html`, `etkinlik-it.html` | Hizmet sayfaları (SEO) |
| `referanslar.html` | Vaka / referans sayfası |
| `404.html`, `tesekkurler.html`, `yuz-tarama.html` | Yardımcı ve arama motoruna kapalı sayfalar |
| `gizlilik.html`, `kullanim-kosullari.html` | Yasal metinler |
| `robots.txt`, `sitemap.xml` | Arama motoru yönlendirmeleri |
| `logo.png`, `og-image.jpg`, `favicon*`, `icon-*` | Marka görselleri ve sosyal medya kartları |
| `tools/yuz_tara.py`, `yuzler.json` | "Beni bul" yüz eşleştirme taramasının betiği ve verisi |
| `OKU-BENI.txt` | GitHub'a yükleme adımları ve notlar |

### Site özellikleri

- Tek `index.html` dosyası: harici CDN dışında ek yapı/derleme gerektirmez.
- **Türkçe / İngilizce** dil geçişi (TR/EN düğmesi, sayfa yenilenmeden).
- **Açık / koyu tema**, `lite` mod ve `prefers-reduced-motion` desteği.
- **AndroMedia OS** görünümü: site içinde ikinci bir masaüstü tarzı katman.
- **Androzeka**: sayfadaki bilgilere göre yanıt veren asistan.
- **Kar Topu Atışı**: yılbaşı temalı mini oyun (klavye, fare ve dokunmatik destekli).
- **Beni bul**: etkinlik fotoğraflarında yüz taramasıyla fotoğraf arama.
- Başvuru ve iletişim formları: birincil kanal FormSubmit AJAX, yedek Google Form.

---

## Yerel önizleme

Depoyu indirdikten sonra kök klasörde basit bir HTTP sunucusu çalıştırın:

```bash
python -m http.server 8765 --bind 127.0.0.1
```

Tarayıcıda `http://127.0.0.1:8765/index.html` adresini açın.
(`favicon` ve `yuzler.json` isteklerinin 404 dönmesi kök klasörde beklenen bir durumdur; bu dosyalar `andromedia-main/` içindedir.)

---

## Arama motoru (SEO) notları

- `index.html` başlığında canonical, Open Graph, Twitter Card, `Organization`/`ProfessionalService`, `WebSite`, `WebPage` ve `FAQPage` (SSS) yapılandırılmış verileri bulunur.
- `fotograflama.html`, `video-kurgu.html`, `canli-paylasim.html`, `etkinlik-it.html` hizmet sayfaları; her biri `Service` + `WebPage` + `BreadcrumbList` JSON-LD'si taşır.
- `referanslar.html` gerçek vaka çalışmasını listeler.
- `sitemap.xml` ana sayfa, dört hizmet sayfası, referans ve iki yasal sayfayı listeler.
- `robots.txt`; `tesekkurler.html`, `yuz-tarama.html` ve `yuzler.json` yollarını taramaya kapatır.
- `google*.html` dosyası Search Console mülkiyet doğrulaması içindir.
- `GOATCOUNTER` sabiti `index.html` içinde boştur; ücretsiz GoatCounter hesabı açıldığında kullanıcı adı yazılarak çerezsiz trafik ölçümü etkinleştirilebilir.

---

## English

**AndroMedia** is an event media crew providing photography, video production & editing, live social media coverage and event IT support for MUN conferences, workshops, concerts, summits, congresses and galas in Türkiye.

- **Photography** — event coverage, color editing, digital delivery
- **Video & editing** — aftermovies, promo films, vertical reels/shorts
- **Live social media** — real-time stories and posts during the event
- **Event IT** — event websites, registration forms, screen and presentation setup

The site is a single self-contained `index.html` with Turkish/English switching, light/dark themes and no build step. Contact: **andromedia.pr@gmail.com** · **+90 546 954 11 05**.

## Keywords

`etkinlik fotoğrafçılığı`, `etkinlik fotoğrafçısı`, `MUN fotoğraf çekimi`, `konser fotoğrafçılığı`, `video kurgu`, `tanıtım filmi`, `aftermovie`, `canlı sosyal medya paylaşımı`, `zirve ve gala medya ekibi`, `Ankara etkinlik fotoğrafçısı`, `event photography`, `video production`, `medya ekibi`
