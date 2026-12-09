## Eleme özeti (koşu #4, v1 — onaya sunulan ilk öneri)

**Araştırma sorusu:** Çalışanların veri okuryazarlığı, gösterge panolarını doğru yorumlamalarıyla nasıl ilişkilidir?
(K12; seçim kaydı `plans/konu_secimleri/2026-12-08.json`, `kosu.toml` içinde SHA-256 ile bağlı.)

Kararlar yalnız künye ve özete dayanır ("(özete göre)"). Tam metinler bu aşamada okunmadı. Hakem durumu dergi
düzeyindedir; makaleye özgü hakem kanıtı değildir. **Liste onaylanmadı; `approve` kullanıcıya aittir.**

Kanıt grubu ve rol kimlikleri tarihsel adlarını korur. Bu koşudaki anlamları:
- `dogrudan_ssbi` / `cekirdek_ssbi` = **çekirdek**: veri, grafik, görselleştirme veya sayısal okuryazarlık ölçülüyor ve
  pano ya da grafik yorumlama doğruluğuyla ilişkilendiriliyor. Çalışan veya meslek örneklemi.
- `genel_bi` / `destekleyici_ssbi` = **destekleyici**: aynı ilişki hasta, öğrenci ya da genel nüfus örnekleminde; veya
  çalışan örnekleminde bilişsel yük, kullanılabilirlik ya da okuryazarlık ölçülmeden yorum doğruluğu.
- `kuramsal` / `tanim_kuram` = ölçüm aracı, tanım, durum raporu.

