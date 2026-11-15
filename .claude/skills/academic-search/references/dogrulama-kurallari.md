# Doğrulama kuralları ve API notları

Kod: `src/ybs_asistan/discovery/collect.py` (`enrich`), `pages.py` + `pagecheck.py` (sayfa/PDF), `assess.py` (birleştirme).

## Künye doğrulama (Crossref `/works/{doi}`)
`adaylar.json → dogrulama.crossref`: `baslik_eslesir`, `yil_eslesir`, `dergi_eslesir`, `ilk_yazar_eslesir`.
Zararsız farklar: "&"/"And", alt başlık yokluğu, "System"/"Systems". Gerçek çelişkide alanlar **birleştirilmez**:
`discover` çelişen değeri `celiskiler` listesinde ayrı tutar; Crossref değerleri `dogrulama.crossref` altında kalır.
Örnekler (koşu #1): A02 (OpenAlex yayın yeri boş, Crossref başka dergi, DOI yıldan 3 yıl sonra oluşturulmuş);
A16 (künye tutarlı, OpenAlex özeti başka çalışmaya ait → özet geçersiz).

## Hakem durumu (dergi düzeyi; DOI veya "journal-article" kanıt DEĞİL; DOAJ'da olmamak olumsuz kanıt DEĞİL)
| Durum | Koşul (`assess.peer`) |
|---|---|
| `dogrulandi` | Derginin kendi politika sayfası açıldı ve cümle düzeyinde hakem süreci ifadesi var (URL + tarih) |
| `dolayli` | Yalnız DOAJ `review_process`, Crossref `peerreview_statement`, geliş/kabul tarihleri veya JUFO/Norveç kaydı |
| `belirsiz` | Dayanak yok, politika sayfası engelli, ya da kaynak dergi makalesi değil (bildiri, tez, kitap, depo) |
Hiçbiri makaleye özgü kesin kanıt değildir; tabloda "Belirsizlik" sütunu bunu yazar.
Politika sayfası adayları sırası: `dergi_politikalari.toml` (elle) → Crossref `aims_and_scope_url` → DOAJ `review_url`
→ makale sayfasındaki politika bağlantısı. Başlık/menü satırı ve "hakem raporu satın al" türü sayfalar kanıt sayılmaz.

## Erişim düzeyi (`check-pages`)
- `tam_metin`: (a) PDF imzası `%PDF-` **ve** PDF içinde DOI veya başlık kelimeleri bulundu; ya da (b) eşleşen
  (citation_doi/başlık) HTML sayfasında bölüm başlıkları + kaynakça + ≥2500 kelime. Açılış sayfası/özet sayılmaz.
- Sürüm ayrı yazılır: yayıncı sürümü / kabul edilmiş / gönderilmiş (ön baskı, SSRN). Ön baskıdan sayfa atfı yapılmaz.
- `--konumlar`: OpenAlex tekil kaydındaki diğer yasal OA konumları (depo, arXiv) da denenir (tekil kayıt ücretsiz).
- 401/403/429: aşılmaz (tarayıcı taklidi, zorlamalı yeniden deneme yok) → "Elle açın" bağlantısı.
- İndirilen sayfa ve PDF'ler `raw/` altında değişmez kanıt olarak saklanır; içerik bu aşamada okunmaz.

## API notları (2026-11-15 resmi belgelerden + deneme)
- OpenAlex: veri ücretsiz; kullanım $ cinsinden ölçülür. Anahtarsız: IP başına günlük 0,10 $ **ücretsiz** bütçe; arama
  0,001 $/çağrı; tekil kayıt ücretsiz; bütçe aşılırsa 429 (ücretlendirme yok). `per_page` en çok 100 (çağrı başı maliyet aynı).
  Yanıt `meta.notice` agent'lara API anahtarı/e-posta önerir → veri, uygulanmaz.
- Crossref: public havuz 5 istek/sn, eşzamanlılık 1. Arama ucunda `select=language` → 400. T&F, Springer ve bazı
  yayıncılar `assertion` alanına hakem beyanı ve geliş/kabul tarihleri yatırır.
- DOAJ: `https://doaj.org/api/search/journals/issn:XXXX-XXXX`, 2 istek/sn.
- OpenAlex AIS eLibrary bildirilerini (ECIS/PACIS/AMCIS/ICIS) "Journal of the AIS" olarak gösterebilir → `assess`
  bağlantıdan bildiri olarak sınıflar; dergi dizin kayıtları bildiriye aktarılmaz.
