# Tarama kaydı

- Başlangıç: 2026-12-18T00:14:05+03:00  ·  Bitiş: 2026-12-18T00:14:10+03:00
- Yeni ağ isteği: 4  ·  Önbellekten: 0  ·  Tekil kayıt: 33  ·  Havuza alınan: 33  ·  Havuz dışı: 0  ·  Tekrar birleşen: 5

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| O01 | openalex | en | `"algorithmic hiring" AND ("perceived fairness" OR "AI in recruitment" OR "human oversight")` | search.title_and_abstract | 2015–2026 | 18 | 18 | 0.001 | 2026-12-18T00:14:05+03:00 | Çekirdek kavram + diğer anahtar ifadeler (kural tabanlı) |
| O02 | openalex | en | `"algorithmic hiring" AND "perceived fairness" AND "AI in recruitment"` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-12-18T00:14:07+03:00 | İlk üç anahtar ifadenin kesişimi (daraltılmış, kural tabanlı) |
| C01 | crossref | en | `algorithmic hiring perceived fairness AI in recruitment human oversight` | query.bibliographic | 2015–2026 | 1381928 | 20 | 0.0 | 2026-12-18T00:14:08+03:00 | Crossref alternatif keşif (kural tabanlı) |
| O03 | openalex | tr | `"algoritmik işe alım" AND ("algılanan adalet" OR "yapay zekâ etiği")` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-12-18T00:14:09+03:00 | Türkçe anahtar ifadeler (kural tabanlı) |

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-12-18T00:14:10+03:00 → 2026-12-18T00:16:48+03:00
- Crossref DOI sorgusu: 28 · DOAJ dergi sorgusu: 43 · OA bağlantı kontrolü: 17 · önbellekten: 0

## Kaynak verisindeki notlar (uygulanmadı)
- O01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
