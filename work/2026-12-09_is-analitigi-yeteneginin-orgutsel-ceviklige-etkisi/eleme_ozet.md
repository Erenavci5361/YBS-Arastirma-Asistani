## Eleme özeti (koşu #5, v2: A28 ve A72 yeniden değerlendirildi)

> **Onay sonrası güncelleme (8 Aralık 2026):** Operatör A28'in çekirdek olarak eklenmesini onayladı. Kayıtlı karar
> artık **9 Dahil, 41 İnsana Sor, 112 Hariç**. A28'in hakem kanıtı Emerald IMDS sayfasından elle doğrulandı
> (`elle_dogrulama.json`). Onaylanan liste için `onay.md` ve `onay.json` dosyalarına bakın. Aşağıdaki metin onaydan
> önceki öneriyi anlatır.

> v1 dosyaları `surumler/v1_ilk_eleme/` altında korunuyor. v2'de kayıtlı karar sayıları değişmedi: 8 Dahil,
> 42 İnsana Sor. **A28 için eleyici önerisi EKLE (çekirdek)**, ancak karar kullanıcının onayını bekliyor. Betikte hakem
> durumu "belirsiz" olduğu için kural gereği Dahil'e kendiliğinden alınamaz; A28 bir kez Dahil yazılıp geri alındı ve
> iki adım da `eleme.json → gecmis` içinde. A72 İnsana Sor'da kalıyor. Ayrıntılar "Yeniden değerlendirme (v2)"
> bölümünde.

**Araştırma sorusu:** Ampirik çalışmalara göre iş analitiği yeteneği, örgütsel çevikliği hangi aracı mekanizmalar
üzerinden etkiler (ör. dinamik yetenekler, bilgi kalitesi)?
(K01. Seçim kaydı `plans/konu_secimleri/2026-12-09.json`; `kosu.toml` içinde SHA-256 ile bağlı.)

Kararlar yalnız künye ve özete dayanır ("(özete göre)"). Tam metinler bu aşamada okunmadı. Hakem durumu dergi
düzeyindedir, makaleye özgü hakem kanıtı değildir. **Liste onaylanmadı. `approve` kullanıcıya aittir.**

Kanıt grubu ve rol kimlikleri tarihsel adlarını korur. Bu koşudaki anlamları:
- `dogrudan_ssbi` / `cekirdek_ssbi` = **çekirdek**. Analitik yeteneği → örgütsel çeviklik yolu ölçülüyor. Bu yolda bir
  aracı ya da koşul (bilgi kalitesi, girişimci yönelim, uyum, öğrenme) veya çeviklik boyutları sınanıyor.
- `dogrudan_ssbi` / `destekleyici_ssbi` = analitik yeteneği çevikliğin öncülü olarak ölçülmüş. Ancak model başka bir
  sonuca (yenilik, rekabet avantajı) odaklı ve çevikliğe giden aracı mekanizma yok.
- `genel_bi` = **destekleyici aday**. Analitik → çeviklik yolu ölçülmüş, ama çeviklik yalnız performansa giden aracı.
  Ya da komşu bir çeviklik türü (tedarik zinciri, imalat, hizmet) veya komşu analitik türü (İK analitiği) inceleniyor.
- `kuramsal` / `tanim_kuram` = meta-analiz, sistematik derleme, temel kaynak (BT yeteneği–çeviklik), kavramsal model.
  Derlemeler kosu.toml gereği **ayrı etiketlenir**.

### Sayılar
- Havuz: 162 tekil kayıt. 9 sorgu çalıştı, 52 tekrar birleşti, havuz dışı kayıt yok.
- Ağsız uygunluk: 139 kayıt özetiyle değerlendirildi. 64 aday için tam özet açıldı, diğerlerinde özetin ilk
  ~380 karakteri okundu. 22 kayıt özetsizdi ve yalnız başlıkla değerlendirildi; bunların 9'u belirsiz → İnsana Sor.
  1 kaydın özeti geçersizdi (A140'ın özeti A38'in kopyası).
