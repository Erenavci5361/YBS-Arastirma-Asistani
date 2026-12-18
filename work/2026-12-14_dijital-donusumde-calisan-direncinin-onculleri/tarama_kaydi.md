# Tarama kaydı

- Başlangıç: 2026-12-13T21:24:38+03:00  ·  Bitiş: 2026-12-13T21:24:38+03:00
- Yeni ağ isteği: 0  ·  Önbellekten: 4  ·  Tekil kayıt: 116  ·  Havuza alınan: 116  ·  Havuz dışı: 0  ·  Tekrar birleşen: 10

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| O01 | openalex | en | `"digital transformation" AND ("resistance to change" OR "change management" OR "employee")` | search.title_and_abstract | 2015–2026 | 12822 | 50 | 0.001 | 2026-12-13T21:12:17+03:00 (önbellek) | Çekirdek kavram + diğer anahtar ifadeler (kural tabanlı) |
| O02 | openalex | en | `"digital transformation" AND "resistance to change" AND "change management"` | search.title_and_abstract | 2015–2026 | 159 | 50 | 0.001 | 2026-12-13T21:12:20+03:00 (önbellek) | İlk üç anahtar ifadenin kesişimi (daraltılmış, kural tabanlı) |
| C01 | crossref | en | `digital transformation resistance to change change management employee` | query.bibliographic | 2015–2026 | 3468892 | 20 | 0.0 | 2026-12-13T21:12:22+03:00 (önbellek) | Crossref alternatif keşif (kural tabanlı) |
| O03 | openalex | tr | `"dijital dönüşüm" AND ("değişime direnç" OR "değişim yönetimi")` | search.title_and_abstract | 2015–2026 | 6 | 6 | 0.001 | 2026-12-13T21:12:23+03:00 (önbellek) | Türkçe anahtar ifadeler (kural tabanlı) |

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-12-13T21:24:38+03:00 → 2026-12-13T21:28:14+03:00
- Crossref DOI sorgusu: 99 · DOAJ dergi sorgusu: 148 · OA bağlantı kontrolü: 86 · önbellekten: 0

## Kaynak verisindeki notlar (uygulanmadı)
- O01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
