## Eleme özeti (koşu #3, v5 — daralan soru, onaya sunulan son öneri)

**Araştırma sorusu** (kullanıcı onayıyla daraltıldı, 2026-12-02): YZ destekli karar görevlerinde kullanıcıların YZ'ye
duyduğu güven, doğru önerileri kabul etme ve hatalı önerileri reddetme davranışlarıyla nasıl ilişkilidir?
**İkincil bulgular:** alan uzmanlığı; kişinin kendi kararına güveni.

İlk soru (üç etmenli) `kosu.toml` içinde yorum olarak saklıdır. Kararlar künye + özete dayanır. A28 için tam metin
ve Ek Tablo 1 ayrıca okundu; bunlar projeye (`raw/`) alınmadı. Hakem durumu dergi düzeyindedir.
**Liste onaylanmadı; `approve` kullanıcıya aittir.** Önceki sürümler: `surumler/v1_ilk_eleme/`,
`surumler/v2_onay_oncesi/`, `surumler/v3_genis_soru/`, `surumler/v4_dar_soru/`.

Kanıt grubu ve rol kimlikleri tarihsel adlarını korur. v4–v5 anlamları:
- `dogrudan_ssbi` / `cekirdek_ssbi` = çekirdek: YZ önerisine davranışsal tepki + YZ'ye güven.
- `genel_bi` / `destekleyici_ssbi` = destekleyici: davranışsal güvenme ama YZ'ye güven etmen değil; uzmanlık ve
  öz-güven ikincil bulguları dahil.
- `kuramsal` / `tanim_kuram` = kuram.

### Sayılar
- Havuz: 343 tekil kayıt; yeni aday yok.
- Öneri (v5): **15 Dahil** (7 çekirdek, 5 destekleyici, 3 kuram), **56 İnsana Sor** (2 öncelik-1), 272 Hariç.
- Karar sayıları v3'ten beri aynı; değişen roller ve öncelikler.

### Sorgu durumu
- Tamamlanan: C01–C12, O01, O02.
- **O05 çalışmadı** (O03 ve O04 de). Son kontroller 2026-12-02 10:36 ve 10:41 UTC'de yapıldı. Son OpenAlex sorgusu
  aynı UTC gününde kalan bütçeyi 0,0193 $'a indirmişti (proje eşiği 0,02 $). Kotayı ölçmek de bir arama birimi
  harcayacağı için OpenAlex çağrılmadı.
- **İstek tavanı engel değil:** Tavan `discover` başına 30; önbellekten gelen sorgular sayılmaz.
- **Hazırlık:** `sorgular.toml` içinde O05, O03 ve O04'ün önüne alındı. Önbellek girdileri değişmedi (betikle
  doğrulandı). Bütçe yenilenince `reopen 3 --to planned` ve `discover 3` çalıştırılırsa ilk gönderilecek OpenAlex
  sorgusu O05 olur; diğer 14 sorgu önbellekten gelir.
- **Kapsam etkisi:** Daralan sorunun ana kombinasyonu (güven + doğru/hatalı öneri) yalnız Crossref C06 ile tarandı:
  20 kayıt, ilgililik sıralı, çoğu özetsiz. O01 (uygun/aşırı/yetersiz güvenme, 100 kayıt) ve O02 bunu kısmen
  karşılıyor. Doğru/hatalı öneriyi ayrı raporlayan güven çalışmalarında eksik kalan olabilir.

### v3 → v4 rol değişiklikleri
| Kimlik | v3 | v4 | Gerekçe |
|---|---|---|---|
| A92 | çekirdek | destekleyici (ikincil: uzmanlık) | YZ'ye güven ölçülmüyor; uzman/acemi öneri iskontosu |
| A209 | çekirdek | destekleyici (ikincil: uzmanlık) | Özette YZ'ye güven etmen değil; öz-beyan uzmanlık |
| A263 | çekirdek-orta | destekleyici (ikincil: uzmanlık/sezgi) | YZ'ye güven etmen değil |
| A04 | çekirdek-orta | destekleyici | Etmen belirsizlik sunumu ve demografi |
| A156 | İnsana Sor 1 | İnsana Sor 2 | Öz-güven artık ikincil. Güven kabul/reddi yönlendirmiyor (özet): ana soru için ayrışan kanıt |
| A169 | İnsana Sor 1 | İnsana Sor 2 | Etmen süreç tasarımı; YZ'ye güven etmen değil |
| A313 | İnsana Sor 2 | İnsana Sor 1 | Özellik düzeyi YZ güveni öneri benimsemeyi etkilemiyor (boş bulgu, özet): ana soru için ayrışan kanıt. 53 öğrenci; hakem dayanağı bulunamadı |

Dahil listesine kaynak eklenmedi ve çıkarılmadı. Çekirdek kalan 7 kaynak: A28, A124, A15, A64, A231, A267, A149.

