# Denetim — Koşu #5, düzeltme 1 (yayın yılı)

Denetçi bağımsız bir oturumda çalıştı ve sentezi yazmadı. Denetim kapsamı yayın yılı düzeltmesidir:
A43 ve A28'in yılları, ilk çevrimiçi yayın tarihi ile dergi sayısı yılının ayrılması ve
düzeltmenin bulgulara ve erişim düzeylerine dokunmadığının kontrolü.

**Kullanılan dosyalar** (hepsi salt okunur açıldı, hiçbiri değiştirilmedi):

- Paket: `denetim.istem.md`, `manifest.json`, `sistem.md`
- Sentez: `work/2026-12-09_is-analitigi-yeteneginin-orgutsel-ceviklige-etkisi/duzeltme-1_yayin-yili/sentez.md`.
  SHA-256 değeri `d922e59afddbb640d922e18e933dc8f3e88e86c3af51c01f48f0a302d0affb9f` manifestteki değerle aynı.
- Süreç eki: aynı klasördeki `surec_eki.md`. SHA-256 değeri `60911d17…5fb70f` manifestle aynı.
- Kaynak tablosu: aynı klasördeki `kaynak_tablosu.md`
- Ham Crossref yanıtları:
  - `raw/2026-12-09/2cf56c6c7a02_crossref_doi_A43.json`. SHA-256 değeri süreç ekindekiyle aynı.
  - `raw/2026-12-09/b3286965c6ae_crossref_doi_A28.json`. SHA-256 değeri süreç ekindekiyle aynı.
- Karşılaştırma için: yayımlanan rapor
  (`reports/2026-12-09/is-analitigi-yeteneginin-orgutsel-ceviklige-etkisi/rapor.md`,
  `kaynak_tablosu.md`) ve `kaynaklar.json`. Bu dosyanın v2 paketindeki sürümü v3 paketindeki
  sürümüyle karşılaştırıldı. v3'ün SHA-256 değeri `be34baaf…bedcd` manifestle aynı.

**Ham kayıttaki tarihler (Crossref):**

| Kaynak | published-print (dergi sayısı) | published-online (ilk çevrimiçi) | Cilt (sayı), sayfa |
|---|---|---|---|
| A43 | 2024-07-29 | 2022-06-01 | 54 (5), 1124–1152 |
| A28 | 2025-01-02 | 2024-10-08 | 125 (1), 168–191 |

