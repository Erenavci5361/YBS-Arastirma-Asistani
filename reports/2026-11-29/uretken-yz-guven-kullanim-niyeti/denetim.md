# Denetim raporu — Koşu #2, onay-v1, sentez v3

Denetçi: Claude Code (Opus 5.5), sentez sohbetinden ayrı, yeni bağlam. Ücretli çağrı yapılmadı; ağ kullanılmadı.
Dayanak: paketteki `sistem.md` istemi, manifestte adı geçen `kaynaklar.json`, 15 metin dosyası
(`work/paketler/2026-11-30_kosu2_onay-v1_fetch-extract/metin/`) ve
`work/paketler/2026-11-30_kosu2_onay-v1_sentez-v3/sentez.md`. Karşılaştırma için önceki denetim raporu
`work/paketler/2026-11-30_kosu2_onay-v1_sentez-v2_denetim/denetim.md` okundu. Paket dışı bilgi eklenmedi.

## Durum ve paket bütünlüğü

- `python -m ybs_asistan status`: Koşu #2 `running`, son aşama `extracted`, sıradaki `synthesized`.
  Sentez DB'ye kaydedilmemiş; `work/2026-11-29_uretken-yz-guven-kullanim-niyeti/` altında `sentez.md` ve
  `denetim_manifest.json` yok. Bu rapor bu nedenle paket klasörüne yazıldı; DB aşaması değiştirilmedi.
- `verify_inputs(manifest.json)` boş liste döndürdü: kaynaklar.json, 15 metin ve v3 `sentez.md`
  manifestteki SHA-256 değerleriyle bayt düzeyinde aynı.
- Paket kimliği projenin `package_id` fonksiyonuyla iki yoldan yeniden hesaplandı (manifestteki hash'lerden ve
  diskteki dosyalardan): ikisi de manifestteki kimlikle aynı.
- Süreç eki: manifestte `surec_eki_sha256` alanı yok, `kullanici.md` içinde `<SUREC_EKI>` bloğu yok; süreç eki
  bu pakette bulunmuyor, kimlik hesabına girmedi.
- `sistem.md` SHA-256'sı manifestle ve koddaki `SYSTEM` metniyle aynı; `kullanici.md` SHA-256'sı manifestle aynı.
- Koşu klasöründeki `kaynaklar.json` ve 15 metin dosyası paket kopyalarıyla aynı hash'e sahip.
- Konum yorumu: Aşağıdaki tüm "s. N" kontrolleri PDF sayfa SIRASI yorumuyla yapıldı (metindeki
  `=== [PDF sayfa N] ===` etiketi). Sentez bu yorumu açıkça beyan ediyor; basılı sayfa numarası gibi sunmuyor.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | Güven→niyet yolu 0.693, t = 11.113, tabloda p = 0; 203 lojistik çalışanı; Umman, S. Arabistan, Irak; kesitsel PLS-SEM | A395 | PDF s. 10 (Tablo 6); örneklem PDF s. 1 | desteklendi | onemli |
