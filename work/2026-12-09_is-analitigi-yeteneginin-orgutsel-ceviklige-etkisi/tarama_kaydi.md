# Tarama kaydı

- Başlangıç: 2026-12-08T20:06:43+03:00  ·  Bitiş: 2026-12-08T20:07:04+03:00
- Yeni ağ isteği: 9  ·  Önbellekten: 0  ·  Tekil kayıt: 162  ·  Havuza alınan: 162  ·  Havuz dışı: 0  ·  Tekrar birleşen: 52

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| O01 | openalex | en | `("business analytics capability" OR "business analytics capabilities" OR "big data analytics capability" OR "data analytics capability") AND ("organizational agility" OR "organisational agility" OR "enterprise agility" OR "operational agility")` | search.title_and_abstract | 2015–2026 | 23 | 23 | 0.001 | 2026-12-08T20:06:43+03:00 | Çekirdek: analitik yeteneği ve örgütsel çeviklik arasındaki ilişki |
| O02 | openalex | en | `("business analytics" OR "big data analytics" OR "data analytics") AND ("organizational agility" OR "organisational agility" OR "strategic agility") AND ("dynamic capabilities" OR "dynamic capability" OR "absorptive capacity" OR "sensing capability")` | search.title_and_abstract | 2015–2026 | 55 | 55 | 0.001 | 2026-12-08T20:06:46+03:00 | Aracı mekanizma adayı: dinamik yetenekler, algılama ve özümseme kapasitesi |
| O03 | openalex | en | `("business analytics" OR "business intelligence" OR "data analytics" OR "big data analytics") AND ("organizational agility" OR "organisational agility" OR "enterprise agility") AND ("information quality" OR "data quality" OR "decision quality" OR "knowledge management")` | search.title_and_abstract | 2015–2026 | 53 | 53 | 0.001 | 2026-12-08T20:06:48+03:00 | Aracı mekanizma adayı: bilgi kalitesi ve bilgi kullanımı |
| O04 | openalex | en | `("analytics capability" OR "analytics capabilities" OR "business intelligence capability") AND ("organizational agility" OR "organisational agility" OR "strategic agility" OR "operational agility") AND (mediation OR mediator OR mediating OR "indirect effect" OR "systematic review")` | search.title_and_abstract | 2015–2026 | 42 | 42 | 0.001 | 2026-12-08T20:06:49+03:00 | Aracılığı açıkça sınayan çalışmalar ve ayrı etiketlenecek sistematik derlemeler |
| O05 | openalex | tr | `("iş analitiği" OR "veri analitiği" OR "büyük veri analitiği" OR "iş zekâsı") AND ("örgütsel çeviklik" OR "organizasyonel çeviklik" OR "stratejik çeviklik")` | search.title_and_abstract | 2015–2026 | 0 | 0 | 0.001 | 2026-12-08T20:06:52+03:00 | Türkçe terimlerle çekirdek ilişki |
| C01 | crossref | en | `business analytics capability organizational agility empirical` | query.bibliographic | 2015–2026 | 879400 | 20 | 0.0 | 2026-12-08T20:06:53+03:00 | Çekirdek ilişkide Crossref alternatif keşif |
| C02 | crossref | en | `big data analytics capability dynamic capabilities organizational agility mediation information quality` | query.bibliographic | 2015–2026 | 201956 | 20 | 0.0 | 2026-12-08T20:06:56+03:00 | İki aracı mekanizma için alternatif keşif |
| C03 | crossref | tr | `iş analitiği büyük veri analitiği örgütsel çeviklik dinamik yetenekler` | query.bibliographic | 2015–2026 | 16279 | 20 | 0.0 | 2026-12-08T20:06:58+03:00 | Türkçe kapsam için Crossref taraması |
| C04 | crossref | en | `organizational agility dynamic capabilities information technology sensing responding` | query.bibliographic | 1995–2014 | 1508462 | 20 | 0.0 | 2026-12-08T20:07:01+03:00 | Temel kavram ve ölçekler. Ana ampirik kanıttan ayrı değerlendirilir. |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- C01: desen ['agil'] → 4 kayıt elendi, 16 kaldı
- C02: desen ['agil'] → 10 kayıt elendi, 10 kaldı
- C03: desen ['çevik', 'cevik', 'agil'] → 20 kayıt elendi, 0 kaldı
- C04: desen ['agil', 'dynamic capabilit'] → 5 kayıt elendi, 15 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-12-08T20:09:35+03:00 → 2026-12-08T20:12:14+03:00
- Crossref DOI sorgusu: 48 · DOAJ dergi sorgusu: 70 · OA bağlantı kontrolü: 24 · önbellekten: 0
- Hata: A72 crossref: 404 Not Found <https://api.crossref.org/works/10.13106/jafeb.2021.vol8.no5.0897>
- Hata: A81 crossref: 404 Not Found <https://api.crossref.org/works/10.5281/zenodo.21610320>
- Hata: A104 crossref: 404 Not Found <https://api.crossref.org/works/10.5281/zenodo.20845354>

## Kaynak verisindeki notlar (uygulanmadı)
- O01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O04: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O05: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
