# Denetim raporu — 2026-12-19 koşu 12, denetim v3

Denetçi bağımsız ve temiz bağlamda çalıştı. Dayanak yalnız paketteki `denetim.istem.md` dosyasıdır: dört <KAYNAK> bloğu (A01, A11, A16, A21), <SUREC_EKI> bloğu (yalnız süreç üst verisi için) ve <SENTEZ> bloğu. Ağ erişimi kullanılmadı. Paket dışı dosya okunmadı.

## Bütünlük kontrolü

- `sistem.md` SHA-256 = 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724; manifest `sistem_sha256` ile eşleşiyor.
- `kullanici.md` SHA-256 = 46f7bd168bb59e4f2e88dd7f0a5b26dcd729af0da439ac334ee4cd878d0e9721; manifest `kullanici_sha256` ile eşleşiyor.
- `denetim.istem.md` manifestte ayrı bir özetle kayıtlı değil (SHA-256 = 98a88be61150d190833ce5ac9337aa1b06fde240dca3f94680fe2cbcd8a7d9df). İçindeki paket kimliği manifestteki `paket_kimligi` ile aynı.
- Kaynak metin dosyalarının (`metin/*.txt`) ve sentez dosyasının SHA-256 değerleri pakette dosya olarak bulunmadığı için doğrulanamadı. Denetim istemdeki gömülü metinler üzerinden yapıldı.

## Konum yorumu

