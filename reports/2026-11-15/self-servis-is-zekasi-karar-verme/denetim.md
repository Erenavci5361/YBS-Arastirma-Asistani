# Denetim raporu — SSBI Koşu #1, revize sentez (sentez_v2.md)

Denetçi: Claude Code (Opus 5.5), yeni oturum; sentez sohbeti ve önceki denetim gerekçeleri kullanılmadı.
Dayanak: paketteki `sistem.md` talimatları, `kullanici.md` içindeki KAYNAK ve SENTEZ blokları ve
manifestte hash ile bağlanmış kaynak metinleri (`metin/*.txt`). A24 sürüm üstverisi için hash'i doğrulanmış
`kaynaklar.json` da okundu (bu alan KAYNAK bloğunda yoktur).

## Bütünlük kontrolü

- Paket kimliği `package_id()` ile yeniden hesaplandı: manifestteki ve görevdeki kimlikle aynı.
- `verify_inputs(manifest.json)` farksız döndü: `kaynaklar.json`, beş metin (A24, A63, A25, A14, A18) ve sentez
  SHA-256 değerleri manifestle eşleşiyor.
- Manifestteki `sentez_dosyasi` = `work/paketler/2026-11-27_kosu1_onay-v2_sentez-istem/sentez_v2.md`;
  SHA-256 `2ebd9bc4…0b98` dosyayla eşleşiyor. `sistem.md` ve `kullanici.md` hash'leri de eşleşiyor.
- Konum yorumu: Aşağıdaki tüm "s. N" kontrolleri PDF sırası N olarak yapılmıştır (sentez de bu yorumu
  açıkça beyan eder). Basılı sayfa numarası olarak sunulmamıştır. A24'te basılı sayfa = PDF sırası + 157
  (PDF 3 = basılı 160) ilişkisi metinde doğrulandı.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | Geleneksel BI'da BT'ye artan talepler bekleme süresini uzatır ve zaman açısından kritik kararları geciktiren darboğaz oluşturur; aktarım niteliğindedir | A63 | PDF s. 1 (basılı 4323): Lennerstrand Holt vd. 2018'e atıfla aktarılmış; sentez bunu aktarım olarak belirtiyor | desteklendi | onemli |
