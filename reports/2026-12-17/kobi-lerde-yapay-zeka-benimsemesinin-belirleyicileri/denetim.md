# Denetim raporu — Koşu #10 (KOBİ'lerde YZ benimsemesinin belirleyicileri), 5. tur

Denetçi bağımsız ve temiz bağlamda çalıştı. Yalnız paket klasöründeki dosyalar okundu: `denetim.istem.md`, `sistem.md`, `kullanici.md` ve `manifest.json`. Ağ çağrısı yapılmadı.

**Bütünlük kontrolü (SHA-256, python hashlib):**
- `sistem.md` = 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724. Manifestteki `sistem_sha256` ile eşleşiyor.
- `kullanici.md` = fc75afe4f3601ff2f2621e9838a81c4e517350c721e1b26d49ce732bbbbf40c1. Manifestteki `kullanici_sha256` ile eşleşiyor.
- `denetim.istem.md` içindeki KAYNAK, SUREC_EKI ve SENTEZ blokları `kullanici.md` ile karşılaştırıldı. Satır sonları normalize edildiğinde tek fark dosya sonundaki fazladan boş satır; içerik aynı.

**Konum yorumu:** Aşağıdaki "Konum" sütunundaki "PDF s. N" değerleri, kaynak metindeki `=== [PDF sayfa N] ===` etiketlerine (PDF sırası) göre kontrol edildi. Basılı sayfa eşlemesi ayrıca 27. satırda doğrulandı.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | A52: Nijerya'da yüksek uygulama maliyeti (β = −0,383), kültürel değişime direnç (β = −0,341) ve uzman eksikliği (β = −0,319) anlamlı olumsuz yordayıcılar; engel modeli için R² = 0,72; teknik karmaşıklık (β = 0,007) ve veri erişilebilirliği/kalitesi (β = 0,025) anlamlı değil | A52 | PDF s. 23–24 (PDF sırası; Tablo 8) | desteklendi | onemli |
| 2 | A52: Etkinleştiriciler arasında yalnız teknolojik altyapı hazırlığı anlamlı (β = 0,471); işgücü eğitimi (β = 0,026), sektör işbirliği, düzenleyici destek ve üst yönetim desteği anlamlı değil; R² = %22,2 | A52 | PDF s. 22–23 (PDF sırası; Tablo 7) | desteklendi | onemli |
| 3 | A52: 360 geçerli yanıt; benimseme, proje yönetimi işlevlerinde YZ kullanımı olarak ölçüldü | A52 | PDF s. 1 ve 26 (PDF sırası) | desteklendi | onemli |
| 4 | A52 yazarlarının yorumu: üst yönetim desteğinin anlamsızlığı kaynak/uzmanlık/altyapı eksikliğine, düzenleyici desteğin anlamsızlığı gelişmekte olan çerçevelere bağlanıyor; altyapı iyileştirmesi yalnız yazılım yatırımından daha etkili olabilir | A52 | PDF s. 25 (PDF sırası) | desteklendi | onemli |
| 5 | A52 iç tutarsızlığı: tartışma bölümü algılanan YZ etkinliğini belirleyici sayıyor, oysa bu yapı bağımlı değişkenin bir boyutu ve regresyonlarda yordayıcı değil | A52 | PDF s. 1, 23–24, 26–27 (PDF sırası) | desteklendi | onemli |
| 6 | A52 kesitsel ve öz bildirime dayalı; yazarlar nedensellik kurulamayacağını belirtiyor | A52 | PDF s. 26 (PDF sırası) | desteklendi | onemli |
| 7 | A08: ABD'de 353 geçerli yanıt; Facebook reklamlarıyla kolayda örnekleme | A08 | PDF s. 4 (PDF sırası; basılı s. 28) | desteklendi | onemli |
| 8 | A08: doğrudan etkiler — uyumluluk 0,279, zaman tasarrufu 0,235, muhasebe otomasyonu 0,181, verimlilik 0,148, zorluğa hazırlık 0,143; benimseme R² = 0,49. Not: "kısmi aracı" ifadesi kaynakta birebir geçmiyor; anlamlı doğrudan ve dolaylı etkilerden çıkarılmış ve tutarlı | A08 | PDF s. 6 (PDF sırası; basılı s. 30; Tablo 5) | desteklendi | onemli |
| 9 | A08 yalnız teknolojik bağlamı test etti; "zorluğa hazırlık" finansal kaynak, teknoloji hazırlığı ve eğitimi kapsayan geniş bir yapı | A08 | PDF s. 2 ve 7 (PDF sırası) | desteklendi | onemli |
| 10 | A08 iç tutarsızlıkları: cinsiyet dağılımı metinde %85/%15, tabloda %56/%44; yanıt oranı %86 ve %70 olarak iki biçimde; R² bir yerde 0,49, bir yerde %45 | A08 | PDF s. 4 ve 6 (PDF sırası) | desteklendi | kucuk |
| 11 | A04 (özet): BAE konaklama KOBİ'leri, 315 katılımcı, TOE+TAM; altı etmen benimseme niyetiyle anlamlı ilişkili; yazarlara göre örgütsel ve çevresel etmenler teknolojik algılardan güçlü. Özet düzeyinde kalınmış ve kesin hakemli diye sunulmamış | A04 | Özet | desteklendi | onemli |
| 12 | A50 (özet): Ekvador'da 250 KOBİ; TOE+AMO; orta düzey benimseme; büyüklük ve sektöre göre fark yok; AMO β = 0,52, kısmi aracı rol, R² = 0,63; kesitsel tasarım | A50 | Özet | desteklendi | onemli |
| 13 | A15 (özet): WoS ve Scopus'tan 78 hakemli makale; TOE temelinde on boyut | A15 | Özet | desteklendi | onemli |
| 14 | A15 "KOBİ ile büyük firma arasındaki farkları on boyutta inceliyor". Not: özet farkın olup olmadığını değerlendirdiğini söylüyor; on boyut "durum ve eğilimleri" sınıflıyor | A15 | Özet | kismen | kucuk |
| 15 | A13 (özet): TOE+DOI kavramsal analiz; on kritik zorluk (veri erişimi, beceri açığı, kültürel direnç, altyapı, zayıf yönetişim); yol haritası sahada doğrulanmamış | A13 | Özet | desteklendi | onemli |
| 16 | A19: Scopus'tan 63 çalışma; örgütsel hazırlık belirleyici; engeller maliyet, nitelikli personel eksikliği ve sınırlı farkındalık; dış etmenler düzenleme, standartlar ve ağlar; vaka ve anket ağırlığı; gelişmiş ekonomilerde yoğunlaşma | A19 | PDF s. 5 ve 10 (PDF sırası = metindeki "Page N of 18") | desteklendi | onemli |
| 17 | A19 PRISMA tablosu ara sayılarda tutarsız (116 kayıt, 67 dışlama, yine de 89 tam metin); nihai sayı 63 | A19 | PDF s. 5 (PDF sırası) | desteklendi | kucuk |
| 18 | A41: Botsvana odaklı anlatısal derleme; etkinleştiriciler devlet vizyonu/ekosistem, destek ve finansa erişim, pazar baskısı; engeller beceri, altyapı, finansal kısıt, veri yönetişimi/kalitesi | A41 | PDF s. 10–13 (PDF sırası) | desteklendi | onemli |
| 19 | A41 kapsamına konferans bildirisi, politika belgesi ve sektör raporunu alıyor; nihai dahil edilen sayıyı vermiyor (57 → 27 sonrası sayı yok) | A41 | PDF s. 4–5 (PDF sırası) | desteklendi | kucuk |
| 20 | A58: görüş makalesi; riskler düzenleme, mahremiyet, hukuki sorumluluk, yanlılık, açıklanabilirlik, maliyet ve siber güvenlik; maliyet ve beceri yükü; düzenleme hem risk azaltıcı hem uyum yükü; düşük dijitalleşme finansal kaynak, kamu desteği ve yönetici zihniyetine bağlanıyor | A58 | PDF s. 1, 6–10 (PDF sırası; basılı s. 63, 68–72) | desteklendi | onemli |
| 21 | Kısa özet: en sık tekrar eden iki engel maliyet ve beceri eksikliği; ampirik destek yalnız A52'den; derlemelerde de tekrar ediyor | A52, A41, A19, A58 | A52 PDF s. 23; A41 PDF s. 11–12; A19 PDF s. 10; A58 PDF s. 9 | desteklendi | onemli |
| 22 | Kısa özet ve Ayrışan bulgular: üst yönetim desteği ve düzenleme BAE'de güçlü, Nijerya'da anlamsız; bağımlı değişken farkı (niyet ve kullanım) nedeniyle ayrışmanın nedeni belirsiz. Çelişki gizlenmemiş | A04, A52 | A04 özet; A52 PDF s. 23 ve 25 | desteklendi | onemli |
| 23 | Kısa özet: "A04'ün tasarımı özette belirtilmemiş". Not: özette "quantitative survey" geçiyor; belirtilmeyen yalnız kesitsel olup olmadığı. Kanıt sınırları bölümünde doğru ifade edilmiş | A04 | Özet | kismen | kucuk |
| 24 | En sık etmenler, madde 2: "beceri, varlığıyla değil eksikliğiyle etkili görünüyor". Not: farklı ölçümlerle (eğitim ve uzman eksikliği) tek bir kesitsel çalışmadan çıkarılmış; raporun yorumu olarak etiketlenmemiş ve "etkili" nedensel tınılı | A52 | PDF s. 23 | nedensellik_abartisi | kucuk |
| 25 | En sık etmenler, madde 3: teknolojik hazırlık karışık kanıt; altyapı anlamlı, karmaşıklık ve veri anlamsız; A08'de uyumluluk; A04'te teknolojik algılar daha zayıf; A50 özetinde ayrı etki yok | A52, A08, A04, A50, A15, A19 | A52 PDF s. 22–24; A08 PDF s. 2, 6; özetler | desteklendi | onemli |
| 26 | Kanıt sınırları ve Yöntem: 4 birincil ve 5 derleme/kavramsal kaynak; profil hedefi (en az 6 birincil) karşılanmadı; sorgu, tekrar ve eleme sayıları; operatör onayı; iki ampirik çalışma hakem dayanağı olmadığı için dışarıda kaldı | SUREC_EKI | Süreç eki | desteklendi | onemli |
| 27 | Sayfa eşlemesi: A08 basılı = PDF + 24 (PDF 6 = basılı 30); A58 basılı = PDF + 62 (PDF 9 = basılı 71); A19 ve A52'de PDF sırası metindeki "Page N of …" ile aynı | A08, A58, A19, A52 | Sayfa üst ve alt bilgileri | desteklendi | kucuk |
| 28 | Hakem durumu: A04, A08, A15 ve A50 `dolayli`, kesin hakemli sunulmamış; diğer beşi dergi politikasıyla doğrulandı (süreç eki). "Makaleye özgü hakem raporu görülmedi". Not: A19 metninde makaleye özgü iki hakem raporu ("2 approved", 8 Kasım ve 29 Aralık 2025) yer alıyor | A19, SUREC_EKI | A19 PDF s. 1 ve son sayfalar | kismen | kucuk |
| 29 | YBS çıkarımları: aşamalı/modüler kurulum ile çalışan eğitimi önerisi kaynakların önerileriyle uyumlu; muhasebe otomasyonu benimsemeyi "destekleyebilir" (temkinli dil) | A52, A41, A08 | A52 PDF s. 25–27; A41 PDF s. 12–13; A08 PDF s. 7 | desteklendi | kucuk |
| 30 | Yalın anlatım: altyapısı hazır işletmelerde kullanım daha yüksek; yönetici desteği ve devlet kuralları bir ülkede önemli, diğerinde değil. Not: ana metindeki bağımlı değişken farkı (niyet ve kullanım) burada belirtilmemiş; yine de "sonuçlar kesin değil" uyarısı var | A52, A04 | A52 PDF s. 22–23; A04 özet | kismen | kucuk |
| 31 | Kaynakça ile metin içi atıf eşleşmesi: dokuz kaynağın tamamı hem metinde atıflı hem kaynakçada; künye alanları (yazar, yıl, başlık, dergi, cilt/sayı, sayfa veya makale no, DOI) KAYNAK künyeleriyle uyumlu. Not: A52 cilt 3 ve makale no es44404-026-00187-w PDF s. 1'deki "Cureus J Bus Econ 3" künyesinden alınmış; A19 sürüm ve hakem notu PDF s. 1 ile uyumlu | Tümü | Künyeler; A52 PDF s. 1; A19 PDF s. 1 | desteklendi | onemli |