Crossref'in `issued` ve `published` alanları iki kaynakta da çevrimiçi tarihi taşıyor
(A43 için 2022, A28 için 2024). Yayımlanan sürümdeki eski yıllar bu alanlardan geliyor gibi
görünüyor. APA 7'de dergi sayısında yayımlanmış makalenin yılı, dergi sayısının yılıdır. Bu
nedenle doğru yıllar A43 için 2024, A28 için 2025'tir.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | A43'ün dergi sayısı yılı 2024'tür (cilt 54, sayı 5, s. 1124–1152). İlk çevrimiçi yayın 2022'dir. | A43 | Crossref ham yanıtı, `published-print` ve `published-online` alanları; KAYNAK A43 künyesi | desteklendi | onemli |
| 2 | A28'in dergi sayısı yılı 2025'tir (cilt 125, sayı 1, s. 168–191). İlk çevrimiçi yayın 2024'tür. | A28 | Crossref ham yanıtı, `published-print` ve `published-online` alanları; KAYNAK A28 künyesi | desteklendi | onemli |
| 3 | Metin içi atıflarda A43 için yalnız "Khan et al., 2024", A28 için yalnız "Zhang et al., 2025" kullanılıyor. Toplam 10 atıf var (Kısa özet, Bulgular, Ayrışan bulgular, Yalın anlatım). Eski yıl (Khan 2022, Zhang 2024) hiçbir yerde kalmamış. | A43, A28 | Sentezin tamamı (grep ve kelime düzeyinde karşılaştırma) | desteklendi | onemli |
| 4 | "Yalın anlatım" bölümünde A43 iki kez 2024, A28 iki kez 2025 yılıyla atıflanıyor. Bu, öteki bölümlerle tutarlı. | A43, A28 | Sentez, "Yalın anlatım" bölümü | desteklendi | onemli |
| 5 | Kaynakçada iki giriş de dergi sayısı yılını kullanıyor: Khan ve diğerleri (2024), *54*(5), 1124–1152; Zhang ve diğerleri (2025), *125*(1), 168–191. Bu girişler metin içi atıflarla eşleşiyor. | A43, A28 | Sentez, Kaynakça bölümü; Crossref ham yanıtları | desteklendi | onemli |
| 6 | Kaynak tablosundaki satırlar "A43 Khan et al. (2024)" ve "A28 Zhang et al. (2025)". Tablonun altındaki yayın yılı notu dergi sayısı yılını ve ilk çevrimiçi yılı ayrı ayrı veriyor. | A43, A28 | `kaynak_tablosu.md` | desteklendi | onemli |
| 7 | "Kanıt sınırları" maddesi iki yıl türünü doğru ayırıyor: dergi sayısı yılı 2024 ve 2025, ilk çevrimiçi yayın yılı 2022 ve 2024. | A43, A28 | Sentez, "Kanıt sınırları" bölümünün 8. maddesi; Crossref ham yanıtları | desteklendi | onemli |
| 8 | `kaynaklar.json` v3 dosyasında yalnız A43 ve A28'in `yil` alanları değişti (2022 → 2024, 2024 → 2025). v2 ile v3 arasında başka fark yok. Erişim, durum ve hakem alanları da aynı kaldı. | A43, A28 | `kaynaklar.json` v2 ve v3 karşılaştırması | desteklendi | onemli |
| 9 | Düzeltme bulguları ve erişim düzeylerini değiştirmedi. Yayımlanan rapor ile düzeltilmiş sentez kelime düzeyinde karşılaştırıldı. Değişenler yalnız şunlar: 8 metin içi yıl, 2 kaynakça yılı ve yıl notunu içeren "Kanıt sınırları" maddesi. A43 ve A28 için "özet" erişim etiketleri, örneklem bilgileri ve bulgu cümleleri aynı kaldı. Metin dosyaları v2 ve v3'te birebir aynı. Kaynak tablosunda yalnız iki yıl değişti ve bir not eklendi. | A43, A28 (tümü) | Yayımlanan rapor ile sentezin karşılaştırması; kaynak tablosunun karşılaştırması; `metin/*.txt` dosyalarının karşılaştırması | desteklendi | onemli |
| 10 | "Dayanak, motorun 9 Aralık taramasında kaydettiği Crossref DOI yanıtlarıdır." Yanıtlar `raw/2026-12-09/` klasöründe duruyor ve SHA-256 değerleri tutuyor. Ancak dosya zaman damgaları 8 Aralık 2026 20:10–20:11. Ayrıca süreç ekine ve Yöntem bölümüne göre tarama 8 Aralık'ta yapıldı. "9 Aralık taraması" ifadesi tarih olarak tam doğru değil. Yıl dayanağı bundan etkilenmiyor. | A43, A28 | Sentez, "Kanıt sınırları" bölümünün 8. maddesi; ham dosya zaman damgaları | kismen | kucuk |
| 11 | Süreç eki, ek dayanak olarak dblp ve J-GLOBAL bağlantılarını veriyor ve bu sayfaların açılmadığını açıkça yazıyor. Sentez yılı bu sayfalara dayandırmıyor. | A28 | Süreç eki, yayın yılı düzeltmesi maddesi | desteklendi | kucuk |

## Şüpheli içerik

Yok. KAYNAK blokları, sentez, süreç eki ve Crossref yanıtlarının incelenen alanlarında talimat
benzeri metin görülmedi.

## Düzeltme listesi

Zorunlu düzeltme yok.

Önerilen (küçük):

1. "Kanıt sınırları" maddesindeki "motorun 9 Aralık taramasında kaydettiği" ifadesini
   "motorun 8 Aralık taramasında kaydettiği (ham klasör `raw/2026-12-09/`)" ya da yalnız "motorun
   kaydettiği" olarak düzeltin. Böylece tarih, Yöntem bölümü ve dosya zaman damgalarıyla uyuşur.

Kapsam notu: Bu denetim, yayın yılı düzeltmesini ve düzeltmenin başka içeriğe dokunup dokunmadığını
inceledi. Sentezin geri kalanı yayımlanan sürümle kelime kelime aynı. Bu turda o kısım yeniden
anlamsal denetimden geçirilmedi.

Denetlenen paket: 34e70084d8869ba62ea3fa7ce44bac28f33fa24ea99fce525e6112f40c391f5c

Karar: gecti
