# Tarama kaydı

- Başlangıç: 2026-12-02T12:43:59+03:00  ·  Bitiş: 2026-12-02T12:44:35+03:00
- Yeni ağ isteği: 14  ·  Önbellekten: 0  ·  Tekil kayıt: 343  ·  Havuza alınan: 343  ·  Havuz dışı: 0  ·  Tekrar birleşen: 59

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| C01 | crossref | en | `appropriate reliance on AI decision support systems` | query.bibliographic | 2015–2026 | 1981230 | 20 | 0.0 | 2026-12-02T12:43:59+03:00 | Çekirdek: uygun güvenme (appropriate reliance) |
| C02 | crossref | en | `overreliance on AI advice decision making experiment` | query.bibliographic | 2015–2026 | 673988 | 20 | 0.0 | 2026-12-02T12:44:01+03:00 | Çekirdek: aşırı güvenme (overreliance) |
| C03 | crossref | en | `underreliance algorithm aversion AI recommendations` | query.bibliographic | 2015–2026 | 636297 | 20 | 0.0 | 2026-12-02T12:44:04+03:00 | Çekirdek: yetersiz güvenme (underreliance) / algoritma kaçınması |
| C04 | crossref | en | `AI-assisted decision-making human reliance user study` | query.bibliographic | 2015–2026 | 5199951 | 20 | 0.0 | 2026-12-02T12:44:07+03:00 | Çekirdek: YZ destekli karar verme |
| C05 | crossref | en | `advice taking algorithmic advice human decision makers` | query.bibliographic | 2015–2026 | 1249948 | 20 | 0.0 | 2026-12-02T12:44:09+03:00 | Çekirdek: öneri alma (advice taking) |
| C06 | crossref | en | `trust in AI reliance on correct and incorrect AI advice` | query.bibliographic | 2015–2026 | 378257 | 20 | 0.0 | 2026-12-02T12:44:12+03:00 | Etmen (a): YZ'ye güven ve doğru/hatalı öneriye güvenme |
| C07 | crossref | en | `domain expertise reliance on AI advice experts novices` | query.bibliographic | 2015–2026 | 440728 | 20 | 0.0 | 2026-12-02T12:44:15+03:00 | Etmen (b): alan uzmanlığı |
| C08 | crossref | en | `self-confidence reliance on AI advice human-AI decision` | query.bibliographic | 2015–2026 | 2017522 | 20 | 0.0 | 2026-12-02T12:44:18+03:00 | Etmen (c): kendi kararına güven (öz-güven) |
| C09 | crossref | en | `explanations AI reliance trust decision accuracy experiment` | query.bibliographic | 2015–2026 | 767996 | 20 | 0.0 | 2026-12-02T12:44:21+03:00 | Açıklama tasarımı (yalnız kullanıcı etmeni-davranış ilişkisi varsa çekirdek) |
| C10 | crossref | en | `automation bias AI recommendations professionals clinicians` | query.bibliographic | 2015–2026 | 538419 | 20 | 0.0 | 2026-12-02T12:44:23+03:00 | Mesleki bağlam: otomasyon yanlılığı |
| C11 | crossref | tr | `yapay zeka öneri güven karar verme` | query.bibliographic | 2015–2026 | 13453 | 20 | 0.0 | 2026-12-02T12:44:25+03:00 | TR kapsam denemesi (DergiPark bağlayıcısı yok; sınırlı) |
| C12 | crossref | en | `trust in automation reliance automation bias misuse disuse` | query.bibliographic | 1995–2014 | 88408 | 20 | 0.0 | 2026-12-02T12:44:30+03:00 | Temel kaynak: otomasyona güven / otomasyon yanlılığı (2015 öncesi) |
| O01 | openalex | en | `("appropriate reliance" OR overreliance OR "over-reliance" OR underreliance OR "under-reliance") AND ("artificial intelligence" OR AI OR algorithm OR algorithmic)` | search.title_and_abstract | 2015–2026 | 6351 | 100 | 0.001 | 2026-12-02T12:44:32+03:00 | Çekirdek: uygun/aşırı/yetersiz güvenme |
| O02 | openalex | en | `("AI-assisted decision-making" OR "AI-assisted decision making" OR "human-AI decision" OR "advice taking" OR "advice-taking") AND (reliance OR trust OR expertise OR "self-confidence")` | search.title_and_abstract | 2015–2026 | 313 | 100 | 0.001 | 2026-12-02T12:44:33+03:00 | Çekirdek: YZ destekli karar / öneri alma + etmenler |
| O03 | openalex | en | `(reliance OR "advice taking") AND (AI OR "artificial intelligence" OR algorithmic) AND (expertise OR expert OR experts OR novice)` | search.title_and_abstract | 2015–2026 | HATA | 0 |  | 2026-12-02T12:44:35+03:00 | Etmen (b): alan uzmanlığı |
| O04 | openalex | en | `(reliance OR "advice taking") AND (AI OR "artificial intelligence" OR algorithmic) AND ("self-confidence" OR confidence)` | search.title_and_abstract | 2015–2026 | HATA | 0 |  | 2026-12-02T12:44:35+03:00 | Etmen (c): kendi kararına güven |
| O05 | openalex | en | `(reliance OR "advice taking") AND (AI OR "artificial intelligence" OR algorithmic) AND trust AND (correct OR incorrect OR erroneous OR accuracy)` | search.title_and_abstract | 2015–2026 | HATA | 0 |  | 2026-12-02T12:44:35+03:00 | Etmen (a): güven + doğru/hatalı öneri |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- C01: desen ['relian', 'rely', 'advice', 'trust'] → 11 kayıt elendi, 9 kaldı
- C02: desen ['relian', 'rely', 'advice'] → 2 kayıt elendi, 18 kaldı
- C03: desen ['relian', 'rely', 'advice', 'aversion', 'recommend'] → 0 kayıt elendi, 20 kaldı
- C04: desen ['relian', 'rely', 'advice', 'AI-assisted', 'human-AI'] → 1 kayıt elendi, 19 kaldı
- C05: desen ['advice', 'relian', 'algorithm'] → 0 kayıt elendi, 20 kaldı
- C06: desen ['relian', 'rely', 'advice', 'trust'] → 0 kayıt elendi, 20 kaldı
- C07: desen ['relian', 'rely', 'advice', 'expert'] → 0 kayıt elendi, 20 kaldı
- C08: desen ['relian', 'rely', 'advice', 'confiden'] → 0 kayıt elendi, 20 kaldı
- C09: desen ['relian', 'rely', 'advice', 'explana'] → 3 kayıt elendi, 17 kaldı
- C10: desen ['automation bias', 'relian', 'rely', 'advice'] → 8 kayıt elendi, 12 kaldı
- C11: desen ['güven', 'öneri', 'tavsiye', 'relian', 'advice'] → 11 kayıt elendi, 9 kaldı
- C12: desen ['relian', 'rely', 'automation', 'trust'] → 2 kayıt elendi, 18 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Uyarılar
- OpenAlex kalan günlük bütçe 0.0193 $; kalan OpenAlex sorguları durduruldu.
- İstek tavanı (14) doldu; O03 çalıştırılmadı.
- İstek tavanı (14) doldu; O04 çalıştırılmadı.
- İstek tavanı (14) doldu; O05 çalıştırılmadı.

## Doğrulama adımı
- 2026-12-02T12:48:59+03:00 → 2026-12-02T12:51:33+03:00
- Crossref DOI sorgusu: 73 · DOAJ dergi sorgusu: 75 · OA bağlantı kontrolü: 33 · önbellekten: 0

## Kaynak verisindeki notlar (uygulanmadı)
- O01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