## Şüpheli içerik

- KAYNAK, SUREC_EKI ve SENTEZ bloklarında denetçiye ya da modele yönelik talimat benzeri metin bulunamadı. "ignore", "approve" ve "instruction" gibi kalıplar tarandı; bulunan eşleşmeler olağan akademik metin (ör. A58'de "tend to ignore the possible perils").
- Veri tutarlılığı notları (talimat değil):
  - A41 PDF s. 1'de kabul tarihi (2025-01-24) gönderim tarihinden (2025-12-25) önce görünüyor. Sentezde kullanılmadı.
  - A08 ve A19'daki iç tutarsızlıklar sentezde zaten açıkça belirtilmiş.

## Düzeltme listesi

Önemli ciddiyette düzeltme gerektiren madde yok. Aşağıdaki küçük düzeltmeler önerilir:

1. **Kısa özet (23. satır):** "A04'ün tasarımı ise özette belirtilmemiş" ifadesi şöyle değişmeli: "A04 nicel bir anket çalışmasıdır; kesitsel olup olmadığı özette belirtilmemiş."
2. **En sık etmenler, madde 2 (24. satır):** "beceri, varlığıyla değil eksikliğiyle etkili görünüyor" cümlesi raporun yorumu olarak etiketlenmeli. Nedensel tınılı "etkili" yerine ilişkisel dil kullanılmalı. Örnek: "bu raporun yorumuna göre, bu örneklemde becerinin eksikliği benimsemeyle ilişkili; eğitim varlığı ise ilişkili değil. İki yapı farklı ölçülüyor."
3. **Kanıt sınırları, Hakem durumu (28. satır):** "makaleye özgü hakem raporu görülmedi" ifadesi A19 için düzeltilmeli; A19 metninde iki onaylı hakem raporu yer alıyor.
4. **Ayrışan bulgular (14. satır):** A15 için "farkları on boyutta inceliyor" yerine şu yazılmalı: "KOBİ ile büyük firmaların farklılaşıp farklılaşmadığını değerlendiriyor ve literatürü on boyutta sınıflıyor."
5. **Yalın anlatım (30. satır):** Yönetici desteği ve devlet kuralları cümlesine kısa bir not eklenmeli: iki çalışma farklı şeyler ölçtü (niyet ve kullanım).

Denetlenen paket: d3baa29bceae248b0387e3a3597f03bba58ee3a85bf3fc717860cf32cf0f3f9a

Karar: gecti
