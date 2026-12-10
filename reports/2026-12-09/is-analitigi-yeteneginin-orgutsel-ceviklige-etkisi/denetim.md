# Denetim raporu v3 — Koşu #5 (düzeltme turu 2/2 sonrası)

Denetlenen paket: c58269ee5a01934c231667654b9e64b96dd4d3c4171a88974eac01f644779fab

- Denetim tarihi: 2026-12-09
- Denetçi: bağımsız oturum (sentez sohbeti ve sentezleyici notları okunmadı)
- Girdi: `denetim.istem.md` (v3), `work/paketler/2026-12-09_kosu5_onay-v1_fetch-extract_v2/` (`kaynaklar.json`, `metin/`),
  koşu klasöründeki `sentez.md`, `kaynaklar.json`, `metin/`; v2 raporu yalnız düzeltme listesinin kontrolü için.
- Bütünlük: `sentez.md` SHA-256 `98c81831…f678b`, `surec_eki.md` `30da99e2…19ad2`, `kaynaklar.json` `b7509025…96565`
  ve dokuz metin dosyasının SHA-256 değerleri `manifest.json` ile birebir aynı. Koşu klasöründeki `metin/` dosyaları
  paket klasöründekilerle bayt düzeyinde aynı.
- Konum yorumu: Bütün A01 konumları **PDF sayfa sırası** yorumuyla kontrol edildi (`=== [PDF sayfa N] ===`). Basılı sayfa
  numarası PDF sırasından bir eksiktir (ör. PDF s. 15 = basılı 14); sentez bunu "PDF s." etiketiyle ve Kanıt sınırları
  bölümünde açıkça belirtiyor. PDF sırası basılı sayfa gibi sunulmamış.
