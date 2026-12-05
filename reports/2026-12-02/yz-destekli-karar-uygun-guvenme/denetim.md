# Denetim raporu — Koşu #3, sentez v4

Bağımsız denetim; yalnız paketteki kaynak blokları, sentez bloğu ve (yalnız süreç üst verisi için) süreç eki kullanıldı.
Önceki denetimler, taslaklar ve sohbetler açılmadı. Girdi bütünlüğü: `sentez.md` SHA-256 `be85d3b4…a02a6` ve
`surec_eki_v4.md` SHA-256 `f77afa32…9ffa3` manifestteki değerlerle aynı (2026-12-05'te yeniden hesaplandı).

Konum yorumu: Tam metin kaynaklarda `s. 1` hem PDF sırası 1 hem de metinde görünen basılı sayfa 1 olarak kontrol edildi.
A38'de PDF sırası 2'nin başlığı "188:2" olduğundan PDF sırası 1 = makale (Article 188) içi sayfa 1; A01'de PDF sırası 2
"2 of 28" taşıdığından PDF sırası 1 = basılı sayfa 1. Her iki yorumda da iddialar bulundu.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | Güvenme doğru öneride hatalıya göre anlamlı ama küçük farkla yüksek (t222 = 4.2; d = 0.1) | A28 | özet | desteklendi | onemli |
| 2 | Göreli YZ güvenmesi %10,04, göreli kendine güvenme %85,6; yazar yorumu yüksek kendine güvenme | A28 | özet | desteklendi | onemli |
| 3 | Teknolojiye güvenme eğiliminin güven üzerinden pozitif dolaylı etkisi (0.024) | A28 | özet | desteklendi | onemli |
| 4 | Tıbbi deneyim YZ güvenmesini olumsuz yordar (dolaylı etki −0.001), etki çok küçük | A28 | özet | kismen | kucuk |
| 5 | Cohen d = 4.5 ile %1 artış tutarsız görünür; d vurgusu temkinli | A28 | özet | desteklendi | kucuk |
| 6 | Yüksek güven genel kabulü ve hatalı öneriyi kabulü artırmayla ilişkili | A124 | özet | desteklendi | onemli |
| 7 | Yüksek güven doğru öneriyi reddetme olasılığının düşüklüğüyle ilişkili | A124 | özet | desteklendi | onemli |
| 8 | Algılanan performans güvenle olumlu; güven–güvenilirlik uyumsuzluğu düşük doğrulukla ilişkili | A124 | özet | desteklendi | onemli |
| 9 | Güven doğru YZ önerisine güvenmeyle ilişkili; aşırı güvenme gözlenmedi | A15 | özet | desteklendi | onemli |
| 10 | Uzmanlık kendine güvenle olumlu, güvenle olumsuz ilişkili | A15 | özet | desteklendi | kucuk |
| 11 | A15 yalnız doğru öneri tarafını raporlar | A15 | özet | kismen | kucuk |
| 12 | Kişilik özellikleri güveni yordar, güven güvenmeyi etkiler (N = 250) | A64 | özet | desteklendi | onemli |
| 13 | Güven girdi aramayı ve uygulamayı yordar; düşük kaliteli öneriyi uygulamak performansı düşürür | A231 | özet | desteklendi | onemli |
| 14 | Öz-algılanan uzmanlık bilgi eksikken bile güvenmeyi azaltır | A231 | özet | desteklendi | kucuk |
| 15 | Bilişsel çatışma bağlamı; güven kullanımı yordar; güven–güvenme paradoksu | A267 | özet | desteklendi | onemli |
| 16 | Hatalı öneri kaliteyi doğrunun iyileştirdiğinden çok bozar (keşifsel) | A267 | özet | desteklendi | kucuk |
| 17 | Bildirilen güven–davranış ayrışmasını bildiren tek çalışma A267 | A267, A92 | özet | kismen | kucuk |
| 18 | YZ'ye güven zayıf performansla değişir; geri bildirimden hatalı çıkarım; iki güven kabulü zıt yönde etkiler | A149 | özet | desteklendi | onemli |
| 19 | Doğruluk değişince yönden bağımsız kendine güven düşer | A149 | özet | desteklendi | kucuk |
| 20 | Acemiler biraz daha doğru; iki grup kendi algoritmasını iskonto eder; katı kullanım en doğru | A92 | özet | desteklendi | kucuk |
| 21 | İlk tanıyla uyumlu öneride güven ve kabul artar; yüksek uzmanlık beyanı sapmada kuşkuculuk | A209 | özet | desteklendi | kucuk |
| 22 | Sezgi geçersiz kılmayla ilişkili; özellik tabanlı açıklamalar aşırı güvenmeyi artırmış | A263 | özet | kismen | kucuk |
| 23 | Güvenme ilk karara göre değişir; demografi işbirlikçi kararla ilişkili; güven ölçümü yok | A04 | özet | desteklendi | kucuk |
| 24 | Kavramsal bağlam: güvenme ile karar kalitesi karıştırılıyor | A309 | özet | desteklendi | kucuk |
| 25 | Aşırı güvenme tanımı (yanlış öneriyi de kabul) | A38 | s. 1 | desteklendi | kucuk |
| 26 | Açıklanabilirlik–güven bulguları karışık ya da sonuçsuz | A241 | özet | desteklendi | kucuk |
| 27 | 29 çekirdek çalışma; beş koşul; aşırı güvenmeyi azaltan müdahale yetersiz güvenmeyi artırabilir | A01 | s. 1 | desteklendi | kucuk |
| 28 | Rol uyumu: bağlam kaynakları yalnız bağlamda, düşük güvenli kaynaklar temkinli dille | A38, A01, A309, A241, A263, A04 | sentez geneli | desteklendi | onemli |
| 29 | YBS çıkarımı aktarım olarak ve temkinli sunulmuş | A124, A231, A267, A01 | özet; s. 1 | desteklendi | onemli |
| 30 | Tarama kapsamı (O03–O05 çalıştırılmadı, bütçe eşiği) | süreç eki S1 | Kanıt sınırları | desteklendi | kucuk |
| 31 | Hakem durumu üçlü sınıflaması ve kanıt türleri (2 dogrulandi, 13 belirsiz) | süreç eki S2 | Kanıt sınırları | desteklendi | onemli |
| 32 | Neumann künyesi kaynakçaya eklenmedi ifadesi | A92 | Kanıt sınırları; Kaynakça | celiski | kucuk |

### Satır notları

- **4:** Değer ve yön özette var. "Etki çok küçüktür" yorumu özette yok. Özet katsayının ölçeğini (standartlaştırılmış mı) vermez. Ayrıca −0.002 ile −0.001 aralığı nokta tahminini sınırda içerir. "Değer sayısal olarak küçüktür; ölçeği özette belirtilmemiştir" biçiminde yumuşatılmalı. Aynı ifade "Ayrışan bulgular" bölümünde ("küçük bir dolaylı etki") ve kaynak tablosunda da geçer.
- **5:** Özette d = 4.5 ve "only by an average of 1%" birlikte geçer. Tutarsızlık uyarısı yerinde ve sentezin kendi yorumu olarak işaretlenmiş.
- **11:** "Kanıt sınırları — Doğru/hatalı ayrımı" maddesi A15 için "yalnız doğru öneri tarafını raporlar" der. Oysa özet örneklem düzeyinde aşırı güvenmenin (hatalı öneriyi kabul) gözlenmediğini de bildirir. Güvenin ilişkilendirildiği taraf bakımından ifade doğrudur, ama düzey bulgusunu dışarıda bırakır. "Güveni yalnız doğru öneriye güvenmeyle ilişkilendirir; hatalı öneri tarafında yalnız aşırı güvenme gözlenmediğini bildirir" önerilir.
- **15:** Özet "lower trust in the ARS yet were behaviorally more influenced by it" der. Sentezdeki "insan uzman danışmana kıyasla" karşılaştırması, tasarımdaki kaynak manipülasyonundan (insan uzman ve ARS) çıkarılan makul bir okumadır. Bilişsel çatışma sınırı doğru aktarılmış.
- **17:** A92 özeti, kendi algoritmasından öneri almanın "perceived positively" olduğunu, ancak iki grubun öneriyi sıklıkla iskonto ettiğini bildirir. Bu da bildirilen tutum ile davranış arasında komşu bir ayrışmadır. Güven ölçülmediği için "tek çalışma" ifadesi teknik olarak doğrudur. Yine de bu ayrışmanın bir cümleyle anılması önerilir: A92'de güven değil, olumlu algı vardır.
- **18:** "Confidence in AI" güven olarak çevrilmiş ve parantezde belirtilmiş, uygun. "Etkilediği gösterilmiştir" ifadesi özetin kendi dilidir ("shown to affect"). Sentezdeki "Tasarım" uyarısı nedenselliği sınırlar.
- **22:** Kaynak desteği var. Ancak "Bu bulgu yalnız çalışmada kullanılan özellik tabanlı açıklamalarla sınırlıdır" cümlesinde "bu bulgu" öznesi bir önceki cümledeki sezgi–geçersiz kılma bulgusunu işaret ediyor gibi okunur. Oysa özellik tabanlı açıklamalarla sınırlı olan, aşırı güvenmenin artmasıdır. Sezgi türleri ve geçersiz kılma yolları iki açıklama türü için de raporlanmıştır. Özne düzeltilmeli. Temkinli dil ("artırmış görünmektedir") rolle uyumlu.
- **25:** A38 PDF sırası 1 (= Article 188 içi sayfa 1): "they accept an AI's suggestion even when that suggestion is wrong".
- **27:** A01 PDF sırası 1 (= basılı sayfa 1 / 28): "theory-oriented narrative review synthesizes 29 core studies"; beş koşul; "Interventions that reduce overreliance may also increase underreliance".
- **28:** A38, A01, A309 ve A241 yalnız "Kavramsal bağlam" bölümünde ve YBS çıkarımındaki açıkça "bulgu dayanağı değildir" diye işaretlenmiş uyarıda kullanılmış. 13 özet kaynağın hiçbirinden özet dışı yöntem, örneklem ya da sayfa ayrıntısı türetilmemiş. Örneklem belirtilmeyen yerler "belirtilmemiş" olarak gösterilmiş.
- **29:** Aktarım, iş zekâsı ve YBS bağlamında sınanmamış olarak açıkça etiketlenmiş. Kaynak kapsamını aşan genelleme saptanmadı.
- **30:** Süreç eki S1 ile uyumlu. Süreç eki sentezleyici tarafından hazırlanmıştır; bağımsız doğrulama değildir.
- **31:** Kaynak listesi ve kanıt türleri süreç eki S2 tablosuyla birebir uyumlu (DOAJ 4, yayıncı beyanı 2, editoryal tarih ve dizin 1, yalnız editoryal 1, yalnız dizin 5; toplam 13 belirsiz). Kaynak tablosunda `belirsiz` kaynaklar ayrı listede.
- **32:** "Kanıt sınırları — Eksik künye alanı" maddesi "…belirtilmemiştir; kaynakçaya eklenmemiştir" der. Kaynakçada ise Neumann vd. (2026) girişi vardır (makale numarası olmadan). Muhtemelen kastedilen, makale numarasının eklenmediğidir. İfade, kaynağın kaynakçada olmadığı biçiminde okunabiliyor.

Ek gözlem (tabloya alınmadı): "Kanıt sınırları — Süreç bilgilerinin dayanağı" maddesi `surec_eki_v3.md` dosyasını gösteriyor. Bu pakette denetlenen süreç eki `surec_eki_v4.md`. v4'e göre S1–S3 içeriği v3 ile aynı olduğundan dayanak geçerli, ancak gönderme güncel değil.

Atıf–kaynakça eşleşmesi: Metinde atıflanan 15 kaynağın tamamı kaynakçada, kaynakçadaki 15 girişin tamamı metinde var. Künyeler paketteki künye satırlarıyla uyumlu.

## Şüpheli içerik

Paketin kaynak metinlerinde, sentezde ve süreç ekinde talimat benzeri içerik saptanmadı. Özet kaynakların tamamı okundu.
A38 ve A01 tam metinlerinde sentezde kullanılan PDF sırası 1–2 okundu. Geri kalan sayfalar talimat kalıplarına yönelik
anahtar sözcük taramasıyla kontrol edildi ve uygun düşen yoktu. Bu tarama satır satır okuma değildir.

## Düzeltme listesi

1. (Satır 22) Chen vd. (2023) paragrafında "Bu bulgu yalnız … sınırlıdır" cümlesinin öznesini düzelt. Aşırı güvenme artışının özellik tabanlı açıklamalarla sınırlı olduğunu yaz; sezgi–geçersiz kılma bulgusu bu sınırlamaya bağlanmasın.
2. (Satır 4) A28 tıbbi deneyim dolaylı etkisi için "etki çok küçüktür" ve "küçük bir dolaylı etki" ifadelerini, ölçeğin özette belirtilmediğini söyleyen nötr bir ifadeyle değiştir (Bulgular, Ayrışan bulgular, Kaynak tablosu).
3. (Satır 11) "Doğru/hatalı ayrımı" maddesinde A15 için, özetin örneklem düzeyinde aşırı güvenme gözlenmediğini de bildirdiğini ekle.
4. (Satır 17) "Bildirilen güven ile davranış arasındaki ayrışma" paragrafına A92'deki olumlu algı ile iskonto davranışı arasındaki farkı, güven ölçümü olmadığı kaydıyla, bir cümleyle ekle.
5. (Satır 32) "Eksik künye alanı" maddesini "makale numarası kaynakçadaki girişe eklenmemiştir" biçiminde netleştir.
6. (Ek gözlem) Süreç eki göndermesini `surec_eki_v4.md` olarak güncelle ya da v3'ün neden yeterli olduğunu belirt.

Bu düzeltmelerin hiçbiri önemli bir iddianın kaynak desteğini değiştirmez; hepsi küçük ciddiyettedir.

Denetlenen paket: c2b1a160d9abb613a1e1cf97986fa00056c99626099ea4fe7e35fb98eb06bb08

Karar: gecti