### v4 → v5: A313 tam metin incelemesi
- **Dayanak: tam metin.** `check-pages` tarafından `raw/2026-12-02/d830192910c2_pdf_A313.pdf` olarak indirilmiş (CC BY-NC
  4.0, PDF s. 1). Makale Çince; İngilizce özet PDF s. 7'de.
- **Kimlik:** Betik kararı "belirsiz" (Çince başlık). Elle doğrulandı: DOI PDF s. 1'de; İngilizce başlık PDF s. 7'de
  Crossref başlığıyla aynı.
- **Künye farkı:** Havuz kaydında yazar alanı bozuk ("Yuchen Jiangcheng Liaosiyu Ji"). PDF: Ji Yuchen, Jiang Cheng,
  Liao Siyu, Tan Mengge; *Psychology of China* 8(6), 1018–1024.
- **Ölçülen davranış: genel öneri benimseme.**
  - Her denemede ikili "benimse / benimseme" seçimi yapılıyor; sonuç değişkeni benimseme oranı.
  - "YZ doğruluğu" koşulu, öneriyle birlikte gösterilen YZ doğruluk oranıdır (yüksek/düşük); 40 karar ikilemi
    senaryosu kullanılıyor.
  - Deneme düzeyinde doğru/hatalı öneri ayrımı raporlanmıyor (PDF s. 3, bölüm 2.1.3). **Doğru öneriyi kabul ve
    hatalı öneriyi ret ayrı ölçülmüyor.**
- **Güven ölçümü:** Kendi geliştirdikleri GenAI Güven–Bağımlılık Ölçeği. 120 kişilik taramadan uç %27'lik gruplar
  seçilmiş (yüksek 27, düşük 26; n = 53) (PDF s. 3).
- **Bulgular:**
  - Güven grubu × doğruluk: F(1,51) = 2.029, p = .160; güven grubu × risk: F = 1.241, p = .271; üçlü etkileşim:
    F = 1.042, p = .312 (PDF s. 4–5).
  - Tablo 1 (PDF s. 4): güven puanı–toplam benimseme r = 0.114 (anlamlı değil). Yalnız yüksek risk × yüksek doğruluk
    koşulunda r = 0.277 (p < .05); düşük doğruluk koşullarında r = −0.049 ve −0.113 (anlamlı değil).
- **Yazarların yorumu:** Güvenin önemsiz olduğunu söylemiyorlar. Anlık performans bilgisinin genel tutumdan güçlü
  olabileceğini ve etkileşimin kısa olduğunu tartışıyorlar (PDF s. 5).
- **Öneri: Dahil edilmez; İnsana Sor öncelik 1 → 2** (destekleyici, ayrışan kanıt). Gerekçe: yalnız genel benimseme
  ölçülüyor; doğru/hatalı öneri ayrımı yok; 53 öğrenci; kendi geliştirilmiş ölçek; hakem dayanağı bulunamadı. Bu
  yüzden mevcut 7 çekirdek kaynaktan hiçbirinin yerine geçmesi önerilmez. Sentezde "Kanıt sınırları" ve ayrışma
  bölümünde anılabilir; bunun için kullanıcı Dahil kararı vermeli.

### Önerilen set (v5; v4 ile aynı)
| Kimlik | Rol | YZ'ye güven → davranış (ana soru) | İkincil | Dayanak |
|---|---|---|---|---|
| A28 | çekirdek | doğru öneriyi kabul (RAIR) ve hatalı öneriyi ret (RSR) ayrı | deneyim, karar güveni | tam metin + Ek Tablo 1 |
| A124 | çekirdek | hatalı öneriyi kabul ve doğru öneriyi ret ayrı (aşağıda özgün ifade) | — | özet |
| A15 | çekirdek | doğru YZ önerisine güvenme; hatalı ret özette yok | uzmanlık, öz-güven | özet |
| A64 | çekirdek | güvenme eğilimi → güven → güvenme; ayrım özette yok | — | özet |
| A231 | çekirdek | öneri arama ve uygulama; düşük kaliteli öneriyi uygulama | öz-algılanan uzmanlık | özet |
| A267 | çekirdek | öneri kullanımı; doğru/hatalı öneri manipüle; güven-güvenme paradoksu | uzman örneklem | özet |
| A149 | çekirdek | YZ'ye güven ve öz-güven kabul olasılığını zıt yönde etkiliyor | öz-güven | özet |
| A92 | destekleyici | — | uzmanlık | özet |
| A209 | destekleyici | — | uzmanlık | özet |
| A263 | destekleyici | — | uzmanlık/sezgi | özet |
| A04 | destekleyici | — | ilk karar, istatistik aşinalığı | özet |
| A38 | destekleyici | aşırı güvenme (hatalı öneriyi kabul); etmen tasarım | — | betik tam metin buldu |
| A01, A309, A241 | kuram | uygun güvenme kavramı; güvenme ile karar kalitesinin ayrımı | — | A01 tam metin; diğerleri özet |

