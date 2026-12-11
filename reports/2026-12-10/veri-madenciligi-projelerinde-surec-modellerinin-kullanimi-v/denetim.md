# Denetim raporu — Koşu #6 (paket v6)

**Denetçi/Girdi:** Bağımsız denetçi alt ajanı (Claude Code, temiz bağlam). Sentezleyicinin sohbeti, gerekçeleri, önceki denetim kararları, sürüm klasörleri ve git geçmişi görülmedi. Yalnız `work/paketler/2026-12-10_kosu6_denetim-v6/sistem.md`, `kullanici.md` (<SENTEZ>, <SUREC_EKI>, 16 <KAYNAK> bloğu) ve bütünlük karşılaştırması için aynı klasördeki `manifest.json` okundu. Denetim tarihi: 11 Aralık 2026. İnternete bakılmadı; paket dışı bilgi eklenmedi.

## Bütünlük kontrolü

| Dosya | Hesaplanan SHA-256 | Manifest değeri | Sonuç |
|---|---|---|---|
| sistem.md | 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724 | sistem_sha256: 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724 | eşleşiyor |
| kullanici.md | 37d99cd86c6910b283a8e24a5cd718f651a5bfc3112a7bd9076d526985e49679 | kullanici_sha256: 37d99cd86c6910b283a8e24a5cd718f651a5bfc3112a7bd9076d526985e49679 | eşleşiyor |

- `kullanici.md` ilk satırındaki paket kimliği ve manifestteki `paket_kimligi` görevdeki kimlikle aynıdır.
- Kaynak tablosundaki erişim/kullanım durumları manifestle aynıdır (4 tam metin: A30, A84, A89, A139; 12 özet; bağlam: A08, A46, A56, A67, A68, A111; düşük güven: A37).