- Doğrulama (`enrich` + `check-pages`): yalnız yüksek, orta ve belirsiz uygunluktaki 52 kayıt.
- Öneri: **8 Dahil** (3 çekirdek, 4 destekleyici, 1 kuram), **42 İnsana Sor** (4 öncelik-1, 29 öncelik-2,
  9 öncelik-3), **112 Hariç**.
- Kural dışı karar (`kural: "eleyici"`): yok. A28 v2'de geçici olarak eleyici kararıyla Dahil yazıldı, sonra K6
  nedeniyle geri alındı; geçmiş korunuyor.

### Önerilen set
| Rol | Kimlik | Kısa gerekçe (özete göre) | Hakem | Erişim |
|---|---|---|---|---|
| çekirdek | A43 | Khan ve Talukder (2022, VINE): BA yetenekleri → bilgi kalitesi + yenilikçi kapasite → çeviklik; sektör dinamizmi; 192 firma | dolaylı (dizin) | özet |
| çekirdek | A88 | Al-Darras ve Tanova (2022, SAGE Open): BDAC → girişimci yönelim → çeviklik; 104 Ürdün firması | dolaylı (dizin) | özet |
| çekirdek | A01 | Xie vd. (2022, JGIM): BDAC → pazar duyarlılığı / operasyonel uyum çevikliği; BDAC–strateji uyumu düzenleyici; 161 kuruluş | dolaylı (dizin) | özet |
| destekleyici | A09 | Al Kamzari ve Mir (2024, IJIM): büyük veri yönetişimi → BDAC → çeviklik → yenilik (seri aracılık) | dolaylı (dizin) | özet |
| destekleyici | A14 | Medeiros ve Maçada (2021, Management Decision): veri kültürü ve görselleştirme → BA → çeviklik → rekabet avantajı | dolaylı (dizin) | özet |
| destekleyici | A47 | Shuradze ve Bogodistov (2018, IJIM): pazarlama odaklı analitik yeteneği → çeviklik → yenilik | dolaylı (dizin) | özet |
| destekleyici | A71 | Arias-Pérez ve Chacón-Henao (2023, BPMJ): ortak yenilik → BAC → çeviklik; YZ dış baskısı BAC–çeviklik yolunu düzenliyor | dolaylı (dizin) | özet |
| kuram (meta-analiz) | A84 | Liu ve Singh (2025, HSSC): 34 çalışma / 42 örneklem; BDA → çeviklik → performans; ulusal kültür düzenleyici | dolaylı (dizin, makale izi) | özet |

"Dolaylı" hakem durumu, kanıtın yalnız dizin veya yayıncı beyanından geldiğini gösterir; derginin politika sayfası
okunamadı. Bu kaynaklar sentezde "hakemli dergide yayımlanmış" diye sunulabilir. "Hakem süreci doğrulandı"
denmemelidir.

### İnsana Sor: öncelikli
- **Öncelik-1 (yüksek uygunluk, hakem belirsiz, K6):**
  - **A28** (Zhang vd., 2024, *IMDS* 125(1), 168–191). BDA yönetsel becerileri → veri odaklı örgütsel öğrenme
    (kısmi aracı) → çeviklik. **Eleyici önerisi: EKLE (çekirdek).** Dergi düzeyinde dolaylı hakem kanıtı, aynı
    ISSN'li A94 kaydından geliyor. Onaylarsanız `onay.md` içinde çekirdek olarak eklenmesi yeterli.
  - **A72** (Wanasida vd., 2021, *JAFEB*). BAC → bilgi kalitesi + yenilik yeteneği → çeviklik; 76 şirket. v2'de tam
    metin okundu. Aracılık biçimsel olarak test edilmemiş ve hakem kanıtı yalnız makale izi. Ayrıntı v2 bölümünde.
  - **A10** (Hyun ve Park, 2023, *JEIM*). Sistematik derleme: BDA → BS yetenekleri (aracı) → çeviklik çerçevesi.
    Kuram rolüne aday.
  - **A29** (Lu ve Ramamurthy, 2011, *MIS Quarterly*). Temel kaynak: BT yeteneği → iki çeviklik türü; çeviklik ölçeği.
    Analitik değil, BT yeteneği.