### Sayılar
- Havuz: 603 tekil kayıt (17 sorgu, 63 tekrar birleşti, havuz dışı 0).
- Ağsız uygunluk: 71 kayıt özetiyle tek tek okundu (`okundu: true`). 11 özetsiz kayıt yalnız başlıkla değerlendirildi
  (6'sı belirsiz → İnsana Sor). 521 kayıt başlık taramasıyla kapsam dışı.
- Doğrulama (`enrich` + `check-pages --konumlar`): yalnız yüksek/orta/belirsiz 45 kayıt.
- Öneri: **15 Dahil** (5 çekirdek, 5 destekleyici, 5 kuram), **30 İnsana Sor** (1 öncelik-1, 23 öncelik-2,
  6 öncelik-3), **558 Hariç**.
- Kural dışı karar (8, `kural: "eleyici"`): A42, A160, A328, A573 çekirdekten destekleyiciye; A29, A59, A154, A223
  Dahil'den İnsana Sor'a (ölçüm kaynağı sayısı artırılmadı).
- Üstteki sayım tablosu **kanıt grubuna** göre sayar (Dahil'de "Doğrudan kanıt 9"). Bunun 4'ü (A42, A160, A328,
  A573) grup olarak doğrudan, ama rol olarak destekleyicidir; çekirdek rolündeki kaynak sayısı 5'tir.

### Önerilen set
| Rol | Kimlik | Kısa gerekçe (özete göre) | Hakem | Erişim |
|---|---|---|---|---|
| çekirdek | A14 | 195 hemşire: düşük sayısal + grafik okuryazarlığı görsel veri kavramasını düşürüyor | dolaylı (dizin) | tam metin |
| çekirdek | A01 | Öğretmenler: düşük VL, öğrenme analitiği panosunda daha yüzeysel yorum | dolaylı (dizin) | özet |
| çekirdek | A418 | 23 öğretmen: grafik okuryazarlığı ilerleme grafiği kavramanın bazı boyutlarıyla ilişkili | dolaylı (dizin) | tam metin |
| çekirdek | A71 | 1.219 kamu çalışanı, Mini-VLAT: %57,8 doğru; yaş, eğitim ve birime göre fark | dolaylı (dizin) | özet |
| çekirdek | A161 | 1.306 kamu çalışanı, Mini-VLAT: yanıt verme ve doğruluk farklı etmenlerle ilişkili | dolaylı (dizin, makale izi) | özet |
| destekleyici | A42 | 23 öğretmen: veri öyküleme, düşük VL'de bilişsel yükü azaltıyor | dolaylı (dizin) | tam metin |
| destekleyici | A160 | Grafik okuryazarlığı pano kullanılabilirliğinin en iyi yordayıcısı | dolaylı (dizin, makale izi) | özet |
| destekleyici | A328 | Öğretmen ve aday öğretmen: grafik yorum hatası; video müdahalesi doğruluğu artırıyor | **doğrulandı** (dergi politikası) | tam metin |
| destekleyici | A573 | Finansal planlamacılar: risk okuryazarlığı doğru seçimle ilişkili değil (ayrışan kanıt) | dolaylı (dizin) | özet |
| destekleyici | A293 | Göz izleme: düşük grafik okuryazarlığında yanıltıcı eşleme ve yanlış yorum | dolaylı (dizin) | tam metin |
| kuram | A02 | VLAT test geliştirme | dolaylı (dizin) | özet |
| kuram | A45 | Mini-VLAT (A71 ve A161'in aracı) | dolaylı (dizin) | tam metin |
| kuram | A85 | Veri görselleştirme okuryazarlığı çerçevesi (DVL-FW) | dolaylı (dizin) | özet |
| kuram | A171 | 5 araç, 230 madde: puanlar madde tasarımına bağlı (yanıltıcı tasarım) | dolaylı (dizin) | tam metin |
| kuram | A195 | Görselleştirme okuryazarlığı durum raporu ve taksonomi | dolaylı (dizin) | özet |

Hakem durumu "dolaylı", yalnız dizin veya yayıncı beyanı demektir. Derginin politika sayfası okunamadı. Sentezde
"hakemli dergide" diye sunulabilir; "hakem süreci doğrulandı" denmemelidir.

### İnsana Sor — öncelikli
- **Öncelik-1: A27.** "Graph literacy and business intelligence: Investigating user understanding of dashboard data
  visualizations" (2015). Konuya en yakın kayıt: BI panosunda grafik okuryazarlığı ve güven–performans ayrışması.
  Ancak kayıt yalnız bir üniversite deposunda (White Rose). Yayın türü ve hakem durumu belirsiz (K3). Asıl yayın yeri
  bulunursa çekirdek olabilir.
- **Öncelik-3 ama içerik açısından önemli: A32** (Learning and Individual Differences, 2026). Başlığa göre aday
  öğretmenlerin pano verisini anlama becerisi ve ilişkileri. Özet yok, dergi dolaylı hakemli. Olası çekirdek; özet
  veya tam metin okunarak karar verilmeli.
- **A104** (IEEE CG&A, pano kullanıcılarının uygulamaları) ve **A80** (yanıltıcı görselleştirmeler ve veri
  okuryazarlığı desteği): özet yok.
- **Öncelik-2:** destekleyici adaylar (A07, A56, A70, A316, A404, A186, A163, A602, A310, A97, A354, A177, A193, A20,
  A47, A58, A464) ve ölçüm kaynakları (A29, A59, A154, A223).

### Kanıt sınırları
- **İş zekâsı kullanıcısına özgü kanıt zayıf.** Önerilen çekirdeğin hiçbiri kurumsal BI panosu kullanan çalışan
  örneklemi değil: hemşireler, öğretmenler, kamu çalışanları. BI'ye doğrudan değinen A27 İnsana Sor'da. A20 (bankacılık
  BI) yorum doğruluğunu ölçmüyor. Bulgular "iş zekâsı kullanıcıları"na genellenirken bu sınır yazılmalı.
- **Pano ile genel grafik ayrımı.** A71, A161 ve A418 pano değil genel grafik yorumlama ölçüyor. A14 klinik panoları
  bağlam olarak anıyor; ölçülen materyal grafik formatları.
- **Okuryazarlık ölçümü farklı.** GLS ve SGL, VLAT ve Mini-VLAT, öz-bildirim ve sayısal okuryazarlık testleri birbirinin
  yerine geçmez. A163 ve A171 testlerin farklı bileşenleri ölçtüğünü, puanların madde tasarımına bağlı olduğunu
  bildiriyor.
- **Olası örneklem örtüşmesi.** A71 ve A161, aynı ülkenin kamu kurumunda Mini-VLAT kullanıyor (1.219 ve 1.306 kişi).
  Aynı veri kaynağı olabilir; tam metinde kontrol edilmeli, iki bağımsız kanıt gibi sayılmamalı.
- **Erişim.** Dahil edilen 15 kaynağın 7'si tam metin, 8'i yalnız özet. Özetten okunan kaynakta yöntem ayrıntısı veya
  sayfa numarası türetilmez.
- **Hakem.** Yalnız A328 dergi politika sayfasıyla doğrulandı; diğerleri dolaylı.

### Tarama kapsamı ve sınırları
- **Çalışan sorgular:** 17'si de hatasız. Crossref C01–C11 (ilgililik sıralı, her biri ilk 20; ön-filtre sonrası
  1–20 kayıt kaldı) ve OpenAlex O01–O06 (başlık + özet, Boolean).
- **OpenAlex kesilmesi.** O01–O05 toplam sonucu 100'ü aştı (158, 187, 196, 117, 723). Her birinden yalnız ilk 100
  alındı. Özellikle O05'te ("data literacy" + BI/analitik) 623 kayıt incelenmedi. O06 (TR) 49 kaydın tamamı alındı.
- **Ön-filtre.** C06 (iş yerinde veri okuryazarlığı) 20 kayıttan 19'unu eledi; C03'te 16'sı elendi. İş yeri örneklemli
  Crossref kapsamı dar kaldı.
- **TR kapsam.** DergiPark ve TR Dizin bağlayıcısı yok. TR sorgular (C09, C10, O06) eğitim ve ölçek uyarlaması ağırlıklı
  sonuç verdi; çalışanlarda pano yorumu üzerine TR çalışma bulunmadı. Bu, taramanın sınırıdır, araştırma boşluğu
  kanıtı değildir.
- **Temel kaynak.** C11 (1995–2014) ile 7 kayıt kaldı. Galesic ve Garcia-Retamero (2011) grafik okuryazarlığı ölçeği
  havuzda ayrı kayıt olarak yok; A163 ve A110 özetlerinde anılıyor.
- **OpenAlex yanıtları.** Yanıtlardaki `notice` alanı (API anahtarı önerisi) veri olarak kaydedildi, uygulanmadı.
- **Maliyet.** OpenAlex 6 × 0,001 $ = 0,006 $ (ücretsiz günlük bütçeden); Crossref, DOAJ ve sayfa kontrolleri ücretsiz.
  Ücretli API çağrısı yok. `check-pages` 168 yeni istek yaptı; indirilen sayfa ve PDF'ler motor üzerinden
  `raw/2026-12-08/` altına yazıldı.