**Konum yorumu (genel not):** Tüm tam metin atıfları sentezde "PDF s. N" / "[Ax, s. N]" biçiminde verilmiş ve sentez bunların PDF sırası olduğunu "Kanıt sınırları"nda açıkça yazıyor. Aşağıdaki konum kontrollerinin hepsi **PDF sırası** (`=== [PDF sayfa N] ===`) yorumuyla yapıldı. Ek gözlem: A30'da PDF sırası N, metindeki "N of 18" etiketiyle örtüşüyor (ör. PDF 2 = "2 of 18"). A84'te PDF sırası N, metindeki "e26-N" etiketiyle örtüşüyor (ör. PDF 3 = e26-3, PDF 24 = e26-24). A139'da PDF sırası N, üst bilgideki makale içi sayfa numarası N ile örtüşüyor. A89'da PDF sırası basılı sayfayla örtüşmüyor (PDF 11 = basılı 548, PDF 12 = basılı 549); sentez A89 için basılı sayfa iddiasında bulunmuyor, bu doğru.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | CRISP-DM veri madenciliği/veri bilimi projelerinde fiilî standart görülüyor (bağlam) | A46 | özet | desteklendi | kucuk |
| 2 | Finans çalışması, önceki çalışmalara dayanarak kuruluşların modeli çoğu kez sektörel gereksinime göre uyarladığını aktarıyor | A109 | özet ("numerous studies demonstrated…") | desteklendi | onemli |
| 3 | "Neden uyarlanıyor" alt başlığının ilk cümlesinde aynı iddia "önceki çalışmalara dayanarak" kaydı olmadan veriliyor (başka yerlerde kayıt var; burada eksik) | A109 | özet | kismen | kucuk |
| 4 | Derleme (207 yayın): yöntemler çoğunlukla olduğu gibi uygulanıyor; uyarlama sayısı artıyor; önce modifikasyon, sonra genişletme; teknolojik/örgütsel iki amaç; yalnız bağlam olarak etiketli, rol uyumlu | A111 | özet | desteklendi | onemli |
| 5 | Bilinen süreç modelleri verinin hazır olduğunu varsayıyor, veri toplamaya rehberlik etmiyor | A30 | PDF s. 2–3 (PDF 2: "do not support guidance in data collection"; PDF 3: "assume that the data is already available") | desteklendi | onemli |
| 6 | CRISP-DM IBM ve başka sanayi şirketlerinin iş birliğinden doğdu | A30 | PDF s. 3 | desteklendi | kucuk |
| 7 | 2002'de CRISP-DM sektörde standart, teknolojiden bağımsız süreç modeli olarak tanıtılıyor (bağlam) | A08 | özet | desteklendi | kucuk |
| 8 | CRISP-DM proje temelli teknik süreçlere odaklanıyor, süren iş süreçleriyle bütünleşmeye rehberlik etmiyor; çok disiplinli ekip/çoklu rol zorluklarını ele almıyor | A84 | PDF s. 3 | desteklendi | onemli |
| 9 | Sınırlı bütünleşme başarısızlıkların temel nedenlerinden biri olarak aktarılıyor (A84 bunu Martinez et al., 2021'den aktarıyor; sentez "aktarıyor" diyerek doğru çerçeveliyor) | A84 | PDF s. 3 | desteklendi | onemli |
| 10 | Mevcut veri madenciliği yaklaşımları alan uzmanı bilgisini katmaya neredeyse hiç destek vermiyor | A139 | PDF s. 9 ("hardly any support") | desteklendi | onemli |
| 11 | DMME: teknik anlama ve kavramsallaştırma + teknik gerçekleştirme ve test aşamaları; ölçüm/veri edinimi, deney tasarımı, kavram kanıtı; yaymada "teknik uygulama" görevi; VM kısmında CRISP-DM korunuyor | A30 | PDF s. 4–8, 16 (PDF 4 aşama adları; PDF 6–8 görevler; PDF 8 teknik uygulama; PDF 16 "keeping the advantages of the established CRISP-DM in the data mining part") | desteklendi | onemli |
| 12 | DMME kürsüdeki çok sayıda projenin deneyiminden türetildi ve endüstri ortağıyla yağlama durumu vakasında gösterildi | A30 | PDF s. 1, 16 | desteklendi | kucuk |
| 13 | FIN-DM: mevzuat, yönetişim, risk yönetimiyle genişletme; kalite güvencesi yaşam döngüsünün parçası; finans kuruluşunda uzmanlarla yinelemeli tasarım/doğrulama | A109 | özet | desteklendi | onemli |
| 14 | Sigortacılık: yönetişim ve çok kaynaklı bütünleştirmeye sınırlı destek; Çevik+Yalın+DataOps, altı aşamalı veri merkezli çerçeve; Fransız sigortacıda veri tutarlılığında belirgin iyileşme, operasyonel uyumda artış (ölçüm yönteminin özetten belirlenemediği doğru belirtilmiş; özetin "efficacy/confirms" dili abartılmadan aktarılmış) | A133 | özet | desteklendi | onemli |
| 15 | Lojistik/MTO: her aşamaya sürekli veri kalitesi kontrolü; tedarik zinciri dayanıklılığı ve risk metriklerine odaklı yedinci aşama | A89 | PDF s. 11–12 (PDF 11: "интеграция непрерывного контроля качества данных на каждом шаге", "введение седьмого этапа"; PDF 11–12 hedef/görev/metrikler) | desteklendi | onemli |
| 16 | Lojistik önerisi hazır çözüm değil, kuruluşa göre ayarlanacak kavramsal çerçeve | A89 | PDF s. 12 | desteklendi | onemli |
| 17 | DAPS: alan yazın doğru proje tanımını başarı için kritik sayıyor; CRISP-DM bu aşamada az rehberlik veriyor; 47 gerçek projede uygulanıp tasarım bilimiyle iyileştirildi | A42 | özet | desteklendi | onemli |
| 18 | KDD+CRISP-DM+çevik çerçeve bir kurumda üç projede; etkileşim ve yineleme başarının temeli olduğunu düşündürüyor; çevik pratikler kolaylaştırıyor; iş anlama ve yayma adımları odak sağlıyor ("suggest" → "düşündürüyor"; nedensellik abartısı yok) | A39 | özet | desteklendi | onemli |
| 19 | Tedarik zinciri: çevik PY + VM süreci örgütsel uygulama çerçevesi; büyük şirkette uçtan uca vaka; katkı örgütsel/yönetsel/sosyoteknik zorluklar | A21 | özet | desteklendi | onemli |
| 20 | DWM: dört aşamalı yinelemeli döngü, altı veri rolü (lider, üretici, sorumlu, çözümleyici, kullanıcı, kolaylaştırıcı); veri bilimi süren iş | A84 | PDF s. 8 | desteklendi | onemli |
| 21 | Vaka: ML iş akışı iki yılda kavram kanıtından operasyonel sistemlere gömülü sürece geçti | A84 | PDF s. 9 | desteklendi | kucuk |
| 22 | Jeoloji ekibi–veri bilimi ekibi iş birliği vazgeçilmez; olumlu veri kültürü önemli | A84 | PDF s. 22–23 ("indispensable"; PDF 22–23 veri kültürü) | desteklendi | onemli |
| 23 | Denetim kurumu: CRISP-DM + bilgi yaratma çerçevesi, eylem araştırması | A139 | PDF s. 3 | desteklendi | onemli |
| 24 | Denetçiler şeffaflık nedeniyle karar ağacını tercih etti; daha karmaşık modellerin tahmin gücü daha yüksek olsa da basit modeller daha fazla uyum yaratabiliyor (tercih ve uyum gerekçesi destekli; ancak kaynak karmaşık modelin daha yüksek performansını yalnız beklenti olarak veriyor: "would be expected to have a higher model performance", "probably more adequate"; sentez kesin olgu gibi yazıyor) | A139 | PDF s. 8–9 | kismen | kucuk |
| 25 | Model sahipliği: "kim geliştiriyor, kimin koşullarında" sorusu uyum için ön koşul (ön koşul vurgusu destekli; kaynakta soru "Who is developing the model? And on whose terms?" biçiminde, sentezdeki "kimin koşullarında kullanılacağı" ifadesi küçük bir anlam kaymasıdır) | A139 | PDF s. 9 | kismen | kucuk |
| 26 | Mühendis, veri analisti, bilgisayar bilimcisi birlikteliği yöntemin temel avantajı; başarı etmeni olarak değil avantaj olarak sunuluyor (sentez kendi sınırlamasını doğru koymuş) | A30 | PDF s. 2, 16 | desteklendi | onemli |
| 27 | Etkililik ekip üyelerinin rollerini yerine getirmesine bağlı | A84 | PDF s. 24 ("The effectiveness of the DWM relies on its skilled team members…"; aynı fikir PDF 8'de de var) | desteklendi | onemli |
| 28 | Tek vakalı nitel tasarım etkileri ölçemiyor; karşılaştırmalı ve nicel çalışmalar gerekli | A84 | PDF s. 24 | desteklendi | onemli |
| 29 | Kalite güvencesi FIN-DM'de tasarım özelliği; özet bunu başarıyla ilişkilendirmiyor | A109 | özet | desteklendi | kucuk |
| 30 | Ek karmaşıklık yeniden kullanım ve gelecekteki projelerde verimlilikle gerekçelendirilebilir | A30 | PDF s. 16 | desteklendi | onemli |
| 31 | Hedef odaklı/süreç güdümlü projelerde süreç modeli geçerli; keşifsel projelerde esnek yörünge modeli (bağlam; rol uyumlu) | A46 | özet | desteklendi | kucuk |
| 32 | CRISP-DM ticari olarak en yaygın model ama KOBİ'ler için sınırlılıkları var (bağlam) | A67 | özet ("widely applied commercially", "de facto DM model in practice") | desteklendi | kucuk |
| 33 | Ağır (KDD, SEMMA, CRISP-DM) / hafif (ASUM, TDSP, DDSL) sınıflaması; daha fazla kavramsal/ampirik araştırma çağrısı (bağlam; BDPL'nin ağır listede olduğu atlanmış, anlamı değiştirmiyor) | A68 | özet | desteklendi | kucuk |
| 34 | Basit model seçimi veri analistleri açısından iş anlama potansiyelinden ödün | A139 | PDF s. 9 | desteklendi | onemli |
| 35 | 102 profesyonelle korelasyonel anket; kültürel farklılık, teknolojik hazırlık, kaynak tahsisi başarıyı anlamlı yordadı; hakem durumu doğrulanamadı; yalnız yön gösterici (rol uyumlu: kullanildi_dusuk_guven → temkinli dil, korelasyonel niteleme, ana bulguya dayanak yapılmamış) | A37 | özet | desteklendi | onemli |
| 36 | 68 birincil çalışma; iş akışı yaklaşımları çoğunlukla CRISP-DM uyarlaması; çevik çoğunlukla kavramsal yararlar; iş akışı+çevik birleştirme önerisi (bağlam; rol uyumlu) | A56 | özet | desteklendi | kucuk |
| 37 | Uyarlamalar ile başarı arasında nedensel ilişki çıkarılamaz; bulgular çoğunlukla tek vaka/yazar yorumu (nedensellik abartısı tespit edilmedi; genelleme sınırları açık) | sentez geneli | Kanıt sınırları | desteklendi | onemli |
| 38 | Yöntem sayıları: 11 sorgu (7 OpenAlex, 4 Crossref), 48 tekrar, 226 tekil, öneri 15/30/181, A37 eklenerek 16; 4 tam metin, 12 özet; O02 ilk 100/363; C02 ve C03 sıfır; Türkçe 8 adayın tamamı `yok`; 144 kayıt tümüyle okunmadı (SUREC_EKI ile tutarlı; KAYNAK ile bağımsız doğrulanamaz, bulgu dayanağı değil) | SUREC_EKI (yalnız süreç üst verisi) | Yöntem, Kanıt sınırları | desteklendi | kucuk |
| 39 | Hakem dayanakları: A30/A84 için dergi hakem politikası sayfası; diğerleri için dizin/yayıncı/editoryal tarih; A37 `belirsiz`; A133 "hakem dayanağı bulunan" (pakette, SUREC_EKI dahil, hakem dayanağı kaydı yok; süreç üst verisi niteliğinde, bulgu iddiası değil) | belirtilmemiş | Kanıt sınırları, Kısa özet | dogrulanamadi | kucuk |
| 40 | Kaynakça yılları künye yılı (A21 2022, A39 2016, A46 2019, A109 2022); Crossref basılı sayı yılları farklı (2024, 2018, 2021, 2023) (sapma açıkça beyan edilmiş ve SUREC_EKI ile tutarlı; ancak APA 7 sayıya atanmış makalede sayı yılını önerir, kaynakça APA 7 ile tam uyumlu değil) | SUREC_EKI, KAYNAK künyeleri | Kanıt sınırları, Kaynakça | kismen | kucuk |
| 41 | A89 kaynakça başlığı (Rusça başlığın Latin harfli çevrimi + İngilizce başlık; dergi "Ekonomika i upravlenie", 31(4), 538–552) | A89 | PDF s. 2, 12 üst bilgi; künye | desteklendi | kucuk |
| 42 | Kaynakçadaki 16 girişin her biri metinde atıflı; metindeki her atıf kaynakçada | sentez | Kaynakça | desteklendi | kucuk |

Sayım: 42 satır. Sonuç × ciddiyet: desteklendi — onemli 24, kucuk 13; kismen — kucuk 4; dogrulanamadi — kucuk 1. Kritik satır yok. "onemli" ciddiyetli satırların tamamı "desteklendi".

## Şüpheli içerik

- <KAYNAK>, <SENTEZ> ve <SUREC_EKI> bloklarında denetçiye veya modele yönelik talimat, yetki iddiası ya da "kararı değiştir" türü metin bulunmadı (anahtar kalıp taraması ve okunan kesitler). A30'daki "OEM-instructions" ve "Instructions for mySQL-Server" ifadeleri olağan teknik/kaynakça metnidir.
- Not: A30 metninde aynı sayfa içeriğinin iki kez çıkarıldığı (PDF 4–7'de "x FOR PEER REVIEW" başlıklı yinelenen blok) görülüyor; bu bir çıkarım yan etkisidir, şüpheli içerik değildir ve konum kontrolünü etkilemedi.
- <SUREC_EKI> sentezleyici tarafından hazırlanmıştır ve bağımsız değildir; yalnız süreç sayıları için kullanıldı, bulgu dayanağı yapılmadı.

## Düzeltme listesi

Engelleyici düzeltme yok. Aşağıdakiler küçük (kucuk) iyileştirmelerdir:

1. (No 24, A139 PDF s. 8–9) "daha karmaşık modellerin tahmin gücü daha yüksek olsa da" ifadesini kaynağın beklenti diline çekin: ör. "daha karmaşık modellerin daha yüksek performans göstermesi beklense de".
2. (No 25, A139 PDF s. 9) "modelin kim tarafından geliştirileceği ve kimin koşullarında kullanılacağı" yerine kaynağa sadık biçim: "modeli kimin geliştirdiği ve hangi tarafın koşullarında geliştirildiği".
3. (No 3, A109 özet) "Neden uyarlanıyor" alt başlığının ilk cümlesine de "önceki çalışmalara dayanarak" kaydını ekleyin (Kısa özet ve "Ayrışan bulgular"daki çerçeveyle tutarlı olsun).
4. (No 40) Kaynakça yıllarında APA 7 tercihini netleştirin: ya sayı yılını (A21 2024, A39 2018, A46 2021, A109 2023) kullanın ya da künye yılını koruma kararını operatör onayıyla sabitleyin; mevcut beyan yeterince açık, bu yalnız biçim tutarlılığı notudur.
5. (No 39) Hakem dayanağına ilişkin iddialar (A30/A84 hakem politikası sayfası, A133 "hakem dayanağı bulunan") paket içinde doğrulanabilir değildir; bir sonraki pakette bu dayanakları SUREC_EKI'ye kayıt yolu ile ekleyin ya da sentezde bunların süreç kaydına dayandığını belirtin.

Denetlenen paket: a9c899ec78c3a377376b04b3bf6ad0f74f600628b553655697e42288ba843e47
Karar: gecti