- Sentez satır numaraları `sentez.md` dosyasına göredir.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | Kısa özet (s. 5): üç özet çalışması bilgi kalitesi/yenilikçi kapasite, girişimci yönelim, veri odaklı örgütsel öğrenme aracılarını sınıyor; tam metin çalışma strateji uyumunu aracı değil düzenleyici koşul olarak ele alıyor | A43, A88, A28, A01 | özet; PDF s. 18 (düzenleyici test ve Tablo 6) | desteklendi | onemli |
| 2 | Çevikliğin iki boyutu ve tanımları (s. 9) | A01 | PDF s. 6–7 (tanımlar doğru konumda; ancak pazar duyarlılığı tanımındaki "hızla" kaynağın bu tanımında yok, kaynak "effectively and efficiently" diyor; "rapidly" aynı sayfada çevikliğin genel açıklamasında geçiyor) | kismen | kucuk |
| 3 | Aracı / düzenleyici / kuramsal ayrımı; yapıların kaynaktaki adla aktarılması (s. 11) | sentezin kendi çerçevesi | — | desteklendi | kucuk |
| 4 | Yöntem sayıları: 5+4 sorgu, 52 tekrar, 162 tekil, 8/42/112, A28 eklenerek 9 onay; A01 tam metin, 8 özet (s. 15) | SUREC_EKI (süreç üst verisi) | — (8+42+112=162) | desteklendi | kucuk |
| 5 | Seçim ölçütü; A71 ve A47 bağlam, A09 ve A14 kullanılmadı (s. 17) | A71, A47, A09, A14 özetleri; SUREC_EKI | özet | desteklendi | kucuk |
| 6 | Bangladeş, 192 şirket; BA yetenekleri bilgi kalitesi ve yenilikçi kapasiteyi iyileştiriyor, bunlar çevikliği anlamlı etkiliyor; "kaldıraç noktası" (s. 23) | A43 | özet | desteklendi | onemli |
| 7 | "Bilgi kalitesi mekanizmasını doğrudan sınayan tek çalışmadır" (s. 23) | A43 + havuz | — (havuz içinde doğru, ancak cümlede "bu havuzda" kaydı yok; s. 53'te var) | kismen | kucuk |
| 8 | Ürdün, 104 firma; girişimci yönelim ilişkiyi açıklıyor; durağan özellik görüşüne itiraz (s. 25) | A88 | özet | desteklendi | onemli |
| 9 | Çin halka açık firmaları; DDOL kısmi aracı; fsQCA koşul örüntüleri; bağımsız değişken yönetsel beceriler (s. 27) | A28 | özet | desteklendi | onemli |
| 10 | Üç çalışma dinamik yetenekleri aracı olarak sınamıyor; A01 çevikliği üst düzey dinamik yetenek olarak aktarıyor (s. 29) | A01 (+ üç özet) | PDF s. 6 | desteklendi | kucuk |
| 11 | 161 kuruluş; küresel lojistik şirketleri ve büyük müşterileri; farklı bölüm yöneticileri; yol katsayıları 0,309 ve 0,280 (s. 33) | A01 | PDF s. 11 (örneklem), PDF s. 15 (katsayılar, p < 0,05) | desteklendi | onemli |
| 12 | Strateji uyumu yalnız BDAC→pazar duyarlılığı yolunu güçlendiriyor; diğer üç düzenleyici etki desteklenmedi (s. 33) | A01 | PDF s. 18 (metin + Tablo 6) | desteklendi | onemli |
| 13 | Etki pazar duyarlılığında daha güçlü; analitiği operasyonel uygulamalara taşıma araştırılmalı (s. 33) | A01 | PDF s. 19 | desteklendi | kucuk |
| 14 | Türbülans DDOL→çeviklik etkisini ve aracılığı olumlu düzenliyor (s. 35) | A28 | özet | desteklendi | onemli |
| 15 | Endüstri dinamizmi çeviklik ve performansı düzenliyor; yol ayrıntısı özette yok (s. 35) | A43 | özet | desteklendi | kucuk |
| 16 | 229 firma anket verisi; AI dış baskısı beklenenin tersine yalnız BAC–OA yolunda olumlu düzenleyici (s. 37) | A71 | özet ("survey data from 229 firms") | desteklendi | onemli |
| 17 | Meta-analizde bireycilik ve hoşgörü BDA–OA ilişkisini düzenliyor (s. 37) | A84 | özet | desteklendi | kucuk |
| 18 | BAC ortak yenilik–çeviklik ilişkisinde aracı; çeviklik varyansının %72'si (s. 41) | A71 | özet | desteklendi | onemli |
| 19 | Çeviklik BDAC ile pazar/finansal/operasyonel performans arasında aracı; OAA→pazar performansı aracılığı desteklenmedi (s. 43) | A01 | PDF s. 18 | desteklendi | kucuk |
| 20 | Pazarlama odaklı veri analitiği yeteneğinin üç bileşeni; çeviklik ve yeniliği olumlu etkiliyor; çeviklik kısmi aracı (s. 43) | A47 | özet | desteklendi | kucuk |
| 21 | A01: RBV tanımı alan yazından; tanım yetenek oluşumunu göstermiyor; altyapı/yönetim/personel uzmanlığı boyutları; kendi çerçevesi uyum + kaynak–konum–performans (s. 47) | A01 | PDF s. 4 (tanım, boyutlar, çerçeve), PDF s. 16 (Tablo 3 boyutları) | desteklendi | kucuk |
| 22 | Meta-analiz DCV'ye, ortak yenilik çalışması kurumsal kuram + RBV'ye dayanıyor (s. 47) | A84, A71 | özet | desteklendi | kucuk |
| 23 | Uyum bakışı durumsallık kuramından; düzenleyici/aracı türleri; olası doğrudan ilişki nedeniyle düzenleyici modelleme (s. 47) | A01 | PDF s. 6 | desteklendi | kucuk |
| 24 | Meta-analiz: 2019–2024, 34 çalışma, 42 örneklem; BDA çevikliği ve performansı olumlu etkiliyor; çeviklik süreç düzeyinde kısmi aracı (s. 51) | A84 | özet (kaynağın "positive impact" dili aktarılıyor) | desteklendi | onemli |
| 25 | Mekanizmalar havuzda birer çalışmada sınanıyor; karşılaştırma yapılamaz; uyum düzenleyicilerinde ayrışma (s. 53) | A43, A88, A28, A01, A71 | özet; PDF s. 18 | desteklendi | kucuk |
| 26 | Gelecek araştırma önerileri: özümseme/öğrenme yeteneği aracıları, örgüt yapısı/çevre karmaşıklığı düzenleyicileri, finansal tablo verisi (s. 55) | A01 | PDF s. 22 | desteklendi | kucuk |
| 27 | Girişimci yönelim çalışması boylamsal ve karma yöntem öneriyor (s. 55) | A88 | özet | desteklendi | kucuk |
| 28 | "YBS için öneri" (s. 55) | sentezleyici önerisi, açıkça etiketli | — (bulgu olarak sunulmamış) | desteklendi | kucuk |
| 29 | Kanıt sınırları: 1 tam metin, 6 özet; A28 örneklem büyüklüğü yok; özetlerde boylamsal bilgi yok; A01 yalnız anket; yapı farklılıkları (s. 59–62) | A01 PDF s. 22; özetler | — | desteklendi | kucuk |
| 30 | Hakem: A28 `dogrulandi` (dergi sayfası + ISSN, elle); A84/A88 DOAJ beyanı; diğerleri dolaylı dizin kaydı; makaleye özgü rapor yok (s. 63) | `kaynaklar.json`, SUREC_EKI | — (`kaynaklar.json` hakem alanlarıyla tutarlı; dolaylı kaynaklar "doğrulandı" olarak sunulmamış) | desteklendi | onemli |
| 31 | A43 ve A28 yıl/cilt çekinceleri; A88 makale numarası yok (s. 66) | künyeler | — | desteklendi | kucuk |
| 32 | Yalın anlatım: aracı mekanizma açıklaması (s. 71) | A01 | PDF s. 6 ("intervening variable") | desteklendi | kucuk |
| 33 | Yalın anlatım: "Bu bulgular değişkenler arasındaki ilişkileri gösterir; neden-sonuç kanıtı değildir." (s. 73) | A43, A88, A28, A01 | — (özette olmayan yöntem bilgisi artık yok) | desteklendi | onemli |
| 34 | Yalın anlatım: A43 ilişkileri "ilişkili bulundu" (s. 73) | A43 | özet | desteklendi | kucuk |
| 35 | Yalın anlatım: girişimci yönelimin genel açıklaması, özette olmadığı belirtilerek ayrılmış (s. 73) | — | — (kaynak dışı, açıkça etiketli tanım; bulgu değil) | desteklendi | kucuk |
| 36 | Yalın anlatım: yönetici becerileri "kısmen şirketin veriden öğrenmesi üzerinden" çeviklikle bağlantılı (s. 73) | A28 | özet | desteklendi | kucuk |
| 37 | Yalın anlatım: uyum olduğunda analitik yeteneğinin pazar değişikliklerine yanıt verme üzerindeki etkisi güçleniyor; düzenleyici tanımı (s. 73) | A01 | PDF s. 18 | desteklendi | kucuk |
| 38 | Yalın anlatım: "hem doğrudan hem de" ara adım ve koşullar üzerinden; birlikte işleyiş sınanmadı; her ara adım tek çalışmada (s. 75) | A43, A28, A01 | özet; PDF s. 15 ve 18 | desteklendi | kucuk |
| 39 | Yalın anlatım: A01 yalnız anket verisini sınırlılık olarak yazıyor; nedensellik kesinleşmiyor (s. 75) | A01 | PDF s. 22 ("Limitations… this study used a survey") | desteklendi | kucuk |
| 40 | Yalın anlatım: meta-analiz analitiğin çeviklikle "olumlu ilişkili" olduğunu gösteriyor; ara adımları birleştirmiyor (s. 75) | A84 | özet | desteklendi | kucuk |
| 41 | Kaynakça–metin eşleşmesi ve APA 7: 7 giriş, metinde 7 atıflı kaynak; künyeler `kaynaklar.json`/paket künyeleriyle aynı | künyeler | — | desteklendi | kucuk |

Ek not (kaynak içi tutarsızlık, sentezin hatası değil): A01, PDF s. 4'te veriyi "161 firmanın operasyon bölümlerindeki
üst düzey yöneticilerden" topladığını yazarken PDF s. 11'de farklı bölümlerin farklı anket bölümlerini yanıtladığını
belirtiyor. Sentez (s. 33) ayrıntılı veri toplama bölümünü (PDF s. 11) izliyor; bu tercih desteklidir ve önem düzeyi
taşımaz.

## v2 düzeltme listesinin kontrolü

| v2 maddesi | Konu | Durum |
|---|---|---|
| 1 (zorunlu, onemli — v2 satır 29) | Yalın anlatımda "ankete dayanan" ifadesi | **Giderildi.** s. 73: "Bu bulgular değişkenler arasındaki ilişkileri gösterir; neden-sonuç kanıtı değildir." A28 ve A43 için anket/kesitsel tasarım iddiası yok. |
| 2 (önerilen) | Aracılığın kısmi olduğu | **Giderildi.** s. 73: "kısmen şirketin veriden öğrenmesi üzerinden". |
| 3 (önerilen) | Düzenleyici ilişkinin doğru ifadesi | **Giderildi.** s. 73: "analitik yeteneğinin pazar değişikliklerine yanıt verme üzerindeki etkisinin güçlendiğini". |
| 4 (önerilen) | "Hem doğrudan" için PDF s. 15 | **Giderildi.** s. 75: "(Xie et al., 2022, PDF s. 15 ve 18) … [A01, s. 15] [A01, s. 18]". |
| 5 (önerilen) | Meta-analiz cümlesinde nedensellik dili | **Giderildi.** s. 75: "olumlu ilişkili olduğunu gösteriyor". |
| 6 (önerilen) | A28 yıl/cilt çekincesi | **Giderildi.** s. 66: A28 için 2024 yılının kaynak üst verisindeki yıl olduğu ve cilt 125(1) basım yılının doğrulanmadığı eklenmiş. |

Düzeltme turunda yeni kaynak, bulgu veya kaynakça girişi eklenmemiş; `kaynaklar.json` v2 paketiyle aynı SHA-256'ya sahip.

## Şüpheli içerik

Kaynak bloklarında (A01 tam metni ve sekiz özet), süreç ekinde ve sentezde talimat benzeri veya şüpheli içerik
görülmedi. Hiçbir kaynak `supheli` işaretlenmedi.

## Düzeltme listesi

Zorunlu düzeltme yok. Aşağıdaki küçük notlar karar üzerinde etkili değildir; yayın öncesinde insan operatör isterse
uygulayabilir (düzeltme turu sınırı 2/2 dolmuştur).

1. **(kucuk — satır 2, s. 9)** Pazar duyarlılığı çevikliği tanımındaki "hızla" yerine kaynağın tanımına uygun
   "etkili ve verimli biçimde yanıt verme" denebilir (A01, PDF s. 6).
2. **(kucuk — satır 7, s. 23)** "doğrudan sınayan tek çalışmadır" cümlesine "bu kaynak havuzunda" kaydı eklenebilir.

Kritik bulgu yok. Kaynak, DOI, yazar, sayı veya sayfa uydurması bulunmadı. A01 sayısal değerleri (161; 0,309; 0,280) ve
bütün A01 konumları PDF sayfa sırası yorumuyla doğru. Özet düzeyindeki kaynaklara sayfa numarası, ölçüm aracı veya
etki büyüklüğü atfedilmemiş. Kaynakça–metin eşleşmesi tam (7/7). v2'nin zorunlu maddesi ve önerilen beş maddesinin
tamamı giderildi. `onemli` düzeyindeki bütün iddialar `desteklendi`.

Karar: gecti
