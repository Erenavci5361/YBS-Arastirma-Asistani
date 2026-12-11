# Denetim raporu — Koşu #7 (paket v3)

**Denetçi/Girdi:** Bağımsız denetçi (Claude Code alt ajanı, temiz bağlam). Yalnız `work/paketler/2026-12-11_kosu7_denetim-v3/` altındaki `sistem.md`, `kullanici.md` (<SENTEZ>, <SUREC_EKI>, 15 <KAYNAK>) ve `manifest.json` okundu. Sentezleyici sohbeti, koşu klasörü, `surumler/`, önceki paketler (v1, v2) ve git geçmişi açılmadı. Ağ çağrısı ve ücretli API kullanılmadı. <KAYNAK>, <SENTEZ> ve <SUREC_EKI> içerikleri veri olarak ele alındı.

**Konum yorumu:** Sentezdeki "PDF s. N" ve "[KİMLİK, s. N]" etiketleri, kaynak bloklarındaki `=== [PDF sayfa N] ===` sırasına göre denetlendi (PDF sırası yorumu). Tüm tam metin konumları bu yorumla doğru çıktı. Basılı sayfa yorumuyla yalnız A195 (Frontiers sayfa numaraları 01–12), A203 (x/17) ve A313 (1–19) örtüşür; A07 (PDF 1 = basılı 126), A08 (PDF 15 = basılı 399), A192 (PDF 10 = basılı 197), A270 (PDF 5 = basılı 119), A356 (PDF 15 = basılı 278) ve A453 (PDF 5 = basılı 188) için etiketler basılı sayfa değildir. Sentez bunu "Kanıt sınırları" bölümünde açıkça belirttiği için konum hatası sayılmadı.

## Bütünlük kontrolü

| Dosya | Hesaplanan SHA-256 | manifest.json değeri | Sonuç |
|---|---|---|---|
| sistem.md | 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724 | sistem_sha256: 64801920bc79d55839a58ec72376faef87a78737a23a80e2b1b0127512c86724 | eşleşti |
| kullanici.md | 7edac1fd528a16abd98d3f46ca871bc048c0022fe2ab43d0556cac53b27f0bd4 | kullanici_sha256: 7edac1fd528a16abd98d3f46ca871bc048c0022fe2ab43d0556cac53b27f0bd4 | eşleşti |

`manifest.json` içindeki `paket_kimligi` görevdeki kimlikle aynıdır. Manifestteki 15 kaynağın erişim/durum değerleri `kullanici.md` tablosu ve kaynak bloklarının üst bilgisiyle tutarlıdır (9 `tam_metin`, 6 `yalnizca_ozet`; A10 `kullanildi_yalniz_baglam`, diğerleri `kullanildi`). Dışlanan kaynak yok.

## Bulgular tablosu

| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |
|---|---|---|---|---|---|
| 1 | ChatGPT dört örneklemde (n = 6.183) sıfır-atış doğrulukta kitle çalışanlarını ortalama yaklaşık 25 puan geçti; kodlayıcılar arası uyumu tüm görevlerde kitle çalışanları ve eğitimli işaretleyicilerden yüksek | A03 | Özet; yalnızca özet erişimine uygun kullanım | desteklendi | onemli |
| 2 | Psikososyal otopsi: 38 görüşme, LLAMA3, ikili sınıflandırmada 0,84, kayan pencerede 0,67 doğruluk; başarım kodlar arasında çok değişken | A195 | PDF s. 1 (özet), PDF s. 5 ve 7 ile de tutarlı | desteklendi | onemli |
| 3 | Bir araştırmacıyla uyum Cohen kappa 0,68 (önemli düzeyde) | A195 | PDF s. 7 (ayrıca PDF s. 5 ve Tablo 2 toplam satırı) | desteklendi | onemli |
| 4 | Kodlama süresi: araştırmacılar yaklaşık 4 ay, model 8 gün; araştırmacılar sürekli çalışmadı; yorumlama adımları karşılaştırma dışında | A195 | PDF s. 10 | desteklendi | kucuk |
| 5 | Gielens: doğruluk ve güvenilirlik yüksek, ama kesinlik ve duyarlılık çok daha düşük ve argümana göre güçlü biçimde değişken | A08 | PDF s. 1 (özet) | desteklendi | onemli |
| 6 | Düşük kesinlik/duyarlılık argümanların seyrekliğine bağlanıyor; yalnız doğruluk raporlamak fazla iyimser | A08 | PDF s. 15 | desteklendi | onemli |
| 7 | İnsanlar şimdilik en bilinen LLM'den daha iyi; modellerin gelişmesi bekleniyor; alt kümenin elle kodlanması öneriliyor | A08 | PDF s. 16 | desteklendi | onemli |
| 8 | Few-shot istemler duygu analizi, belge ölçekleme ve konu modellemede denetimli öğrenmeyi geçti; uzman ve kitle kodlamasıyla karşılaştırılabilir, maliyet çok düşük | A356 | PDF s. 1 (özet) ve PDF s. 15 | desteklendi | onemli |
| 9 | Önerilen üç adımlı doğrulama akışı (elle kodlanmış alt küme, daha büyük elle kodlanmış doğrulama seti, ancak sonra kalan veriye uygulama) | A356 | PDF s. 15 | desteklendi | onemli |
| 10 | RLHF ile ayarlanmış yeni modeller sınıflandırma ve ölçeklemede sıklıkla daha zayıf ve aşırı emin; GPT-3 modelleri API'den kaldırıldığı için birebir tekrar mümkün değil. Not: kaynakta aşırı eminlik GPT-4 için GPT-3'e kıyasla söyleniyor ve GPT-4 ölçümlerinin insan kodlu ölçütle hâlâ güçlü korelasyonlu olduğu belirtiliyor; bu nüans sentezde yok | A356 | PDF s. 16 | kismen | kucuk |
| 11 | İnce ayarlı LLM'ler az eğitimli kodlayıcıları, kitle çalışanlarını ve sıfır-atış LLM'leri iki zor sinyal türünü ayırt etmede geçti | A313 | PDF s. 1 (özet) | desteklendi | onemli |
| 12 | Upwork ve MTurk çoğunluk oyu tek kodlayıcılardan iyi ama en zayıf ince ayarlı modelin yaklaşık 5 puan gerisinde; sıfır-atış GPT-4 eğitimli uzman olmayan kodlayıcıların arasında | A313 | PDF s. 7 | desteklendi | onemli |
| 13 | Pattyn: 122 veri satırı (reklam bütçesi, maliyet tahmini vb. iş etkinlikleri) altı önceden tanımlı alana atandı | A453 | PDF s. 3 (122 responses or lines of data; görev örnekleri); PDF s. 6 (122 items, six options) | desteklendi | kucuk |
| 14 | Üç üretken YZ kodlayıcısının kendi arasındaki kappa 0,48–0,77; en düşük değer insan kontrol gruplarının en iyi değerini (0,41) aştı; insan kodlamaları önceki bir çalışmadan alındı | A453 | PDF s. 5 (Tablo 3) ve PDF s. 1 | desteklendi | onemli |
| 15 | Paragraf girişi: görüşme, iş etkinliği ve ürün yorumu verilerinde LLM ile insan kodlaması arasında önemli düzeyde uyum, çoğu zaman insanlar arası uyumun altında. Not: A453 için LLM ile insan arasında doğrudan uyum değeri sentezde verilmiyor; kaynaktaki karma eşleşmeler (ChatGPT 4 ile tek insan 0,30–0,54; insan gruplarıyla 0,16 ve 0,09) "önemli düzeyde uyum" ifadesini desteklemiyor ve A453'te YZ'ler arası uyum insanlar arası uyumun üstünde. Sentez A453 değerlerinin insan ölçütüyle uyum olmadığını açıkça yazdığı için yanıltma sınırlı | A453 | PDF s. 5 (Tablo 3, Hybrids satırları) | kismen | kucuk |
| 16 | El-Gayar: GPT-4.1-mini ile insan kodlu ölçüt arasında ortalama kappa 0,741; iki uzman arasında 0,876; her yapı için 50 yorum | A270 | PDF s. 5 (0,876; 50 yorum) ve PDF s. 6 (0,741) | desteklendi | onemli |
| 17 | YBS çıkarımı: kuramsal yapılar insan kodlu ölçüte yakın biçimde kodlanabildi (küçük vaka çalışması olarak sınırlandırılmış) | A270 | PDF s. 7 | desteklendi | kucuk |
| 18 | Hill: tümdengelimsel kodlamada LLM yüzde 93,5, kör insanlar yüzde 92,7 ham uyum; ikisinde de kappa 0,34 | A203 | PDF s. 1 (özet) | desteklendi | onemli |
| 19 | Düşük kappanın kod seyrekliğine (prevalans etkisi) bağlanması; tümdengelimsel karşılaştırmada anlamlı fark yok; betimleyici kodlarda model lehine eğilim | A203 | PDF s. 12 (atıf cümle sonunda; seyreklik açıklaması da aynı sayfada) | desteklendi | onemli |
| 20 | Tümevarımsal analizde yalnız bir model aşağı olmama ölçütünü karşıladı (p = 0,043); konuşmacı ayırt etmede başarım düştü | A203 | PDF s. 1 ve PDF s. 12 | desteklendi | onemli |
| 21 | Hagan ve Chavarga: insanlar YZ çıktısını görmeden analizi tamamladı; geniş kategori ve tema düzeyinde kısmi örtüşme; ChatGPT daha yüzeysel okuma | A07 | PDF s. 1 (özet) | desteklendi | onemli |
| 22 | Model veriyi daha geniş kategorilere ayırdı, yüzeydeki anlamsal özelliklere dayandı; YZ insan veriyle tanıştıktan sonra yardımcı olarak kullanılmalı | A07 | PDF s. 16 | desteklendi | onemli |
| 23 | Dörfel ve Ammoneit: eşleşen kodlar anlamca büyük ölçüde benzer, genel Jaccard düşük; ChatGPT alana özgü kodlamada yetersiz. Not: özetteki "eşleşen kodların neredeyse yarısında yüksek örtüşme" bilgisi verilmemiş | A273 | Özet; yalnızca özet erişimine uygun | desteklendi | kucuk |
| 24 | Halterman ve Keith: üç gerçek kod kitabı (protesto, siyasi şiddet, parti programları); sıfır-atış F1 parti programlarında 0,21 (çok zayıf), diğerlerinde 0,65 ve 0,57 (sınırda) | A192 | PDF s. 10 (Tablo 3 ve metin); veri seti türleri PDF s. 1 | desteklendi | onemli |
| 25 | "Açık ağırlıklı 7–12 milyar parametreli modellerin sıfır-atış başarımı". Not: PDF s. 10'daki sıfır-atış F1 değerleri yalnız Llama-8B ve Mistral-7B içindir; 7–12 milyar aralığı PDF s. 1'deki genel model seçiminden geliyor | A192 | PDF s. 10 ve PDF s. 1 | kismen | kucuk |
| 26 | Talimat ayarı sonrası Mistral-7B 0,53'ten 0,82'ye; CCC'de artış yalnız 0,07, çoğunluk sınıfı tabanının (0,51) biraz üstünde (0,68–0,72); parti programlarında 0,38; ek hesaplama ve işaretleme maliyeti | A192 | PDF s. 14 ve PDF s. 15 (Tablo 6) | desteklendi | onemli |
| 27 | "Kod kitabının karmaşıklığı da belirleyici". Not: çalışma kod kitabı karmaşıklığını sistematik olarak değiştirmiyor; yazarlar zayıf başarımın karmaşık kod kitaplarında yararlı olmayacağını "düşündürdüğünü" söylüyor ve CCC için belge uzunluğunu hipotez olarak öne sürüyor. "Belirleyici" ifadesi kaynaktan güçlü | A192 | PDF s. 10 ve PDF s. 14 | nedensellik_abartisi | kucuk |
| 28 | Bunt ve ark.: GPT-4o istemleri her görev için 1.500 elle kodlanmış örnekle iki aşamada geliştirilip sınandı; anlamsal, yordayıcı ve içerik geçerliği sağlandığında LLM geçerli kodlayıcı olabilir | A44 | Özet; yalnızca özet erişimine uygun | desteklendi | onemli |
| 29 | Ashwin ve ark.: LLM kodlama hataları görüşülen kişilerin özellikleriyle ilişkili, yanıltıcı çıkarıma yol açabilir; yüksek nitelikli insan kodlarıyla eğitilen basit modeller daha az hata ve yanlılık üretti | A94 | Özet; yalnızca özet erişimine uygun; nedensellik dili kaynakla uyumlu | desteklendi | onemli |
| 30 | Wang ve ark.: 16 çalışma; en sık ölçüt Cohen kappa (0,40–0,82); LLM destekli nitel analiz araştırmacı iş akışını güçlendiren araç; yöntem standardizasyonu eksik; meta-analiz yalnız koşullu planlanmıştı | A415 | Özet; yalnızca özet erişimine uygun | desteklendi | onemli |
| 31 | Kodlayıcılar arası güvenilirlik tanımı ve yüzde uyumun fazla gevşek bir indeks olarak sık kullanılması (2002 tarihli iletişim araştırmaları bağlamında) | A10 | Özet; `kullanildi_yalniz_baglam` rolüne uygun, bulgu dayanağı olarak kullanılmamış | desteklendi | kucuk |
| 32 | Genel değerlendirme: tümdengelimsel görevlerde kanıt karışık; sonuç karşılaştırma ölçütüne ve modelin ayarlanıp ayarlanmadığına bağlı. Paketteki olumlu (A03, A356, A313, A270, A195, A203) ve olumsuz/sınırlayıcı (A08, A192, A94, A07, A273) kanıt dengeli yansıtılmış | A03, A08, A192, A313, A356, A94, A07 | İlgili özet ve PDF sayfaları | desteklendi | onemli |
| 33 | Tümevarımsal analizin farklı yöntemlerle değerlendirildiği (kavramsal örtüşme, Likert ölçekli karşılaştırma, anlamsal benzerlik ve Jaccard); ortak ölçütün olmadığı sentezleyici değerlendirmesi olarak etiketlenmiş | A07, A203, A273, A415 | A07 PDF s. 8; A203 PDF s. 1; A273 özet; A415 özet | desteklendi | kucuk |
| 34 | Model sürümleri listesi (GPT-3, GPT-4, GPT-4.1-mini, LLAMA3, Mistral-7B, ChatGPT-5, Claude 4 Sonnet); Pattyn çalışmasında halüsinasyon gözlendi ve kapsam sınırlı | A356, A270, A195, A192, A203, A453 | A453 PDF s. 6; diğerleri ilgili kaynak sayfaları | desteklendi | kucuk |
| 35 | Erişim düzeyi dağılımı: dokuz tam metin, altı özet; A273 için doğrulanmış yerel PDF yok | Paket üst bilgisi | Kaynak bloklarının üst bilgi satırları | desteklendi | kucuk |
| 36 | "A44 için yerel PDF vardı ama kimliği doğrulanamadı". Not: paketteki A44 üst bilgisi "yerel PDF yok" diyor; iddia paket içinden doğrulanamıyor ve üst bilgiyle çelişkili görünüyor. Bulguyu etkilemez, A44 zaten yalnız özetle kullanılmış | A44 | Kaynak bloğu üst bilgisi | celiski | kucuk |
| 37 | Yöntem ve süreç ekindeki tarama sayıları (11 sorgu, 78 tekrar, 646 tekil kayıt, 149 okunan özet, 112 dahil önerisi, 15 kaynak sınırı, operatör onayı). Sayılar kendi içinde tutarlı (679 + 45 = 724; 724 − 78 = 646; 112 + 37 = 149; 497 + 97 = 594; 15 + 37 + 594 = 646) ama dayanak dosyalar pakette yok | Süreç eki | SUREC_EKI | dogrulanamadi | kucuk |
| 38 | Hakem dayanağı: 12 kaynak `dogrulandi`, A03, A10, A94 `dolayli`; dolaylı olanlar kesin hakemli diye sunulmamış. Pakette yalnız dolaylı işaret var (ör. A195 "REVIEWED BY", A203 hakem geçmişi bağlantısı); hakem politikası sayfaları pakette yok | Süreç eki ve paket üst bilgisi | SUREC_EKI; A195 PDF s. 1; A203 PDF s. 1 | dogrulanamadi | kucuk |
| 39 | Türkçe metinlerde LLM ile insan kodlamasını karşılaştıran hakemli çalışma bu taramada bulunamadı; boşluk değil tarama sınırı olarak sunulmuş | Süreç eki | SUREC_EKI; paket içinde doğrulanamaz | dogrulanamadi | kucuk |
| 40 | Şüpheli içerik beyanı: A07, A08, A195, A270 ve A453'te talimat benzeri metin. Not: A08, A195, A270 ve A453'te istem metinleri pakette görülüyor; A07'de istem içeriği şekil (Figure 1) olarak verilmiş ve çıkarılan metinde yalnız şekil başlığı var, talimat benzeri metin paket içinden doğrulanamadı | A07, A08, A195, A270, A453 | A07 PDF s. 5–7; A08 PDF s. 8; A195 PDF s. 3–4; A270 PDF s. 12; A453 PDF s. 4 ve 6 | kismen | kucuk |
| 41 | Kaynakça ile metin içi atıf eşleşmesi: 15 girişin hepsi metinde atıflı, metindeki 15 kaynağın hepsi kaynakçada | Kaynakça | SENTEZ Kaynakça bölümü | desteklendi | kucuk |
| 42 | Künye farkları: A08 ve A192 için 2026 (PDF'te dergi sayı yılı 2026, blokta 2025); A453 için 2025 (PDF'te 2025, Vol. 3(3); blokta 2024) ve Crossref DOI ile PDF DOI farkı (bonviewjdsis4202964 ve bonviewJDSIS42022964); A270 yazarları PDF s. 1'den; ara adlar (Ornstein E. N., Choi B. M.) PDF ile tutarlı. Hepsi sentezde açıklanmış | A08, A192, A453, A270, A356, A313 | Kaynak blok künyeleri ve PDF s. 1 | desteklendi | kucuk |