Sentezdeki tüm "PDF s. N" / [KİMLİK, s. N] konumları **PDF sayfa sırası** (`=== [PDF sayfa N] ===`) olarak kontrol edildi. Basılı sayfa numarası olarak yorumlanmadı. A01'de PDF s. 1, basılı s. 834'tür. A11'de PDF s. 1, basılı "Page | 39"dur. A16'da PDF sırası ile derginin iç sayfa numarası (01–07) aynıdır. A21 bir ön baskıdır: PDF sırası, koşu başlığındaki sayfa numarasıyla (2–40) aynıdır ve dergi sayfalarıyla (716–740) eşleşmez. Sentez bu durumu açıkça belirtiyor.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | 324 MTurk katılımcısı vardı. Manipülasyonu yanlış hatırlayan 78 kişi (32 sonuç, 46 kaynak) çıkarıldı ve 246 kişi kaldı. Desen 3×2×3'tür. | A21 | PDF s. 2, 13–14, 15–16 | desteklendi | onemli |
| 2 | Katılımcılar kendi seçtikleri pozisyona başvurduklarını ve eşzamansız video mülakatı yaptıklarını hayal etti. Senaryo varsayımsaldır. | A21 | PDF s. 14–15 | desteklendi | onemli |
| 3 | Adalet dört maddelik ölçekle ölçüldü. Yaş, eğitim, cinsiyet ve gerçekçilik ortak değişkendi. | A21 | PDF s. 15–16 | desteklendi | onemli |
| 4 | Adalet en yüksek yönetici koşulundaydı ve algoritmadan anlamlı biçimde farklıydı (p<.001). Birleşik koşul yöneticiden farklı değildi (p=.384). | A21 | PDF s. 17–18 | desteklendi | onemli |
| 5 | Özgünlük algısı yönetici, birleşik koşul, algoritma sırasıyla azaldı. | A21 | PDF s. 18 | desteklendi | onemli |
| 6 | Nesnellik karar kaynağına göre farklılaşmadı (H1b desteklenmedi). | A21 | PDF s. 17–18 | desteklendi | onemli |
| 7 | Sonuç bölümünde birleşik koşul ile algoritma arasındaki adalet farkı ayrıca test edilmiş olarak raporlanmıyor. | A21 | PDF s. 17–18 | desteklendi | onemli |
| 8 | Yazarlar tartışmada iki yönetici koşulunun algoritmadan daha adil değerlendirildiğini söylüyor. | A21 | PDF s. 23 | desteklendi | onemli |
| 9 | Tablo 2 adalet ortalamaları: birleşik koşul 4,05, 4,29 ve 5,12; algoritma 4,38, 4,45 ve 3,75. | A21 | PDF s. 37 (Tablo 2) | desteklendi | onemli |
| 10 | Sonucun çok değişkenli etkisi kısmi η² = 0,26'ydı. İş teklifi alanlar kararı daha adil, daha nesnel ve özgünlüklerini daha çok dikkate alan bir karar olarak gördü. | A21 | PDF s. 18 | desteklendi | onemli |
| 11 | Sonuç ile kaynak (p=.093) ve sonuç ile açıklama (p=.384) arasında etkileşim yoktu. | A21 | PDF s. 19 | desteklendi | kucuk |
| 12 | Açıklamanın ana etkisi anlamlı değildi (p=.082) ve H3 desteklenmedi. | A21 | PDF s. 18–19 | desteklendi | onemli |
| 13 | Kaynak ile açıklama arasındaki etkileşim anlamlıydı (p=.023). | A21 | PDF s. 19 | desteklendi | onemli |
| 14 | Yönetici ve birleşik koşullarda adalet "yok, tanımsal, önyargı giderme" sırasıyla yükseldi. Algoritmada önyargı giderme açıklamasıyla adalet ve nesnellik anlamlı biçimde düştü. | A21 | PDF s. 19–21; Tablo 2 s. 37 | desteklendi | onemli |
| 15 | Yazarlar bunu bumerang etkisi olarak yorumluyor ve nedenleri hakkında yalnız tahmin yürütebiliyor. Öğrencilerle yapılan ön çalışmada bu etki görülmedi. | A21 | PDF s. 21–22 | desteklendi | kucuk |
| 16 | Hatalı hatırlayanlar dahil edildiğinde "ek" bir etkileşim çıkıyor (p=.01). Sentez bu ifadenin belirsiz olduğunu belirtiyor. | A21 | PDF s. 14 | desteklendi | kucuk |
| 17 | Uygulayıcılara öneri: süreç genel hatlarıyla açıklanmalı; algoritmalar için önyargı giderme iddiaları iyi karşılanmayabilir. | A21 | PDF s. 26 | desteklendi | onemli |
| 18 | Örneklem ABD'dendir: %61,4 erkek, %76,4 beyaz, %63 en az lisans mezunu. Gerçekçilik ortak değişken olarak modele alındı. | A21 | PDF s. 14, 16, 27 | desteklendi | kucuk |
| 19 | Not: Tablo 2'deki hücre n'lerinin toplamı 244'tür; metin 246 diyor. Bu fark kaynağın kendi iç tutarsızlığıdır. Sentez 246 değerini metinden doğru aktarıyor, ancak farkı kanıt sınırlarında belirtmiyor. | A21 | PDF s. 14, 37 | kismen | kucuk |
| 20 | Kesitsel ankette 350 kişi vardı ve amaçlı ve kartopu örnekleme kullanıldı. Hedef kitle son iki yılda algoritmik işe alım deneyimi olanlardır. Not: Hedef kitle tanımı "job seekers and individuals who had experienced..." biçiminde iki yönlü okunabiliyor ve deneyimin nasıl tarandığı raporlanmıyor. Sentezdeki "deneyim olduğunu bildiren 350 kişi" ifadesi biraz kesin kalıyor. | A01 | PDF s. 1, 4–5 | kismen | kucuk |
| 21 | R² = 0,386. Algılanan adalet en güçlü yordayıcıydı (β=0,412). Diğer β değerleri 0,285 ve 0,233'tür. | A01 | PDF s. 6 (Tablo 1, Tablo 3) | desteklendi | onemli |
| 22 | Not: Yazar kesitselliğin nedensel yorumu sınırladığını söylüyor. Öz bildirimi ise sosyal beğenirlik yanlılığıyla ilişkilendiriyor. Sentez ikisini birlikte "nedensel yorumu sınırlıyor" diye aktarıyor. | A01 | PDF s. 8 | kismen | kucuk |
| 23 | Ülke, ölçüm maddeleri ve güvenirlik raporlanmıyor. Planlanan etkileşim analizinin sonucu verilmiyor. | A01 | PDF s. 5–6 (tüm metin) | desteklendi | onemli |
| 24 | Şeffaflık önerisi bir bulgu değil, yazarın yorumudur. | A01 | PDF s. 7 | desteklendi | kucuk |
| 25 | Kaynak, Google Scholar ile seçilmiş yedi çalışmayı ve 1.300'den fazla katılımcıyı kapsayan bir mini derlemedir. Seçim özetlerdeki temalara göre yapıldı. | A16 | PDF s. 1–2 | desteklendi | onemli |
| 26 | Genel usul adaleti karışıktır veya araca göre değişir: Suen'de insan ile algoritma arasında fark yoktur; Köchling'de ileri aşamada algoritma daha az adil, erken aşamada eşit adil bulunmuştur. | A16 | PDF s. 1–3 | desteklendi | onemli |
| 27 | Not: A16 genel usul adaletini özet ve sonuçta "mixed" diye, s. 2'de ise "typically positive" diye niteliyor. Sentez iki ifadeyi farklı bölümlerde aktarıyor, ancak kaynağın bu iç gerilimini açıkça belirtmiyor. | A16 | PDF s. 1, 2, 5 | kismen | kucuk |
| 28 | Davranışsal kontrol ve sosyal bulunuşluk alt boyutlarında algılar çoğunlukla olumsuzdur: sonucu etkileme olanağı daha azdır, empati ve insani bağ kaybolur. | A16 | PDF s. 1, 3–5 | desteklendi | onemli |
| 29 | Açıklama algıları her zaman iyileştirmiyor ve mahremiyet kaygısıyla adalet algısını kötüleştirebiliyor. Bu bir aktarımdır, birincil bulgu değildir. | A16 | PDF s. 4 | desteklendi | kucuk |
| 30 | Not: Bu iddia "Ayrışan bulgular" bölümünde derlemedeki çalışmaların varsayımsal senaryo kullandığı bir olgu gibi yazılmış. Kaynakta bu yazarların genellemesidir ve Tablo 1'de çalışan ve profesyonel örneklemleri de bulunuyor. Giriş bölümündeki "yazarlar vurguluyor" atfı doğrudur. | A16 | PDF s. 2–4 | kismen | kucuk |
| 31 | Çıkar çatışması: yazarlardan ikisi Holistic AI'da ve HireVue'da çalışıyor. A16 sistematik değil, mini derlemedir. | A16 | PDF s. 1, 6 | desteklendi | kucuk |
| 32 | İK uygulayıcıları özgeçmişleri yapay zekâyla iş tanımına göre sıralatıyor ve eşleşme yüzdesi alıyor, ancak önemli kararları elle doğruluyor. Hem yapay zekânın hem de yöneticilerin önyargılı olabileceğini düşünüyorlar ve adalet sürekli insan denetimi gerektiriyor. | A11 | PDF s. 5 | desteklendi | onemli |
| 33 | A11'de yöntem bölümü yok. Görüşmeci sayısı, seçimi ve protokolü verilmiyor. Görüşme tarihleri (18 ve 20 Kasım 2025) yayın tarihinden (30.06.2025) sonra. A11 yalnız bağlam olarak kullanıldı. | A11 | PDF s. 1, 4–6 | desteklendi | onemli |
| 34 | Sayfa eşlemesi: A01'de PDF s. 1 basılı s. 834'e, A11'de PDF s. 1 basılı s. 39'a karşılık geliyor. | A01, A11 | PDF s. 1 | desteklendi | kucuk |
| 35 | Ayrışan bulgular bölümü deney ile derlemenin kısmen örtüştüğünü söylüyor. Yönetici algoritmadan daha adil bulundu; alt boyutlar olumsuzdu. | A21, A16 | A21 PDF s. 17–18; A16 PDF s. 2, 5 | desteklendi | onemli |
| 36 | YBS çıkarımı: birleşik koşul yöneticiden farklı değildir; "algoritmadan daha adil" ifadesi yalnız tartışmada geçiyor ve Tablo 2'deki çelişki açıkça belirtilmiş. Sentez nedensel abartı veya aşırı genelleme yapmıyor. | A21, A01 | A21 PDF s. 17–18, 23, 26, 37; A01 PDF s. 6 | desteklendi | onemli |
| 37 | Not: Sentez yöneticilerin değerlendirmesini ölçen nicel çalışma olmadığını söylüyor ve bu doğru. A21 örnekleminde %33,7 orta düzey yönetici ve %20,3 yönetici bulunuyor, ancak düzeye göre analiz yapılmamış. Bu nüans eklenebilir. | A21 | PDF s. 14 | desteklendi | kucuk |
| 38 | Yöntem sayıları: 4 sorgu, 5 tekrar, 33 tekil kayıt, 19 uygun kayıt, 3 dahil / 15 insana sor / 15 hariç, A11 kural dışı dahil edildi, operatör onayı alındı. Bunlar yalnız süreç eki ile karşılaştırıldı ve tutarlı bulundu. | SUREC_EKI | - | desteklendi | kucuk |
| 39 | Hakem durumu: A01, A11 ve A16 dogrulandi, A21 dolayli. Süreç ekiyle tutarlı. A16'nın ilk sayfasındaki "REVIEWED BY" kaydı hakem sürecini destekliyor. A01 ve A11 için kaynak metinde bağımsız kanıt yok. | SUREC_EKI, A16 | A16 PDF s. 1 | dogrulanamadi | kucuk |
| 40 | A21'in okunan metni ön baskı veya gönderilmiş sürümdür; kaynakçada dergi künyesi var ve bu açıkça belirtiliyor. PDF'te dergi başlığı yok, koşu başlığı ve yazar biyografisi var; bu durum ön baskı olduğuyla tutarlı. | A21, SUREC_EKI | PDF s. 1–2 | desteklendi | kucuk |
| 41 | Kaynakça ile metin içi atıflar birebir eşleşiyor (4/4). APA 7 künyeleri paketteki künyelerle tutarlı. | A01, A11, A16, A21 | Künye satırları | desteklendi | kucuk |

