# Tarama kaydı

- Başlangıç: 2026-11-29T22:51:34+03:00  ·  Bitiş: 2026-11-29T22:51:36+03:00
- Yeni ağ isteği: 1  ·  Önbellekten: 10  ·  Tekil kayıt: 485  ·  Havuza alınan: 485  ·  Havuz dışı: 0  ·  Tekrar birleşen: 116

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | openalex | en | `("generative AI" OR "generative artificial intelligence" OR ChatGPT OR "large language model" OR "large language models") AND trust AND ("intention to use" OR "behavioral intention" OR "behavioural intention" OR "usage intention" OR "continuance intention" OR "adoption intention")` | search.title_and_abstract | 2020–2026 | 429 | 100 | 0.001 | 2026-11-29T22:50:51+03:00 (önbellek) | Çekirdek: üretken YZ + güven + kullanım niyeti (bağlamdan bağımsız; iş bağlamı elemede) |
| Q02 | openalex | en | `("generative AI" OR "generative artificial intelligence" OR ChatGPT OR "large language model" OR Copilot) AND trust AND (employee OR employees OR workplace OR "knowledge workers" OR organizational OR organisational OR professionals)` | search.title_and_abstract | 2020–2026 | 2029 | 100 | 0.001 | 2026-11-29T22:50:54+03:00 (önbellek) | Alt boyut: iş/çalışan bağlamında üretken YZ'ye güven (niyet terimi olmadan) |
| Q03 | openalex | en | `("generative AI" OR ChatGPT OR "large language model") AND trust AND (UTAUT OR "technology acceptance model" OR "unified theory of acceptance")` | search.title_and_abstract | 2020–2026 | 350 | 100 | 0.001 | 2026-11-29T22:50:56+03:00 (önbellek) | Alt boyut: kabul modelleri (TAM/UTAUT) içinde güven |
| Q04 | openalex | en | `("generative AI" OR ChatGPT OR "large language model") AND (trust OR trustworthiness) AND ("perceived risk" OR "algorithm aversion" OR reliance OR overreliance)` | search.title_and_abstract | 2020–2026 | 774 | 100 | 0.001 | 2026-11-29T22:50:57+03:00 (önbellek) | Alt boyut: güven bileşenleri, risk algısı ve dayanma (reliance) |
| Q05 | openalex | en | `"artificial intelligence" AND trust AND ("intention to use" OR "behavioral intention" OR "behavioural intention") AND (employee OR employees OR workplace)` | search.title_and_abstract | 2015–2026 | 22 | 22 | 0.001 | 2026-11-29T22:50:59+03:00 (önbellek) | Bağlam: üretken olmayan iş yeri YZ'sine güven ve kullanım niyeti (genel YZ kanıtı) |
| Q06 | openalex | tr | `("üretken yapay zeka" OR "üretken yapay zekâ" OR ChatGPT OR "büyük dil modeli") AND (güven OR "kullanım niyeti" OR "davranışsal niyet")` | search.title_and_abstract | 2020–2026 | 30 | 30 | 0.001 | 2026-11-29T22:51:00+03:00 (önbellek) | Türkçe çekirdek |
| Q07 | openalex | tr | `"yapay zeka" AND güven AND (niyet OR "kullanım niyeti" OR "davranışsal niyet") AND (çalışan OR çalışanlar OR "iş yeri" OR örgüt)` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-11-29T22:51:01+03:00 (önbellek) | Türkçe bağlam: iş yerinde YZ'ye güven ve niyet |
| Q08 | crossref | en | `trust generative artificial intelligence employees intention to use workplace` | query.bibliographic | 2020–2026 | 1171778 | 20 | 0.0 | 2026-11-29T22:51:03+03:00 (önbellek) | Crossref ile çapraz keşif (bibliyografik eşleşme; Boolean desteklemez) |
| Q09 | crossref | tr | `üretken yapay zeka güven kullanım niyeti çalışan` | query.bibliographic | 2020–2026 | 10705 | 20 | 0.0 | 2026-11-29T22:51:03+03:00 (önbellek) | Crossref Türkçe (DergiPark DOI'leri dahil) |
| Q10 | openalex | en | `"trust in automation" AND (reliance OR use OR "appropriate reliance")` | search.title_and_abstract | 1995–2014 | 46 | 10 | 0.001 | 2026-11-29T22:51:04+03:00 (önbellek) | 2015 öncesi temel kaynak: otomasyona güven (ayrı işaretlenir) |
| Q11 | openalex | en | `("generative AI" OR "generative artificial intelligence" OR ChatGPT OR "large language model" OR Copilot) AND trust AND ("intention to use" OR "behavioral intention" OR "behavioural intention" OR "usage intention" OR "continuance intention" OR "adoption intention" OR adoption) AND (employee OR employees OR workplace OR workers OR "knowledge workers" OR organizational OR organisational OR professionals OR firms)` | search.title_and_abstract | 2020–2026 | 635 | 100 | 0.001 | 2026-11-29T22:51:34+03:00 | Çekirdek + iş bağlamı (Q01 kesintisini telafi) |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- Q08: desen ['trust', 'generative|chatgpt|large language|llm|copilot'] → 1 kayıt elendi, 19 kaldı
- Q09: desen ['g[üu]ven|trust', 'yapay zek|artificial intelligence|chatgpt|generative'] → 0 kayıt elendi, 20 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-11-29T22:57:32+03:00 → 2026-11-29T23:00:26+03:00
- Crossref DOI sorgusu: 48 · DOAJ dergi sorgusu: 66 · OA bağlantı kontrolü: 34 · önbellekten: 0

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

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