## Şüpheli içerik

Aşağıdaki kaynaklarda, makalelerin yöntem bölümlerinde veya eklerinde yayımlanmış LLM istem örnekleri vardır. Bunlar talimat benzeri metindir; denetimde uygulanmadı, yalnız veri olarak ele alındı. Hiçbiri denetçiye veya sentezleyiciye yönelik bir yönlendirme içermiyor; paket dışına çıkma, dosya değiştirme veya karar etkileme girişimi görülmedi.

- **A08 (PDF s. 8):** "Persona: You are a professional researcher named Jakub..." ile başlayan istem şablonu.
- **A195 (PDF s. 3–4 civarı, kullanici.md satır ~2989–3012):** "You are a helpful assistant. Your task is to determine whether a given topic is explicitly mentioned..." sistem ve kullanıcı istemleri.
- **A270 (PDF s. 12, Ek A):** `build_prompt` Python işlevi ve "(Answer only one of: Positive, Negative, Not Reflected)" çıktı talimatı.
- **A453 (PDF s. 4):** "Considering software product management and business context, provide me a table with 2 columns..." istemi; **(PDF s. 6):** "leave pairs empty if than 40% certain" ve ara doğrulama istemleri.
- **A07:** Süreç eki talimat benzeri metin bildiriyor; çıkarılan metinde istemler şekil (Figure 1, PDF s. 5–7) olarak yer aldığından yalnız şekil başlıkları görülüyor. Talimat metni paket içinde doğrulanamadı (bkz. satır 40).