- **Öncelik-2 (29):** Çeviklik yalnız performansa giden aracı olan destekleyici adaylar: A04, A06, A17, A18, A21, A24,
  A26, A31, A33, A48, A54, A56, A66, A73, A74, A83, A94, A125. Komşu çeviklik veya analitik türleri: A30, A35, A45,
  A65, A90, A106. Kuram ve model: A08 (yalnız simülasyon), A11, A37, A75. Çekirdek orta: A27 (BA kullanımı).
- **Öncelik-3 (9, özet yok):** A02, A07, A39, A50, A52, A59 (A33 ile olası mükerrer), A62, A93, A98.
- **Depo kaydı (K3, Hariç):** A81 ve A104 içerikçe orta uygunlukta, ama kaynak türü depo kaydı.

### Kanıt sınırları
- **Aracı mekanizma kanıtı dar.** Havuzdaki ilişkilerin çoğu "analitik → çeviklik → performans" biçiminde. Çeviklik
  burada aracı; çevikliğe *giden* mekanizma sınanmıyor. Çevikliğe giden aracıyı sınayan ampirik çalışmalar özete göre
  şunlar: A43 (bilgi kalitesi, yenilik kapasitesi), A88 (girişimci yönelim) ve A28 (veri odaklı örgütsel öğrenme).
  A28 İnsana Sor'da; eleyici önerisi "ekle". A72 aynı ara değişkenleri içeriyor, ama tam metne göre dolaylı etki
  testi raporlanmamış. A43, A88 ve A28 için "aracılık sınandı" bilgisi yalnız özetten geliyor; tam metin okunmadı.
- **"Dinamik yetenekler" aracı olarak ölçülmemiş.** Çalışmaların çoğu dinamik yetenekler görüşünü *kuram* olarak
  kullanıyor; çevikliği de bir dinamik yetenek sayıyor. Dinamik yetenekleri ayrı bir aracı değişken olarak ölçen
  ampirik çalışma özetlerde bulunamadı. A10 bu rolü BS yetenekleriyle kavramsal düzeyde öneriyor.
- **Bilgi kalitesi kanıtı aynı modelin tekrarlarına dayanıyor.** A43, A72 ve A65 benzer bir modeli (BAC → bilgi
  kalitesi / yenilik → çeviklik) farklı ülkelerde sınıyor. Bunlar bağımsız kuramsal kanıt değil, tekrar sayılmalı.
- **Kesitsel ve öz-bildirime dayalı tasarım.** Özetlerden okunan çalışmaların neredeyse tamamı kesitsel anket ve
  PLS-SEM kullanıyor. Nedensellik iddiası sınırlıdır. A01 eşleştirilmiş anket kullanıyor; A28 halka açık firma verisi
  ve fsQCA kullanıyor.
- **Çeviklik kavramı farklı ölçülüyor.** Örgütsel, stratejik, iş süreci, tedarik zinciri ve imalat çevikliği birbirinin
  yerine geçmez. Tedarik zinciri, imalat ve hizmet çevikliği ölçen çalışmalar destekleyici grupta tutuldu.
- **Olası örneklem örtüşmesi.** A04 ve A17 aynı 115 Malezya oteli örneklemini kullanıyor olabilir. A33 ve A59 aynı
  çalışmanın iki kaydı olabilir. Bu kayıtlar tam metinde kontrol edilmeden iki bağımsız kanıt gibi sayılmamalı.
- **Erişim.** Dahil edilen 8 kaynağın tamamı yalnız özetten değerlendirildi. Makale sayfalarının çoğu 403, 429 veya
  500 döndürdü. Özetten okunan kaynakta yöntem ayrıntısı veya sayfa numarası türetilmez.
