# Tarama kaydı

- Başlangıç: 2026-12-11T12:26:52+03:00  ·  Bitiş: 2026-12-11T12:27:15+03:00
- Yeni ağ isteği: 11  ·  Önbellekten: 0  ·  Tekil kayıt: 646  ·  Havuza alınan: 646  ·  Havuz dışı: 0  ·  Tekrar birleşen: 78

| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |
|---|---|---|---|---|---|---|---|---|---|---|
| O01 | openalex | en | `("large language model" OR "large language models" OR LLM OR LLMs OR ChatGPT OR GPT-4 OR "GPT-3.5" OR "generative AI") AND ("qualitative coding" OR "qualitative analysis" OR "qualitative data analysis" OR "thematic analysis" OR "deductive coding" OR "inductive coding")` | search.title_and_abstract | 2020–2026 | 4376 | 100 | 0.001 | 2026-12-11T12:26:52+03:00 | Çekirdek kavram: LLM ile nitel kodlama ve tematik analiz |
| O02 | openalex | en | `("large language model" OR "large language models" OR LLM OR LLMs OR ChatGPT OR GPT-4 OR "generative AI") AND ("intercoder reliability" OR "inter-coder reliability" OR "interrater reliability" OR "inter-rater reliability" OR "intercoder agreement" OR "Cohen kappa" OR kappa OR "Krippendorff")` | search.title_and_abstract | 2020–2026 | 2520 | 100 | 0.001 | 2026-12-11T12:26:54+03:00 | Güvenilirlik boyutu: kodlayıcılar arası uyum ölçümleri (kappa, alfa) |
| O03 | openalex | en | `("large language model" OR "large language models" OR LLM OR LLMs OR ChatGPT OR GPT-4 OR "generative AI") AND ("content analysis" OR "text annotation" OR "text classification" OR annotation) AND ("human coders" OR "human annotators" OR "crowd workers" OR "expert coders" OR "manual coding")` | search.title_and_abstract | 2020–2026 | 242 | 100 | 0.001 | 2026-12-11T12:26:55+03:00 | İnsan kodlayıcılarla doğrudan karşılaştırma (içerik analizi ve metin işaretleme) |
| O04 | openalex | en | `("large language model" OR "large language models" OR LLM OR LLMs OR ChatGPT OR GPT-4 OR "generative AI") AND ("qualitative research" OR "qualitative coding" OR "content analysis" OR "thematic analysis") AND (validity OR validation OR bias OR "reproducibility" OR "replicability" OR hallucination OR consistency)` | search.title_and_abstract | 2020–2026 | 1357 | 100 | 0.001 | 2026-12-11T12:26:57+03:00 | Geçerlik boyutu: geçerlik, yanlılık, tekrarlanabilirlik ve tutarlılık |
| O05 | openalex | en | `("large language model" OR "large language models" OR LLM OR LLMs OR ChatGPT OR GPT-4) AND ("social science" OR "social sciences" OR "political science" OR sociology OR psychology OR "communication research" OR education OR "information systems") AND (coding OR annotation OR "content analysis")` | search.title_and_abstract | 2020–2026 | 2172 | 100 | 0.001 | 2026-12-11T12:26:58+03:00 | Sosyal bilim alanlarına göre uygulama ve yöntem çalışmaları |
| O06 | openalex | tr | `("büyük dil modeli" OR "büyük dil modelleri" OR ChatGPT OR "üretken yapay zeka") AND ("nitel analiz" OR "nitel veri" OR "nitel araştırma" OR "içerik analizi" OR "tematik analiz" OR kodlama OR "kodlayıcılar arası")` | search.title_and_abstract | 2020–2026 | 159 | 100 | 0.001 | 2026-12-11T12:27:00+03:00 | Türkçe literatürde LLM ile nitel analiz ve kodlama |
| C01 | crossref | en | `large language models ChatGPT qualitative coding thematic analysis intercoder reliability human coders comparison` | query.bibliographic | 2020–2026 | 236726 | 20 | 0.0 | 2026-12-11T12:27:01+03:00 | Çekirdek karşılaştırma için alternatif keşif |
| C02 | crossref | en | `ChatGPT GPT-4 text annotation content analysis agreement human annotators social science validity` | query.bibliographic | 2020–2026 | 543627 | 20 | 0.0 | 2026-12-11T12:27:05+03:00 | İçerik analizi ve işaretleme karşılaştırmaları için alternatif keşif |
| C03 | crossref | tr | `büyük dil modelleri ChatGPT nitel veri analizi içerik analizi kodlama güvenirlik` | query.bibliographic | 2020–2026 | 15957 | 20 | 0.0 | 2026-12-11T12:27:08+03:00 | Türkçe çalışmalar için alternatif keşif |
| O07 | openalex | en | `("intercoder reliability" OR "inter-coder reliability" OR "intercoder agreement") AND ("content analysis" OR "qualitative research" OR "qualitative coding")` | search.title_and_abstract | 2000–2014 | 79 | 79 | 0.001 | 2026-12-11T12:27:10+03:00 | 2015 öncesi kodlayıcılar arası güvenirlik ölçütlerinin temel yöntem kaynakları |
| C04 | crossref | en | `intercoder reliability content analysis assessment reporting Krippendorff alpha` | query.bibliographic | 2000–2014 | 1486722 | 20 | 0.0 | 2026-12-11T12:27:12+03:00 | Temel güvenirlik kaynakları için alternatif keşif |

## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)
- C01: desen ['\\b(llms?|large language models?|chatgpt|gpt[\\s\\-–—]*[34]|generative ai)\\b'] → 4 kayıt elendi, 16 kaldı
- C02: desen ['\\b(llms?|large language models?|chatgpt|gpt[\\s\\-–—]*[34]|generative ai)\\b'] → 6 kayıt elendi, 14 kaldı
- C03: desen ['(büyük dil model|chatgpt|üretken yapay zek|\\bllms?\\b|large language model)'] → 18 kayıt elendi, 2 kaldı
- C04: desen ['inter[\\s\\-–—]*(coder|rater)', 'krippendorff'] → 7 kayıt elendi, 13 kaldı

Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır.

## Doğrulama adımı
- 2026-12-11T13:17:42+03:00 → 2026-12-11T13:21:47+03:00
- Crossref DOI sorgusu: 143 · DOAJ dergi sorgusu: 170 · OA bağlantı kontrolü: 113 · önbellekten: 0
- Hata: A188 crossref: 404 Not Found <https://api.crossref.org/works/10.13140/rg.2.2.29936.72963>
- Hata: A348 crossref: 404 Not Found <https://api.crossref.org/works/10.17169/fqs-25.3.4196>
- Hata: A502 crossref: 404 Not Found <https://api.crossref.org/works/10.13140/rg.2.2.33825.77920>

## Kaynak verisindeki notlar (uygulanmadı)
- O01: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O02: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O03: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O04: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O05: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O06: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.
- O07: Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı.

Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde.