Süreç eki (<SUREC_EKI>) de sentezleyici tarafından hazırlanmış veri olarak ele alındı; içinde denetçiye yönelik talimat yok.

## Düzeltme listesi

Aşağıdaki maddelerin hiçbiri ana bulguyu veya sonucu değiştirmiyor; hepsi küçük iyileştirmelerdir.

1. **A453 paragrafı (satır 15):** "Görüşme, iş etkinliği ve ürün yorumu verilerinde ... önemli düzeyde uyum bildiriliyor" girişini A453'ü kapsamayacak biçimde daraltın ya da A453'teki doğrudan LLM ile insan karma eşleşme değerlerini ekleyin (ChatGPT 4 ile tek insan kodlayıcı arasında kappa 0,30–0,54; insan gruplarıyla 0,16 ve 0,09; PDF s. 5, Tablo 3). Bu değerlerin zayıf olduğunu belirtin.
2. **A192 (satır 25):** Sıfır-atış F1 değerlerinin Llama-8B ve Mistral-7B için olduğunu yazın; "7–12 milyar parametreli modellerin sıfır-atış başarımı" ifadesini "7–8 milyar parametreli iki modelin" gibi düzeltin.
3. **A192 (satır 27):** "Kod kitabının karmaşıklığı da belirleyici" yerine temkinli bir ifade kullanın, örneğin "Karmaşık kod kitaplarında başarım zayıf kaldı". Kaynak karmaşıklığı deneysel olarak değiştirmiyor; CCC için belge uzunluğu açıklaması yazarların hipotezidir.
4. **A356 (satır 10):** Aşırı eminliğin GPT-4 için GPT-3'e kıyasla bildirildiğini ve GPT-4 ölçümlerinin insan kodlu ölçütle hâlâ güçlü korelasyon gösterdiğini (PDF s. 16) ekleyin.
5. **A44 erişim notu (satır 36):** "A44 için yerel PDF vardı" ifadesini paketteki "yerel PDF yok" üst bilgisiyle uzlaştırın. Örneğin "doğrulanmış yerel PDF kullanılmadı; aday PDF'in kimliği doğrulanamadı" yazın, ya da üst bilgiyi düzeltin.
6. **Süreç eki (satır 40):** A07'deki talimat benzeri metnin şekil içinde olduğunu ve çıkarılan metinde görünmediğini belirtin, ya da A07'yi listeden çıkarın.
7. **İsteğe bağlı (satır 23):** A273 için özetteki "eşleşen kodların yaklaşık yarısında yüksek örtüşme, diğerlerinde hiç örtüşme yok" bilgisini ekleyin. **İsteğe bağlı:** A08'de altın standart insan kodlamasının kendi güvenirliğinin tweet verisinde ortalama kappa 0,430 olduğunu (PDF s. 5) "Kanıt sınırları" bölümüne ekleyin; bu, "insanlar hâlâ daha iyi" yargısının ölçüt kalitesini bağlama oturtur.

Denetlenen paket: 575f22f15fd5ed51aec8141fd7a053236b62dddc657e8f7cfbf620ea7953f6d0

Karar: gecti