- **Hakem.** Dahil edilen 8 kaynağın hepsinde hakem durumu dolaylı (dizin) düzeyde. MISQ, ISR, IMDS ve JEIM gibi
  bilinen dergilerde hakem durumu betikte "belirsiz" çıktı (A29, A11, A28, A10). A28 yalnız Crossref'ten geldiği için
  motor, dergi dizin bilgisini almadı (Crossref kaynaklı kayıtlarda bu alan boş kalıyor). Aynı dergi A94'te JUFO 1 ve
  Norveç 1 olarak görünüyor. Bu, yayıncı sayfalarına erişim engelinden
  kaynaklanıyor ve hakemsizlik kanıtı değildir.

### Tarama kapsamı ve sınırları
- **Sorgular.** 9 sorgunun hiçbirinde hata yok. OpenAlex O01–O04 sırasıyla 23, 55, 53 ve 42 sonuç verdi; hepsi
  alındı ve kesilme olmadı. Crossref C01–C04 her biri ilgililik sırasına göre ilk 20 kaydı döndürdü.
- **Ön-filtre.** C01 sorgusunda 16, C02'de 10, C04'te 15 kayıt kaldı. C03 (TR) sorgusunda 20 kaydın 20'si elendi.
- **TR kapsam.** O05 (TR, OpenAlex) 0 sonuç verdi, C03 ön-filtreden sonra 0 kayıt bıraktı. Türkiye örneklemli tek
  ilgili kayıt İngilizce yayımlanmış A66 (*İstanbul İktisat Dergisi*). DergiPark ve TR Dizin bağlayıcısı yok. Bu
  durum taramanın sınırıdır, araştırma boşluğu kanıtı değildir.
- **Temel kaynak.** C04 sorgusundan (1995–2014) 15 kayıt kaldı. Bunların çoğu özetsizdi ve analitik yeteneği içermediği
  için Hariç önerildi. A29, A11 ve A75 temel kaynak olarak İnsana Sor'da.
- **OpenAlex yanıtları.** Yanıtlardaki `notice` alanı (API anahtarı önerisi) veri olarak kaydedildi, uygulanmadı.
- **Maliyet.** OpenAlex: 5 × 0,001 $ = 0,005 $ (ücretsiz günlük bütçeden). Crossref, DOAJ ve sayfa kontrolleri
  ücretsiz. Ücretli API çağrısı yapılmadı. `check-pages` 101 yeni istek yaptı; indirilen sayfalar motor üzerinden
  `raw/2026-12-09/` altına yazıldı.

### Yeniden değerlendirme (v2): A28 ve A72
Kapsam: yalnız iki aday. Tarama tekrarlanmadı, yeni ağ isteği yapılmadı. Yalnız `raw/` ve `work/` içindeki mevcut
kayıtlar okundu. Mevcut 8 öneri korundu.

**A28 · Zhang, M., Wang, Y. ve Wang, W. (2024). *Industrial Management & Data Systems*, 125(1), 168–191.
https://doi.org/10.1108/imds-01-2024-0053**
- **Yayın yeri:** Crossref DOI kaydında başlık, yıl, dergi ve ilk yazar eşleşiyor. Tür `journal-article`, yayıncı
  Emerald, ISSN 0263-5577 / 1758-5783 (`raw/2026-12-09/b3286965c6ae_crossref_doi_A28.json`).
- **Hakem:** Kayıt yalnız Crossref'ten geldi. OpenAlex kaydı olmadığı için `assess` dergi dizin bilgisini göremedi
  ve hakem durumunu "belirsiz" yazdı. Aynı ISSN'li A94 adayının OpenAlex kaynak kaydı dergiyi JUFO 1 ve Norveç kanal
  kaydı 1 dizinlerinde gösteriyor. Bu, Dahil edilen diğer 8 kaynakla aynı **dolaylı (dizin), dergi düzeyinde** bir
  kanıt. Makaleye özgü hakem kanıtı yok; derginin politika sayfası okunamadı.
- **Erişim: yalnızca özet.** Makale sayfası 403 döndürdü ve engel aşılmaya çalışılmadı. Açık erişim konumu bulunamadı.
  Elle kontrol: https://doi.org/10.1108/imds-01-2024-0053