| 2 | Geleneksel BI katı ve yavaştır; rapor değişiklikleri büyük ölçüde BT sorumluluğundadır; iş birimlerinin kendi raporu olası çözümdür | A24 | PDF s. 3 (basılı 160) | desteklendi | onemli |
| 3 | A24 yöntemi: literatür taraması, 47 araç analizi, tek vaka çalışması | A24 | PDF s. 8, 10, 11 | desteklendi | kucuk |
| 4 | Kullanıcı becerisi, BI analitik etkinlikleri ve veri yönetimi gereksinimleri kendi kendine yeterliliğin ayrıntılandırmasıdır; roller ve beceri türleri | A24 | PDF s. 18 ve s. 14 | desteklendi | onemli |
| 5 | SSBIA değerinin uygulama senaryosuna bağlı olduğu; buradan özerkliğe etkinin tek yönde genellenemeyeceğinin gösterildiği | A24 | PDF s. 4 değer-senaryo ilişkisini içeriyor; özerkliğe etki üzerine sonuç sentezleyicinin çıkarımı | kismen | kucuk |
| 6 | Araçların %53'ü ad hoc; yazarlar satıcı odağı olarak yorumlar; esneklik ve zaman tasarrufu önceki çalışmaya dayanır; gözlenmiş karar hızı değildir | A24 | PDF s. 16, s. 20, s. 22 | desteklendi | onemli |
| 7 | ERP'ye karşı rapor günler sürer, uygun modelle bir dakikada yapılabilir: tek görüşmeci ifadesi, ölçüm değil | A63 | PDF s. 9 (basılı 4331) | desteklendi | onemli |
| 8 | A18: kesitsel anket, PLS-SEM, BI ile karar hızı arasında olumlu anlamlı yol katsayısı | A18 | PDF s. 1 katsayıyı (0,390) ve PLS-SEM'i içerir; kesitsel tasarım PDF s. 6 ve s. 16'da, anlamlılık PDF s. 14'te; s. 1 bu iki ayrıntıyı içermez | kismen | kucuk |
| 9 | A18: BI'dan hız üzerinden kaliteye dolaylı yol anlamlı değil (0,089; p = 0,055); kalite içerikle ilişkili; kesitsel tasarım nedensel çıkarımı sınırlar; dil ilişkisel | A18 | PDF s. 15 ve s. 16 | desteklendi | onemli |
| 10 | A14 özeti ölçülen sonucu karar verme performansı olarak adlandırır; "karar kalitesi" yalnız başlıkta; araç kullanımında fark yok, karar performansında anlamlı fark var | A14 | Özet: "data-driven decision making performance" ve "handling of the cloud-based SSBI tool"; özet düzeyinde kalınmış, örneklem ve yön türetilmemiş | desteklendi | onemli |
| 11 | BT verisi kapsamlı test edilir; Power BI'da modelleme iş biriminde ise veri kalitesi garanti edilemez; kalite karmaşıklık, dönüşüm ve eksiksizliğe bağlı | A24 | PDF s. 12 (basılı 169) | desteklendi | onemli |
| 12 | Kullanıcılar kaynak sistemlere doğrudan bağlanmamalı, veri ambarında hazırlanmalı; ne kadar kendi kendine yeterli olursa olsun kontrol gerekir | A63 | PDF s. 6 ve s. 14 | desteklendi | onemli |
| 13 | A25: 178 STK, veri kalitesi, karar kalitesi ve örgütsel sonuçlar arasında anlamlı olumlu ilişkiler; araçlar ve kolayda örnekleme; yalnız genel BI bağlamı | A25 | PDF s. 1, s. 7, s. 13 | desteklendi | onemli |
| 14 | Araçların yalnız %13'ü temel beceriye hitap etmez; arketipler %49 ve %13 ve beceri hedefleri; BI deneyimi önerisi sınanmamış öngörüdür | A24 | PDF s. 16, s. 20 (Tablo 4), s. 18 | desteklendi | onemli |
| 15 | Eğitim rapor hazırlama ve yorumlamaya odaklanmalı; BT yetkinliği artmalı ya da araç karmaşıklığı azalmalı; erken ve yinelemeli eğitim, forumlar, süper kullanıcı | A63 | PDF s. 15, s. 13, s. 14 | desteklendi | onemli |
| 16 | Power BI bulutta teknik kullanıcı ile rol ve yetki yönetimi atlanır; hassas verinin Excel'e indirilmesi yasak; senaryolar hassasiyete göre ayrışır; araç kullanılamayabilir | A24 | PDF s. 12 | desteklendi | onemli |
| 17 | Yönetişim araç analiziyle ayırt edilemediği için vaka çalışması yapıldı; nihai taksonomide ayrı boyut değil | A24 | PDF s. 11 ve s. 15 (Tablo 2'de yedi boyut, yönetişim yok) | desteklendi | onemli |
| 18 | Yetkilendirme modelleri ve rol düzeyinde güvenlik; tek görüşmeci veri yönetimi stratejisi eksikliğini söyler; bazıları politikayı işletme sorunu görür; standartlaştırma veri kalitesini korur | A63 | PDF s. 9, s. 10, s. 15 | desteklendi | onemli |
| 19 | Bölüm 6: en kötü durumda BT destek görevleri kullanıcıya aktarılır (yazar yorumu); ilgili ve ilgisiz kullanıcı ayrımı tek danışmanın gözlemi; genel eşitsiz özerklik sonucu çıkarılamaz | A63 | PDF s. 15 ve s. 13 (Sam'in ifadesi); bölüm yalnız A63'e dayanıyor, düşük güvenli ve bağlama özgü dille sınırlı | desteklendi | onemli |
| 20 | A24 %17 bulgusu yalnız yorum ve puanlama işlevlerinin yaygınlığına ilişkin; özerklik için kullanılmadığı açıkça belirtilmiş; metnin başka yerinde %17'den özerklik çıkarımı yok | A24 | PDF s. 20 ("comments and ratings ... (17%)"); "birlikte yaklaşık" ifadesi PDF s. 16'da | desteklendi | onemli |
| 21 | Taksonomi bir yerde sekiz, bir yerde yedi boyuttan söz eder; Tablo 2 yedi boyut listeler | A24 | PDF s. 13, s. 18, s. 15 | desteklendi | kucuk |
| 22 | A24 sürüm açıklaması: paket üstverisi submittedVersion; PDF kapağı Published Version; PDF s. 2 yayıncı dizgisi ve künye 2023, 21:159–191; künye etkilenmez; hakem durumu dolaylı | A24 | PDF s. 1 ve s. 2; üstveri `kaynaklar.json` alanı `surum` ve `hakem` ile eşleşiyor | desteklendi | kucuk |
| 23 | A63 iç tutarsızlıkları: altı ve yedi görüşme, BT ve veri analistleri, sekiz takma ad, Tablo 1, SSBI ve SSBA karışık | A63 | PDF s. 1, s. 2, s. 4, s. 5, s. 6, s. 8 ve s. 14; "Gamma" bir kez geçiyor | desteklendi | kucuk |
| 24 | A25 künye ve PDF yazar adları uyuşmaz; Tablo 4 ve 5 açıklamaları karışmış; yazar katkısı baş harfleri uyuşmaz | A25 | PDF s. 1, s. 10–11 (Tablo 4 ve 5 açıklamaları), yazar katkıları bölümü | desteklendi | kucuk |
| 25 | A18 sınırlılıkları: kesitsel tasarım, ortak yöntem yanlılığı, HTMT eşik aşımı, tek bölge | A18 | PDF s. 16 | desteklendi | kucuk |
| 26 | Kaynakça ve metin içi atıf eşleşmesi; dışlanan A81, A21, A34 atıflanmamış | Tümü | Beş kaynakça girişi metinde atıflı ve tersi; künye bilgileri PDF ve üstveriyle tutarlı | desteklendi | kucuk |

## Şüpheli içerik

Kaynak metinlerinde ve sentezde talimat benzeri içerik görülmedi. Sentezde veri sınırı etiketi ya da önceki
bir karar satırı yok.

## Düzeltme listesi

Engelleyici düzeltme yok. İsteğe bağlı küçük iyileştirmeler:

1. Bölüm 2, A18 cümlesi (satır 8): "kesitsel" ve "anlamlı" ayrıntıları PDF s. 1'de değil; atfa [A18, s. 6]
   (tasarım) ve [A18, s. 14] (anlamlılık) eklenebilir veya [A18, s. 1] yalnız katsayı ve yöntem için bırakılabilir.
2. Bölüm 1 son paragrafı (satır 5): "tek bir yönde genellenemeyeceğini gösterir" ifadesi A24'ün söylediğinin
   ötesinde bir sentez çıkarımıdır; "düşündürür" gibi daha temkinli bir fiil önerilir.
3. Bölüm 6 (satır 20): "%17" PDF s. 20'de, "birlikte yaklaşık" niteleyicisi PDF s. 16'dadır; atfa [A24, s. 16]
   eklenebilir.
4. Bölüm 4 başlığındaki "özerkliğin ön koşulu" ifadesi gövdeden güçlüdür; gövde temkinli olduğundan ciddi
   değildir, başlık "özerklikle ilişkili" biçiminde yumuşatılabilir.

Denetlenen paket: 9112e7cb293d76abdf4e058f3274fc195ee746428a2a12578c3391d30dfb57cd

Karar: gecti
