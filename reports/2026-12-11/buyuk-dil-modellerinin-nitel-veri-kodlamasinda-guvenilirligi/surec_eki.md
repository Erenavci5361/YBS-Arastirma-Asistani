# Koşu #7 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md` ve
`cikarim_raporu.md` dosyalarından 11 Aralık 2026'da okundu.

- 11 Aralık 2026'da 11 sorgu gönderildi: OpenAlex O01–O07, Crossref C01–C04. Türkçe sorgular O06 ve C03'tür.
  O07 ve C04 temel kaynak sorgularıdır (2000–2014). Diğer sorgular 2020–2026 aralığındadır. Hata kaydı yok.
- Sorgu başına toplam sonuç / alınan: O01 4376/100, O02 2520/100, O03 242/100, O04 1357/100, O05 2172/100,
  O06 159/100, O07 79/79. Crossref ön filtre sonrası kalan: C01 16, C02 14, C03 2, C04 13.
- 78 tekrar birleştirildi; 646 tekil kayıt havuza alındı.
- Ağsız uygunlukta 149 kayıt yüksek/orta/belirsiz işaretlendi ve özet kesiti okundu (`okundu: true`); 497 kayıt
  başlık ve anahtar sözcük taramasıyla kapsam dışı sayıldı (`okundu: false`).
- `enrich` ve `check-pages` yalnız bu 149 kayda uygulandı. `assess` önerisi 112 dahil, 37 insana sor, 497 hariç idi.
- Profil üst sınırı (15) nedeniyle 97 dahil önerisi `kural: "eleyici"` ile hariç tutuldu (`not: yedek_havuz`,
  eski karar `gecmis` içinde). Kayıtlı karar 15 dahil, 37 insana sor, 594 hariçtir.
- Dahil kümesinin seçim ölçütü (`eleme_ozet.md` → "Önerilen set" altındaki seçim ölçütü paragrafı; `eleme.json` →
  yedek kayıtların `gecmis[].neden` alanı): önce `degerlendirme.json` içinde hakem durumu `dogrulandi`, erişimi
  `tam_metin` ve uygunluğu `yuksek` olan, LLM ile insan kodlamasını doğrudan karşılaştıran çekirdek çalışmalar; sonra
  alt boyut kapsamını tamamlayan, yalnız özetle erişilen kaynaklar (yanlılık A94, öncü karşılaştırma A03, derleme A415,
  temel güvenirlik ölçütü A10). Seçimdeki erişim düzeyleri `check-pages` tahminidir; kesin erişim çıkarımda belirlendi.
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 12 kaynak `dogrulandi` (derginin hakem politikası sayfası
  okundu: A07, A08, A44, A192, A195, A203, A270, A273, A313, A356, A415, A453), 3 kaynak `dolayli` (A03, A10, A94;
  dayanak yalnız dizin kayıtları, A03'te ek olarak editoryal tarihler). `dolayli`, sözleşmedeki üç değerli hakem
  sınıflamasında (`dogrulandi` / `belirsiz` / `hayir`) ayrı bir değer değildir; motorun dizin/yayıncı beyanına dayanan
  ara etiketidir ve kural K5'te Dahil önerisine izin verir. Sözleşmenin üç değerli sınıflamasında `dolayli` kaynaklar `dogrulandi` sayılmaz; bu yüzden raporda kesin olarak hakemli diye sunulmaz ve hakem dayanaklarının dizin kaydı olduğu Kanıt sınırları bölümünde belirtilir.
- Operatör 15 kaynağı değişiklik yapmadan onayladı (`onay.md`, `onay.json`; 14 `kullanildi`, 1
  `kullanildi_yalniz_baglam`).
- Onaylı 15 kaynağın 9'undan (A07, A08, A192, A195, A203, A270, A313, A356, A453) kimliği doğrulanmış PDF metni,
  6'sından (A03, A10, A44, A94, A273, A415) özet çıkarıldı. Elemede A44 ve A273 tam metin görünüyordu; çıkarımda
  A44'ün PDF kimliği doğrulanamadı, A273 için doğrulanmış yerel PDF bulunamadı.
- Şüpheli içerik taraması: A07, A08, A195, A270 (Ek A, PDF s. 12) ve A453'te talimat benzeri metinler bulundu. Bunlar makalelerin yöntem
  bölümlerinde yayımlanmış LLM istem örnekleridir; veri olarak ele alındı, uygulanmadı.
- Ücretli API veya model çağrısı yapılmadı.
- Sentez bir düzeltme turundan geçti (denetim paketi v1, kimlik 7196276a…, karar `duzeltme`). Yalnız denetçinin işaretlediği maddeler düzeltildi; yeni kaynak veya kaynakça girişi eklenmedi, `kaynaklar.json` ve `metin/` değişmedi. Önceki sürüm `surumler/sentez-v1/`, v1 denetimi `surumler/denetim-v1/` altındadır.
- Sentez ikinci bir düzeltme turundan geçti (denetim paketi v2, kimlik ea14c6df…, karar `duzeltme`). Yine yalnız denetçinin işaretlediği maddeler düzeltildi; yeni kaynak eklenmedi. v2 sürümü `surumler/sentez-v2/`, v2 denetimi `surumler/denetim-v2/` altındadır.
- Bu ekteki tarama sayıları, onay ve hakem dağılımı denetim paketinde yer almayan koşu dosyalarına (`tarama_kaydi.md`, `onay.md`, `onay.json`, `kaynaklar.json`, `degerlendirme.json`) dayanır; denetçi bunları paket içinden doğrulayamaz. Paketteki kaynak bloklarının üst bilgisi erişim ve kullanım durumlarını taşır.