- **Aracılık (özete göre):** Veri odaklı örgütsel öğrenme (DDOL), BDA yönetsel becerileri ile örgütsel çeviklik
  arasında aracı olarak sınanmış ve **kısmi aracı** bulunmuş. Teknolojik ve pazar türbülansı DDOL → çeviklik yolunu
  ve aracı etkiyi olumlu düzenliyor. fsQCA tamamlayıcı yöntem. Örneklem büyüklüğü, ölçüm araçları ve etki büyüklükleri
  özette yok; bunlar türetilmez.
- **Not:** Bağımsız değişken genel "analitik yeteneği" değil, onun yönetsel beceri boyutu (BDAMS).
- **Öneri: EKLE (çekirdek), kullanıcı onayıyla.** Soruya doğrudan yanıt veren nadir aracı kanıtlarından biri.
  Gerçek hakem ve erişim düzeyi, Dahil edilen diğer kaynaklarla aynı (dolaylı, yalnız özet). Ancak betikteki hakem
  durumu "belirsiz" kaldığı için kayıtlı karar İnsana Sor (K6, öncelik-1) olarak bırakıldı. v2'de bir kez
  `eleyici` kararıyla Dahil yazılıp geri alındı; iki adım da `eleme.json → gecmis` içinde.

**A72 · Wanasida, A. S., Bernarto, I., Sudibjo, N. ve Purwanto, A. (2021). *Journal of Asian Finance, Economics and
Business*, 8(5), 897–911. https://doi.org/10.13106/jafeb.2021.vol8.no5.0897**
- **Yayın yeri:** PDF'in ilk sayfasında dergi adı, cilt/sayı, sayfa aralığı, basılı ve çevrimiçi ISSN
  (2288-4637 / 2288-4645) ve DOI var (s. 897). DOI makale sayfasına çözülüyor. Ancak DOI Crossref'te kayıtlı değil
  (404); künye yalnız OpenAlex ve yayıncı PDF'iyle doğrulanabildi. Yayıncı: Korean Distribution Science Association.
- **Hakem:** Yalnız makale izi var: "Received 10.02.2021, Revised 05.04.2021, Accepted 15.04.2021" (s. 897).
  DOAJ kaydı yok. JUFO veya Norveç kaydı yok; OpenAlex'te yalnız `cwts-core` ve `poland-20` görünüyor. Politika
  sayfası okunmadı. Hakem durumu **belirsiz** kalıyor (K6).
- **Erişim: tam metin.** Yasal açık erişim yayıncı PDF'i, kimliği doğrulandı (`raw/2026-12-09/d2cd1680726d_pdf_A72.pdf`,
  SHA-256 d2cd1680…). Bağlantı: https://koreascience.or.kr/article/JAKO202112748675253.pdf
- **Aracılık (tam metne göre):** Model yalnız ardışık doğrudan yolları sınıyor (s. 906, Tablo 4):
  - H1: BAC → bilgi kalitesi
  - H2: BAC → yenilik yeteneği
  - H3: bilgi kalitesi → çeviklik
  - H4: yenilik yeteneği → çeviklik
  - H5: çeviklik → performans

  BAC → çeviklik doğrudan yolu modelde yok. Dolaylı etki veya aracılık testi raporlanmamış. Yani bilgi kalitesi ve
  yenilik yeteneği ara değişken olarak yerleştirilmiş, ama **aracı olarak biçimsel biçimde sınanmamış**. Örneklem
  76 şirket; veri, üst yöneticilerin çevrimiçi öz-bildirimi (s. 901).
- **Öneri: İnsana Sor'da kalsın.** Üç gerekçe var: aracılık test edilmemiş, hakem kanıtı yalnız makale izi ve
  örneklem küçük. Kullanıcı eklemek isterse rolü destekleyici olmalı. Sentezde "aracılık bulgusu" olarak değil,
  "BAC'nin bilgi kalitesi ve yenilik yeteneğiyle, bunların da çeviklikle ilişkisi (yol katsayıları)" olarak
  yazılmalı ve hakem durumu belirsiz diye belirtilmeli.
