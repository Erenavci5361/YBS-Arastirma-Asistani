# Tarama kaydı

- Başlangıç: 2026-11-15T18:17:23+03:00  ·  Bitiş: 2026-11-15T18:17:23+03:00
- Yeni ağ isteği: 0  ·  Önbellekten: 13  ·  Tekil kayıt: 211  ·  Havuza alınan: 211  ·  Havuz dışı: 0  ·  Tekrar birleşen: 181

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | openalex | en | `"self-service business intelligence" AND (decision OR "decision-making" OR "decision making")` | search.title_and_abstract | 2015–2026 | 33 | 33 | 0.001 | 2026-11-15T18:16:26+03:00 (önbellek) | SSBI ve karar verme (çekirdek) |
| Q02 | openalex | en | `("self-service analytics" OR "self-service BI") AND (decision OR "decision-making" OR "decision making")` | search.title_and_abstract | 2015–2026 | 73 | 73 | 0.001 | 2026-11-15T18:16:30+03:00 (önbellek) | Eş anlamlı terimlerle karar verme |
| Q03 | openalex | en | `("self-service business intelligence" OR "self-service BI" OR "self-service analytics") AND ("data literacy" OR governance)` | search.title_and_abstract | 2015–2026 | 59 | 59 | 0.001 | 2026-11-15T18:16:31+03:00 (önbellek) | Düzenleyici değişkenler: veri okuryazarlığı / yönetişim |
| Q04 | openalex | en | `("self-service business intelligence" OR "self-service BI" OR "self-service analytics") AND (autonomy OR empowerment OR "end user" OR "end-user")` | search.title_and_abstract | 2015–2026 | 37 | 37 | 0.001 | 2026-11-15T18:16:32+03:00 (önbellek) | Kullanıcı özerkliği |
| Q05 | openalex | en | `"business intelligence" AND ("decision quality" OR "decision speed" OR "decision-making speed")` | search.title_and_abstract | 2015–2026 | 123 | 25 | 0.001 | 2026-11-15T16:25:55+03:00 (önbellek) | BI ve karar kalitesi/hızı (SSBI'ye genelleme için bağlam) |
| Q06 | openalex | tr | `"self-servis iş zekası" OR "self servis iş zekası" OR "self-service iş zekası" OR "kendi kendine hizmet iş zekası"` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-11-15T16:26:11+03:00 (önbellek) | Türkçe SSBI |
| Q07 | openalex | tr | `"iş zekası" AND ("karar verme" OR "karar alma" OR "karar destek")` | search.title_and_abstract | 2015–2026 | 13 | 13 | 0.001 | 2026-11-15T16:26:12+03:00 (önbellek) | Türkçe BI ve karar verme |
| Q08 | crossref | en | `self-service business intelligence decision making data literacy governance` | query.bibliographic | 2015–2026 | 3138571 | 20 | 0.0 | 2026-11-15T16:26:15+03:00 (önbellek) | Crossref ile çapraz keşif (bibliyografik eşleşme; Boolean desteklemez) |
| Q09 | crossref | tr | `self servis iş zekası karar verme` | query.bibliographic | 2015–2026 | 573175 | 20 | 0.0 | 2026-11-15T16:26:20+03:00 (önbellek) | Crossref Türkçe (DergiPark DOI'leri dahil) |
| Q10 | openalex | en | `"self-service business intelligence" OR "self-service BI"` | search.title_and_abstract | 2005–2014 | 12 | 10 | 0.001 | 2026-11-15T16:26:25+03:00 (önbellek) | 2015 öncesi temel kaynak adayları (ayrı işaretlenir) |
| Q11 | openalex | tr | `("self servis" OR "self-servis" OR "selfservis" OR "öz hizmet" OR "kendi kendine" OR "self-service") AND ("iş zekası" OR "iş zekâsı" OR "analitik" OR "raporlama")` | search.title_and_abstract | 2015–2026 | 16 | 16 | 0.001 | 2026-11-15T18:16:33+03:00 (önbellek) | Türkçe SSBI terim varyasyonları (Q06'nın 0 sonucu sonrası) |
| Q12 | openalex | tr | `("iş zekası" OR "iş zekâsı" OR "iş analitiği" OR "Power BI") AND ("veri okuryazarlığı" OR "veri yönetişimi" OR "son kullanıcı" OR "karar kalitesi" OR "karar hızı")` | search.title_and_abstract | 2015–2026 | 1 | 1 | 0.001 | 2026-11-15T18:16:34+03:00 (önbellek) | Türkçe BI + okuryazarlık/yönetişim/karar sonucu |
| Q13 | openalex | en | `"self-service business intelligence" OR "self-service analytics" OR "self-service BI" OR "Power BI"` | search.title_and_abstract | 2015–2026 | 22 | 22 | 0.001 | 2026-11-15T18:16:36+03:00 (önbellek) | Türkiye adresli yazarların İngilizce SSBI/Power BI çalışmaları |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- Q08: desen ['self[- ]?serv'] → 18 kayıt elendi, 2 kaldı
- Q09: desen ['self[- ]?servis?', 'iş zek[aâ]s', 'is zekas', 'business intelligence'] → 19 kayıt elendi, 1 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-11-15T18:31:49+03:00 → 2026-11-15T18:31:51+03:00
- Crossref DOI sorgusu: 0 · DOAJ dergi sorgusu: 0 · OA bağlantı kontrolü: 3 · önbellekten: 95

## Kaynak verisindeki notlar (uygulanmadı)
- Q01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q04: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q05: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q06: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q07: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q10: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q11: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q12: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- Q13: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