## Şüpheli içerik

Dört kaynak metninde, süreç ekinde ve sentezde yapay zekâya ya da denetçiye yönelik talimat benzeri metin bulunmadı. A11'in ilk sayfasındaki "For contribution to SLBMJ, email to editor@slbmj.com" satırı yayıncının standart metnidir ve talimat sayılmadı. A21'deki OSF bağlantısı kaynak verisidir. Bağlantı açılmadı.

## Düzeltme listesi

Önemli veya kritik düzeltme yok. Aşağıdaki küçük iyileştirmeler isteğe bağlıdır:

1. (No 19) Kanıt sınırlarına bir not eklenebilir: A21'de Tablo 2'deki hücre n'lerinin toplamı 244'tür, metin ise 246 diyor.
2. (No 20) A01 örneklemi için "algoritmik işe alım deneyimi olduğunu bildiren" ifadesi yumuşatılabilir, örneğin "deneyim yaşamış iş arayanlar hedeflendi; deneyimin nasıl tarandığı raporlanmıyor".
3. (No 22) A01 sınırlılığı ayrıştırılabilir: kesitsellik nedensel yorumu sınırlar; öz bildirim ise sosyal beğenirlik yanlılığı riski taşır.
4. (No 27) A16'nın genel usul adaletini hem "karışık" hem "tipik olarak olumlu" diye nitelediği tek cümleyle belirtilebilir.
5. (No 30) "Ayrışan bulgular ve boşluklar" bölümündeki "derlemenin incelediği çalışmalar da varsayımsal senaryolar kullanıyor" ifadesi yazarlara atfedilebilir, örneğin "derleme yazarlarına göre".
6. (No 37) İsteğe bağlı: A21 örnekleminin yaklaşık yarısının yönetici düzeyinde olduğu, ancak düzeye göre analiz yapılmadığı belirtilebilir.

Denetlenen paket: e9f528c6c0dcc329253ea0c2d1c5a3876fb6071948d1d196273c684fd54c29de

Karar: gecti