### A28 — Ek Tablo 1 korelasyonları
- **Kaynak konumu:** Küper vd. (2025), JMIR 27:e58660, Multimedia Appendix 1, Tablo 1 "Correlation analysis
  (Pearson r and two-tailed P value)", PDF s. 1–2. Dosya `jmir_v27i1e58660_app1.pdf`, kullanıcı izniyle indirildi;
  scratchpad'de, `raw/` dışında; SHA-256 `9b7ad75505abbca2e9954ca264d406640b8f892b92ff75405235bad399726aef`.
- **Ana soru (YZ'ye güven):**
  - Güven–RAIR (doğru öneriyi kabul): r = 0.2, P < .001
  - Güven–RSR (hatalı öneriyi ret): r = −0.2, P = .002
  - Güven–doğru önerinin ağırlığı: r = 0.2, P = .001
  - Güven–hatalı önerinin ağırlığı: r = 0.2, P = .01
- **İkincil bulgular:**
  - Tıbbi deneyim–RSR: r = 0.2, P = .003; deneyim–RAIR: r = −0.1, P = .14
  - Başlangıç kararına güven–RSR: r = 0.2, P = .005; RAIR: r = 0, P = .60; hatalı önerinin ağırlığı: r = −0.1, P = .08
- **Regresyon katsayısı:** Metindeki güven→RSR değeri ("β=0.07; t=−3.2", Sonuçlar, Hypothesis 2 paragrafı) işaret
  bakımından tutarsız. **Büyüklüğü aktarılmaz.** Yön, Ek Tablo 1'deki korelasyon ve metindeki t ile P değerleriyle
  olumsuz olarak doğrulandı.
- Bunlar iki değişkenli korelasyonlardır; kontrol edilmiş etki veya nedensellik değildir.

### A124 — özette bildirilen iki davranış ölçümü
Özgün ifade (OpenAlex özeti):
- "Higher trust was associated with ... greater acceptance of incorrect recommendations." → **hatalı öneriyi kabul**
- "... higher trust was associated with lower odds of rejecting correct recommendations ..." → **doğru öneriyi ret**

Özet, bu iki hata davranışını raporluyor. "Hatalı öneriyi reddetme" ve "doğru öneriyi kabul" ayrıca verilmemiştir.
Dayanak özet; 100 tıp öğrencisi, simülasyon, iki güvenilirlik koşulu.

### Öncelik-1 İnsana Sor
- **A108** Lee ve See (2004) ve **A12** Parasuraman ve Riley (1997): temel kavram kaynakları. Özet ve hakem
  dayanağı eksik.

### Kanıt sınırları
- **Ana soru:** Doğru kabul ile hatalı reti ayrı raporlayan güven kanıtı iki çalışmada var: A28 (tam metin) ve A124
  (özet). İkisi de sağlık bağlamında; biri meslek sahibi (dermatolog), biri öğrenci. A15 yalnız doğru öneri
  tarafını raporluyor (satranç). Diğer çekirdek kaynaklar genel öneri kullanımı ölçüyor.
- **Ayrışma:** A267 (güven-güvenme paradoksu; özet), A156 (güven kabul/reddi yönlendirmiyor; özet) ve A313 (uç güven
  grupları genel benimsemede farklılaşmıyor; tam metin) güvenin davranışı her zaman yordamadığını gösteriyor. A156
  ve A313 İnsana Sor'da.
- **İkincil bulgular:** Uzmanlık ve öz-güven için doğru/hatalı ayrımlı kanıt yalnız A28'de. İkisi de iki değişkenli
  düzeyde yalnız hatalı öneriyi retle ilişkili.
- **Ekip bağımlılığı:** A15, A28 ve A64 aynı ekipten (örneklemler ayrı). A149 ve A156 aynı ekipten.
- **Bağlam:** Kurumsal iş yeri (yönetici, analist) örneklemli davranışsal çalışma setinde yok.
- **Erişim:** Betik tam metni yalnız A01 ve A38 için buldu. CC lisanslı kayıtların PDF'leri `fetch-extract` öncesi
  elle indirilmeli; robot ve Cloudflare doğrulamaları aşılmadı.
- **Tarama:** O01 ve O02 100 kayıtla kesildi; Crossref 20 kayıtla sınırlı; C11 (Türkçe) ilgili kaynak getirmedi
  (taramanın sınırı, boşluk değil).
- **Kaynak dışı meta veri:** A156 ve A142 özetleri Semantic Scholar'dan okundu (DOI ile, ücretsiz).
- **Maliyet:** Ücretli çağrı yok. Bu turlarda OpenAlex çağrısı yapılmadı.