| 2 | Güven niyetin en güçlü doğrudan yordayıcısı; hazırlık boyutlarının niyete doğrudan yolları anlamsız, ilişkileri güven üzerinden | A395 | PDF s. 11 (anlatı); s. 10 (Tablo 6: dört doğrudan yol p = 0.458, 0.477, 0.601, 0.701) | desteklendi | onemli |
| 3 | Güvensizlik→güven 0.208 (p = 0.004), güvensizlik→niyet −0.04 (p = 0.477); risk algısıyla birleştirilmiyor | A395 | PDF s. 10 (Tablo 6) | desteklendi | kucuk |
| 4 | Görev-teknoloji uyumu güven ve memnuniyetle, bunlar ChatGPT benimseme niyetiyle olumlu ilişkili; teknoloji kaygısı ilişkileri zayıflatıyor | A417 | özet | desteklendi | onemli |
| 5 | Tasarımcılarda güven Birleşik Krallıkta önemli, Çinde değil; özet etki büyüklüğü vermiyor | A243 | özet | desteklendi | onemli |
| 6 | 209 kişi, ağırlıkla İK; güven-niyet r = .667; birlikte modelde güven B = 0.084, p = .140; üç dolaylı etkinin güven aralığı sıfırı kapsıyor | A207 | PDF s. 3 (Tablo: İK %76.1); PDF s. 4 (korelasyon, Tablo 5, Tablo 6) | desteklendi | onemli |
| 7 | Güven→niyet β = 0.033, p = 0.624; güven→performans beklentisi β = 0.151, p = 0.039; 302 yerel yönetim çalışanı, Vietnam | A483 | PDF s. 19 anlatı (değerler PDF s. 18 tablosunda da var); örneklem PDF s. 1 | desteklendi | onemli |
| 8 | Güven fiilî kullanımla anlamlı ilişkisiz; risk kullanım ve güvenle olumsuz; alışkanlık olumlu; 214 kişi, PLS | A19 | özet | desteklendi | onemli |
| 9 | Üst yönetim desteği gerçek kullanımla doğrudan ilişkisiz, güvenle güçlü ilişkili; güven aracı olarak sunuluyor; 128 kişi | A216 | özet | desteklendi | onemli |
| 10 | 470 BT çalışanı; niyet varyansının %12si, gerçek kullanım varyansının %5i açıklanıyor | A378 | PDF s. 1 | desteklendi | kucuk |
| 11 | Prasad Tablo 5: H6 attitude/intention → generative AI adoption β = 0.244, t = 4.041, p < 0.001, Supported; anlatı aynı değeri H6 için veriyor | A378 | PDF s. 8 (Tablo 5 ve anlatı) | desteklendi | onemli |
| 12 | Prasad Tablo 6 satırları aynen: niyet→güven 0.058 (p > 0.5, Not supported); niyet→gerçek kullanım 0.266 (Supported); Generative AI→trust→actual use 0.236 (Supported); dolaylı etki 0.047 [0.024, 0.142] Full mediation | A378 | PDF s. 9 (Tablo 6) | desteklendi | onemli |
| 13 | Prasad aracılık anlatısı 0.058i niyet-kullanım doğrudan etkisi sayıyor, dolaylı etki 0.047 (t = 3.124) ile tam aracılık diyor; dört çelişki noktası; tam aracılık kesin bulgu sayılmıyor | A378 | PDF s. 9 (anlatı ve Tablo 6); s. 8 (Tablo 5) | desteklendi | onemli |
| 14 | Prasad tartışması güveni niyetle anlamlı ilişkili sayıyor; Tablo 5te güven→niyet yolu yok; ayrım geçerliliği matrisinde güven-niyet −0.081, işaretsiz | A378 | PDF s. 9; s. 8; s. 7 (Fornell-Larcker matrisi, Intentions satırı, Trust sütunu) | desteklendi | onemli |
| 15 | Kullanım sıklığını hiçbir yapı yordamadı; bulgular beyan edilen niyetle sınırlı | A64 | PDF s. 15 | desteklendi | onemli |
| 16 | Doğruluk kontrolcüleri (47) araçları ikincil işlerde kullanıyor, çıktılara güven sınırlı; temkinli dil ve düşük güven etiketi korunuyor | A290 | özet | desteklendi | kucuk |
| 17 | Irwin ve Hwang: 97 kişi, ağırlıkla LinkedIn, kolayda örneklem, tek maddeli ölçümler, keşifsel | A64 | PDF s. 15 (ayrıca PDF s. 1) | desteklendi | onemli |
| 18 | Algılanan yetenek niyeti güvenilir biçimde yordayan tek inanç; betimleyici normlar yordadı ama etkileşim yok; belirsizlikten kaçınma yordamadı; güvenilirlik katsayısı destek sayılmadı; "bu örneklem ve bu ölçümlerle" sınırlaması | A64 | PDF s. 13; s. 1; s. 14; s. 14 | desteklendi | onemli |
| 19 | Yetenek-niyet bulgusu tek keşifsel çalışmaya dayanıyor; paketteki diğer çalışmalar yetenek boyutunu niyetle ayrıca sınamıyor | A64 (paket düzeyi gözlem) | PDF s. 15; A451 özetinde yol sonuçları yok | desteklendi | kucuk |
| 20 | Yetenek işlevsel ve duygusal, dürüstlük yalnız işlevsel, iyi niyet ağırlıkla duygusal algılarla ilişkili; kullanma isteği ve yoğunluk yolları özette raporlanmıyor; 1.503 kişi | A451 | özet | desteklendi | onemli |
| 21 | Dönüşümcü liderlikte basit eğim b = 0.215 ve b = 0.704; Johnson-Neyman: en alt yaklaşık %11-13te ilişki sıfırdan ayırt edilemez | A64 | PDF s. 13 (eğimler); PDF s. 11 (13. ve 11. yüzdelik) | desteklendi | onemli |
| 22 | Yetenekten kuşku duyan yaklaşık dörtte birlik grupta daha olumlu liderlik algısı daha düşük niyetle ilişkili; yazarlar nedensel iddiada bulunmuyor | A64 | PDF s. 13 | desteklendi | onemli |
| 23 | Programcılar üretken YZ tavsiyesine insan uzmandan çok değer veriyor; alımlama türüne göre farklılaşma; sonuç değişkeni tavsiye alma | A17 | özet | desteklendi | kucuk |
| 24 | 1.220 K-12 öğretmeni; sürdürme niyeti; güven sürdürme niyetini ve memnuniyeti yordadı; tüm hipotezler destekli | A115 | PDF s. 1; PDF s. 9 (H1-H17 desteklendi, TR → CI ve US) | desteklendi | onemli |
| 25 | Sürdürme niyeti üzerindeki toplam etkiler: PU 0.372, US 0.240, TPACK 0.173, TR 0.157, SQ 0.153, EC 0.144, CQ 0.123 | A115 | PDF s. 11 (Tablo 7, CI sütunu, Overall effect) | desteklendi | onemli |
| 26 | TPACK "en büyük toplam etki" (özet) ve "en güçlü genel etki" (sonuç) ifadelerinin Tablo 7 ile çeliştiği açıkça yazılıyor; grup içi okuma sentezleyici yorumu olarak işaretli | A115 | PDF s. 1; s. 14; s. 11 | desteklendi | kucuk |
| 27 | YSA analizinde güvenin en güçlü yordayıcısı algılanan fayda | A115 | PDF s. 10 | desteklendi | kucuk |
| 28 | Risk yönü tutarsız: A19da olumsuz; A207de güven ve niyetle olumlu, yazarlar nedensel okumaya karşı uyarıyor; A483te niyetle olumlu (hipotezin tersi), örgütsel destek × risk etkileşimi β = −0.082, p = 0.025, eğim yüksek destekte zayıflıyor | A19, A207, A483 | özet; PDF s. 4 ve s. 5; PDF s. 19 ve s. 20 | desteklendi | onemli |
| 29 | Duy: özet ve ana etkiler anlatısı dolaylı ilişki diyor; Tablo 7de TR → PE → INT β = 0.041, t = 1.817, p = 0.069, Not mediated | A483 | PDF s. 1; s. 19; s. 20 | desteklendi | onemli |
| 30 | Bölüm başlığı: "Diğer algılar birlikte modellendiğinde güvenin niyetle özgün ilişkisi anlamsızlaşıyor" genel ifade; altındaki iki çalışmayla (A207, A483) sınırlı, oysa A395te güven başka yordayıcılarla birlikte modellendiğinde de en güçlü doğrudan yordayıcı | A207, A483, A395 | sentez "Bulgular" alt başlığı; A395 PDF s. 10-11 | asiri_genelleme | kucuk |
| 31 | Lee ve See: güven, karmaşık ve öngörülemeyen durumlarda otomasyona dayanmayı yönlendirir (yalnız bağlam) | A07 | özet | desteklendi | kucuk |
| 32 | Achuthan vd.: BDM benimseme derlemesi ve meta-analiz; eğitim, ticaret, bankacılık, sağlık, hizmet (yalnız bağlam) | A399 | PDF s. 1 | desteklendi | kucuk |
| 33 | Kesitsel tasarım ve öz-bildirim; A207 örneklemin %66sı sağlık ve temsilî değil; A483 iç içe veriyi bağımsızlık varsayımıyla analiz ediyor | A64, A395, A483, A207 | PDF s. 15; s. 14; s. 17; A207 s. 3; A483 s. 15 | desteklendi | kucuk |
| 34 | Prasad yılı 2026 (kaynakça ve metin içi); PDF cilt künyesi "2026, Vol. 5(3) 576–588", çevrim içi yayın 16 Ekim 2025, önerilen atıf 2026; metadata 2025 farkı Kanıt sınırlarında açıklanıyor | A378 | PDF s. 1; PDF s. 13 (How to Cite) | desteklendi | onemli |
| 35 | Hamid vd. üçüncü ve dördüncü yazar adları künye ile PDF arasında farklı; künye korunmuş, uyuşmazlık bildirilmiş | A395 | PDF s. 1 | desteklendi | kucuk |
| 36 | Issac ve Louis sayfa aralığı d525–d531 PDF başlıklarından alınmış ve bu Kanıt sınırlarında belirtilmiş | A207 | PDF s. 1 (d525); s. 7 (d531) | desteklendi | kucuk |
| 37 | Hakem durumu: hiçbir kaynak için makaleye özgü hakem raporu yok; Ma ve Zhang PDF s. 1de editör ve hakem adları | kaynaklar.json, A115 | kaynaklar.json hakem alanları; A115 PDF s. 1 | desteklendi | kucuk |
| 38 | Atıf-kaynakça eşleşmesi ve künye tutarlılığı: 15 kaynağın hepsi metinde atıflı ve kaynakçada; DOI, dergi, cilt, sayı ve sayfalar kaynaklar.json ile tutarlı (Prasad yılı hariç, gerekçeli); dışlanan A234 atıflanmamış; 7 tam metin ve 8 özet sayımı doğru | tümü | kaynakça; kaynaklar.json | desteklendi | kucuk |

