# Tarama kaydı

- Başlangıç: 2026-11-15T16:27:05+03:00  ·  Bitiş: 2026-11-15T16:27:05+03:00
- Yeni ağ isteği: 0  ·  Önbellekten: 10  ·  Tekil kayıt: 113  ·  Havuza alınan: 30  ·  Havuz dışı: 83  ·  Tekrar birleşen: 38

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | openalex | en | `"self-service business intelligence" AND (decision OR "decision-making" OR "decision making")` | search.title_and_abstract | 2015–2026 | 33 | 25 | 0.001 | 2026-11-15T16:25:38+03:00 (önbellek) | SSBI ve karar verme (çekirdek) |
| Q02 | openalex | en | `("self-service analytics" OR "self-service BI") AND (decision OR "decision-making" OR "decision making")` | search.title_and_abstract | 2015–2026 | 75 | 25 | 0.001 | 2026-11-15T16:25:41+03:00 (önbellek) | Eş anlamlı terimlerle karar verme |
| Q03 | openalex | en | `("self-service business intelligence" OR "self-service BI" OR "self-service analytics") AND ("data literacy" OR governance)` | search.title_and_abstract | 2015–2026 | 59 | 25 | 0.001 | 2026-11-15T16:25:44+03:00 (önbellek) | Düzenleyici değişkenler: veri okuryazarlığı / yönetişim |
| Q04 | openalex | en | `("self-service business intelligence" OR "self-service BI" OR "self-service analytics") AND (autonomy OR empowerment OR "end user" OR "end-user")` | search.title_and_abstract | 2015–2026 | 38 | 25 | 0.001 | 2026-11-15T16:25:51+03:00 (önbellek) | Kullanıcı özerkliği |
| Q05 | openalex | en | `"business intelligence" AND ("decision quality" OR "decision speed" OR "decision-making speed")` | search.title_and_abstract | 2015–2026 | 123 | 25 | 0.001 | 2026-11-15T16:25:55+03:00 (önbellek) | BI ve karar kalitesi/hızı (SSBI'ye genelleme için bağlam) |
| Q06 | openalex | tr | `"self-servis iş zekası" OR "self servis iş zekası" OR "self-service iş zekası" OR "kendi kendine hizmet iş zekası"` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-11-15T16:26:11+03:00 (önbellek) | Türkçe SSBI |
| Q07 | openalex | tr | `"iş zekası" AND ("karar verme" OR "karar alma" OR "karar destek")` | search.title_and_abstract | 2015–2026 | 13 | 13 | 0.001 | 2026-11-15T16:26:12+03:00 (önbellek) | Türkçe BI ve karar verme |
| Q08 | crossref | en | `self-service business intelligence decision making data literacy governance` | query.bibliographic | 2015–2026 | 3138571 | 20 | 0.0 | 2026-11-15T16:26:15+03:00 (önbellek) | Crossref ile çapraz keşif (bibliyografik eşleşme; Boolean desteklemez) |
| Q09 | crossref | tr | `self servis iş zekası karar verme` | query.bibliographic | 2015–2026 | 573175 | 20 | 0.0 | 2026-11-15T16:26:20+03:00 (önbellek) | Crossref Türkçe (DergiPark DOI'leri dahil) |
| Q10 | openalex | en | `"self-service business intelligence" OR "self-service BI"` | search.title_and_abstract | 2005–2014 | 12 | 10 | 0.001 | 2026-11-15T16:26:25+03:00 (önbellek) | 2015 öncesi temel kaynak adayları (ayrı işaretlenir) |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- Q08: desen ['self[- ]?serv'] → 18 kayıt elendi, 2 kaldı
- Q09: desen ['self[- ]?servis?', 'iş zek[aâ]s', 'is zekas', 'business intelligence'] → 19 kayıt elendi, 1 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-11-15T16:32:09+03:00 → 2026-11-15T16:32:09+03:00
- Crossref DOI sorgusu: 0 · DOAJ dergi sorgusu: 0 · OA bağlantı kontrolü: 0 · önbellekten: 37

## Kaynak verisindeki notlar (uygulanmadı)
- Q01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q04: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q05: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q06: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q07: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q10: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
