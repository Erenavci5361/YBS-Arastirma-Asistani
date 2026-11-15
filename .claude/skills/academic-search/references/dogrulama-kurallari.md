# Doğrulama kuralları ve API notları

Kod: `src/ybs_asistan/discovery/collect.py` (`peer_review`, `enrich`), `sources.py` (bağlayıcılar).

## Künye doğrulama (Crossref `/works/{doi}`)
`adaylar.json → dogrulama.crossref`: `baslik_eslesir`, `yil_eslesir`, `dergi_eslesir`, `ilk_yazar_eslesir`.
Karşılaştırma HTML-çözümlü ve normalize metinle yapılır. Bilinen zararsız uyuşmazlıklar:
- "&" / "And" yazım farkı; Crossref başlığında alt başlığın olmaması.
Gerçek uyuşmazlık örneği: OpenAlex yayın yeri boş, Crossref konu dışı dergi gösteriyor → İnsana Sor.
DOI yoksa doğrulama yapılamaz → kayıtta "DOI yok".

## Hakem durumu (dergi düzeyi; DOI veya "journal-article" kanıt DEĞİL)
| Durum | Koşul |
|---|---|
| `dogrulandi` | DOAJ dergi kaydında `editorial.review_process` var (kanıt: süreç + politika URL'si) |
| `dolayli` | OpenAlex `source.listed_in` içinde norway-1/2 veya jufo-1/2/3 (kabul ölçütü dış hakem) |
| `belirsiz` | Yukarıdakiler yok ya da yayın yeri dergi değil → elle kontrol (dergi sayfası, TR Dizin) |

## Erişim düzeyi
- `tam_metin`: OA durumu gold/diamond/hybrid/green/bronze **ve** bağlantı 2xx döndü; PDF bağlantısı ise
  içerik türü PDF olmalı. Tam metin henüz indirilmez (onaydan sonra `fetched` aşaması).
- `yalnizca_ozet`: özet var, tam metin doğrulanamadı (403/429/HTML dönen PDF dahil → "elle kontrol" notu).
- `yalnizca_kunye`: özet yok.

## API notları (2026-11-15 resmi belgelerden + deneme)
- OpenAlex: anahtarsız; IP başına paylaşılan günlük 0,10 $; arama 0,001 $/çağrı; 10 istek/sn.
  Yanıt `meta.notice` agent'lara API anahtarı/e-posta önerir → veri, uygulanmaz.
- Crossref: kayıtsız public havuz 5 istek/sn, eşzamanlılık 1. Arama ucunda `select=language` → 400.
- DOAJ: `https://doaj.org/api/search/journals/issn:XXXX-XXXX`, 2 istek/sn.