Notlar (karar dışı gözlemler):

- Satır 30: Sentezin "Ayrışan bulgular" bölümü ayrışmayı doğru biçimde ve A395'i de anarak veriyor; sorun yalnız
  alt başlığın kapsamının iki çalışmayla sınırlandırılmamış olması. Karara etkisi yok.
- Satır 1 ve 7: Örneklem bilgileri (203 kişi; 302 kişi) atıflanan PDF s. 10 ve s. 19'da değil, PDF s. 1'de (ve
  yöntem bölümünde) geçiyor; aynı cümlede atıf yalnız yol katsayısının sayfasını veriyor. Bilgi doğru, konum
  eksik ama yanlış değil.
- Satır 12-13: Kaynakta Tablo 6'nın PDF metnindeki başlığı Tablo 5'inkiyle aynıdır ("Results of the direct effect
  of the hypotheses"); sentezin "Tablo 6 (aracılık)" nitelemesi kaynağın aracılık anlatısındaki "(Table 6)"
  göndermesine dayanıyor ve içerikle uyumlu.
- Satır 14: Prasad'ın özeti de güveni, hedonik motivasyon dışındaki "tüm yapıların" niyeti anlamlı etkilediği
  ifadesine dahil ediyor (PDF s. 1); sentezin tutarsızlık değerlendirmesi bu ekle güçlenir, değişmez.
- Satır 37: kaynaklar.json'da A243 için makaleye özgü editoryal tarih izi (received/accepted) de var; kayıt bunun
  "hakem raporunun kendisi değildir" olduğunu belirtiyor. Sentezin "hakem raporu görülmedi" ifadesi doğru;
  "dergi politikası ya da dizin beyanı düzeyindedir" ifadesi bu izi anmıyor.
- "Tasarım ve ölçüm sınırlılıkları" maddesindeki "İncelenen tam metin çalışmalar kesitsel tasarım ve öz-bildirim
  kullanmıştır" ifadesi ampirik çalışmalar için doğru; A399 bir derleme/meta-analizdir ve yalnız bağlam rolündedir.
- Nedensellik dili: "yol", "yordama", "toplam etki" terimleri girişte ilişkisel olarak tanımlanmış; A216 özetindeki
  "profoundly impacts" ifadesi sentezde "güçlü biçimde ilişkili" olarak yumuşatılmış; A207 ve A64'teki yazar
  uyarıları aktarılmış. Statik ilişki bulgusunun nedensellik olarak aktarıldığı bir yer saptanmadı.
- Kullanım niyeti ile fiilî kullanım ayrımı korunmuş: A19, A216 ve A378'in kullanım sonuçları niyet bulgularıyla
  birleştirilmemiş; A64'ün kullanım sıklığı sonucu ayrı; A17 tavsiye alma; A115 sürdürme niyeti olarak etiketli.
- Rol kuralları: Yalnız özet kaynaklardan (A19, A216, A243, A417, A451, A17, A290, A07) özet dışı yöntem, sayfa
  ya da ayrıntı türetilmemiş; A290 temkinli dille; A07 ve A399 yalnız bağlam olarak kullanılmış.

### v2 denetimindeki dört bulgunun v3'teki durumu

| v2 madde | v2 sorunu | v3 durumu | Kanıt |
|---|---|---|---|
| Düzeltme 1 (v2 satır 31, onemli) | Prasad yılı 2025 korunmuş; PDF 2026 gösteriyor | Giderildi | Kaynakça ve metin içi atıflar 2026; Kanıt sınırları PDF s. 1 cilt künyesini, PDF s. 13 önerilen atıfı ve çevrim içi tarihi (16 Ekim 2025) anıyor. PDF s. 1: "Journal of Computational and Cognitive Engineering 2026, Vol. 5(3) 576–588", "Published online: 16 October 2025"; PDF s. 13: "Shrimali, D. (2026)" ve "5(3), 576–588". Metadata yılı 2025. |
| Düzeltme 2 (v2 satır 12, kucuk) | Tablo 6'daki 0.236 satırı eksik | Giderildi | Sentez Tablo 6'yı satır satır, 0.236 satırıyla ve etiket belirsizliği notuyla veriyor; "üç farklı değer" ifadesi kaldırılmış (PDF s. 9). |
| Düzeltme 3 (v2 satır 24, kucuk) | TPACK ifadesinin Tablo 7 ile çelişkisi adlandırılmamış | Giderildi | Sentez özet (PDF s. 1) ve sonuç (PDF s. 14) ifadelerinin Tablo 7 (PDF s. 11) ile çeliştiğini açıkça yazıyor; uzlaştırıcı okuma "Yorum (sentezleyicinin okuması)" olarak işaretli. |
| Düzeltme 4 (v2 satır 33, kucuk) | d525–d531'in kaynağı belirtilmemiş | Giderildi | Kanıt sınırlarında aralığın PDF başlıklarından alındığı yazıyor (PDF s. 1 "d525", s. 7 "d531"). |

### A378 yılı: künye ile PDF karşılaştırması

- `kaynaklar.json` (metadata): yıl 2025, cilt 5, sayı 3, sayfa 576-588, DOI 10.47852/bonviewjcce52026127.
- PDF s. 1: "Published online: 16 October 2025" ve "Journal of Computational and Cognitive Engineering 2026,
  Vol. 5(3) 576–588"; PDF s. 9 sayfa başlığı "Vol. 5 Iss. 3 2026".
- PDF s. 13 önerilen atıf: yıl 2026, 5(3), 576–588.
- Sonuç: Cilt-sayıya atanmış makale için cilt yılı 2026'dır; v3'ün 2026 kullanımı PDF künyesiyle tutarlı. Metadata'daki
  2025 çevrim içi yayın yılıyla örtüşüyor ve sentez bu farkı açıkça bildiriyor.

### Paketle doğrulanamayan künye alanları

- Yalnız özetten okunan sekiz kaynağın künye alanları yalnız paketteki metadata'ya dayanıyor; kaynakça bu
  metadata ile tutarlı, ancak alanlar bağımsız olarak doğrulanamaz.
- Kim ve Kim (2026): makale numarası ya da sayfa aralığı metadata'da yok (sentez bunu bildiriyor).
- Korzyński vd. (2024): yıl 2024 ile cilt 66(5) bir arada; çevrim içi yıl ile cilt yılı ayrımı özetten belirlenemez
  (sentez bunu bildiriyor).
- Duy vd. (2026): PDF s. 1 yazar adını "Phu Nguyen Duy" olarak veriyor; soyadı sırası paketle doğrulanamaz
  (sentez bunu bildiriyor).
- Hamid vd. (2026): üçüncü ve dördüncü yazar adlarından hangisinin doğru olduğu paketle belirlenemez (sentez bunu
  bildiriyor).

## Şüpheli içerik

Kaynak metinlerinde ve sentezde talimat benzeri şüpheli içerik saptanmadı.

## Düzeltme listesi

Karar engelleyen düzeltme yok. İsteğe bağlı iyileştirmeler:

1. (Satır 30, kucuk) "Diğer algılar birlikte modellendiğinde güvenin niyetle özgün ilişkisi anlamsızlaşıyor" alt
   başlığı iki çalışmayla sınırlandırılmalı (örneğin "İki çalışmada ..."), çünkü A395'te güven başka yordayıcılarla
   birlikte modellendiğinde de en güçlü doğrudan yordayıcıdır.
2. (Not, kucuk) Hamid vd. ve Duy vd. örneklem bilgileri için PDF s. 1 konumu da eklenebilir.

Denetlenen paket: c026c92d95489b436bde713dbc03d257530b045e239c5bd72abbd7f3d2ccc6b6
Karar: gecti
