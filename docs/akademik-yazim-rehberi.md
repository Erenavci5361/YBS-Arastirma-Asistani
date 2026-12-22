# Akademik yazım rehberi — kuram temelli literatür sentezi

Sürüm 1 · 2026-12-22 · D02 döneminden itibaren her sentezde geçerlidir. Sözleşme: `promptcontract.md` §3.
Sentez istemindeki karşılığı: `synthesis.kuram_rules` (paket `kaynaklar.json` içinde `"kuram"` tanımlıysa eklenir).

Bu rehber aşağıdaki kaynaklardan **okunarak** derlendi. Her kural, dayandığı kaynağa harfle bağlanmıştır.
Kurallar kaynakların özeti değil, bu projenin 3–4 sayfalık sentezine uyarlanmış hâlidir.

| Kod | Kaynak | Okunan kesit |
|---|---|---|
| **[T]** | TÜBİTAK ARDEB, *1001 Araştırma Projelerinin Yazımında Dikkat Edilecek Hususlar* (2026, PDF sunum) | "Özgün Değer" ve "Araştırma Sorusu ve/veya Hipotezi" önerileri; ÜYZ kullanım kuralları; iade nedenleri; düşük puan alan projelerde öne çıkan eleştiriler |
| **[Y]** | Trabzon Üniversitesi Lisansüstü Eğitim Enstitüsü, *Tez Yazım Kılavuzu* (bir YÖK üniversitesi enstitü kılavuzu örneği) | "Anlatım ve Dil" (s. 7); Giriş (s. 13–14); "Araştırmanın Kuramsal Çerçevesi" ve "Literatür Taramasının Sonucu" (s. 17) |
| **[W]** | Webster, J., & Watson, R. T. (2002). Analyzing the past to prepare for the future: Writing a literature review. *MIS Quarterly, 26*(2), xiii–xxiii | Giriş ve sınırlar (s. xv), kavram merkezli yapı (s. xvi), kavram matrisi (s. xvii), tablolar, ton ve zaman kipi (s. xviii), kuramsal gelişme ve önerme gerekçesi (s. xix) |
| **[N]** | Northwestern University Writing Place, *How to Write a Literature Review* (3.3) | Kapsam, analiz, sentez türleri, giriş/gövde/sonuç, fiil zamanı, ton |
| **[A]** | APA 7 (projede zaten zorunlu) | Metin içi atıf ve kaynakça |

**YÖK hakkında not:** Ulusal düzeyde YÖK'ün yayımladığı tek bir yazım kılavuzu bulunamadı; tez yazım kılavuzlarını
üniversitelerin enstitüleri yayımlıyor. Bu yüzden [Y] bir enstitü kılavuzu örneği olarak kullanıldı. Kendi
enstitünüzün kılavuzu tezde bağlayıcıdır.
**TÜBİTAK hakkında not:** [T] proje önerisi içindir; buradan yalnız literatür değerlendirmesine ilişkin ilkeler alındı.

---

## 1. Yapı (rapor.md bölümleri)

0. **Öz ve anahtar kelimeler** — 150–250 sözcük; amaç, yöntem, ana bulgu ve kuramsal sonuç; ardından 3–7 Türkçe
   anahtar kelime [Y: tez özeti ve anahtar sözcükler; T: TR Dizin ölçütlerinde her makalede öz ve anahtar kelime].
1. **Giriş ve kapsam** — konuyu güdüle, ana kavramların çalışma tanımını ver, katkıyı açıkça söyle [W s. xv];
   analiz düzeyini (birey / grup / örgüt), bağlamı ve zaman sınırını belirt [W s. xv]. Araştırma sorusu metinde
   göze çarpmalı ve "bu inceleme neden gerekli?" sorusunu abartısız yanıtlamalı [T].
2. **Kuramsal çerçeve** — dayanak kuramın yapıları, temel önermesi ve konuya nasıl uygulandığı; tanımlar
   alanın kabul görmüş çerçevesine uygun olmalı [Y s. 17]. Aynı kuramı kullanan çalışmalar varsa çerçeve,
   o çalışmalar incelenmeden **önce** tanıtılır.
3. **Yöntem** — tarama dizinleri, sorgular, tarih, dahil/hariç ölçütleri, sayılar (sözleşme §3; [N] adım 2).
4. **Bulgular** — **kavram merkezli** alt başlıklar; alt başlıklar kuramın yapılarından/ilişkilerinden türetilir
   [W s. xvi]. Yazar merkezli ("A şunu buldu. B şunu buldu.") anlatım sentez sayılmaz [W s. xvi; Y s. 17; T].
5. **Ayrışan bulgular ve boşluklar** — çelişkiler, kuramın açıklamadığı bulgular, yöntem/örneklem eksikleri;
   literatürün hangi açığı açık bıraktığı belirgin olmalı [T; N].
6. **Sonuç ve kuramsal çıkarımlar** — kanıtın kurama katkısı (doğrular / sınır koşulu ekler / genişletir),
   YBS uygulaması için çıkarım ve gelecek araştırma yolu [W s. xix; Y s. 17 "Literatür Taramasının Sonucu"; N].
7. **Kanıt sınırları** — (proje kuralı) erişim düzeyi, belirsiz hakem durumu, az kanıt.
8. **Kaynakça** — APA 7; her giriş metinde atıflı, tersi de [A; T: "ham liste" değil, metinle ilişkili]. DOI'si olan
   her kaynakta DOI bağlantısı yazılır (TÜBİTAK EK-1 Kaynaklar kuralı: DOI eklenmesi zorunlu) [T].

## 1a. Kaynak seçimi: kuram ve güncellik (kullanıcı kararı, 2026-12-23)

- Öncelik kuramı kullanan veya sınayan çalışmalardadır; kuram dışı doğrudan kanıt ikinci sıradadır ve ayrı etiketlenir.
- Tarama yılı `research_profile.toml [tarama].guncel_yil_araligi` (2020–2026); elemede 2023–2026 öne geçer.
  Kuramın temel kaynakları (ör. Barney, 1991) bu sınırdan muaftır ve "kuram temeli" olarak ayrı tutulur.
- Raporun Yöntem bölümü kaynakların yıl dağılımını ve kaçının kuramı kullandığını yazar.

## 2. Sentez kuralları

- **Ham özet değil analiz:** Çalışmalar sıralanmaz; aynı kavram altında karşılaştırılır, benzeşen ve ayrışan
  sonuçlar birlikte verilir [T; Y s. 17].
- **Kavram matrisi:** Eleme sonrası her kaynak için kuram yapıları × kaynak tablosu (`work/<run>/kavram_matrisi.md`)
  çıkarılır; gerekiyorsa analiz düzeyi (O/G/B) sütunu eklenir. Bulgular bölümünün alt başlıkları bu matristen
  gelir [W s. xvii].
- **Tablo değer katmalı:** Tablolar makale listesi olamaz; değişken, analiz düzeyi, boşluk gibi bir sınıflamaya
  göre düzenlenir [W s. xviii].
- **Paragraf düzeni:** Paragrafın ilk cümlesi "şemsiye" iddiadır; ara yerlerde "bunun anlamı" özetleri ve yön
  işaretleri kullanılır [N]. Projede ek kural: son cümle bulguyu kurama bağlar.
- **Yer = önem:** Bir çalışmaya ayrılan yer, alandaki önemiyle orantılıdır [N].
- **Doğrudan alıntı yerine yorumlama (paraphrase):** Alıntı yalnız otorite desteği, eleştirilecek bir konum veya
  anlamı kaybolacak ifade için kullanılır [N].

## 3. Kuramla çalışma

- Her konu bir dayanak kurama bağlıdır (profil `[konu_ilkeleri]`); kuram plan konusunun `kuram` alanında yazılıdır
  ve koşuda `kosu.toml [kuram]` olarak bulunur.
- Kuramın temel kaynağı plan aşamasında Crossref'te doğrulanır. Raporda kuram **yalnız pakete giren kaynaklarla**
  anlatılır: temel kaynak tam metin/özet olarak pakette değilse kuram, onu kullanan çalışmaların aktarımıyla
  verilir ve temel kaynağa bulgu atfı yapılmaz (sıfır uydurma).
- Katkı türleri: kuramın öngörüsünü destekleyen kanıt, sınır koşulu (hangi bağlamda geçerli değil), genişletme
  (YZ bağlamının eklediği yeni yapı) veya rakip kuramların karşılaştırılması [W s. xix].
- Önermeler/çıkarımlar üç dayanaktan biriyle gerekçelendirilir: kuramsal açıklama ("neden"), önceki ampirik
  bulgu, uygulama deneyimi; en önemlisi "neden"dir [W s. xix].

## 4. Dil ve üslup

- Türkçe, açık, nesnel; **üçüncü şahıs**; kişiselleştirilmiş dil ve süs yok [Y s. 7].
- Yerleşik Türkçe terim tercih edilir; yabancı karşılık yalnız **ilk geçtiği yerde parantez içinde** verilir,
  sonra yalnız Türkçe terim kullanılır [Y s. 7].
- Yazım ve noktalama TDK Yazım Kılavuzu'na uyar [Y s. 7].
- **Zaman kipi:** Bilgi durumu ve kavramlar geniş zamanla ("…ile ilişkilidir"); alan genelindeki çalışma birikimi
  "…incelenmiştir/ele alınmıştır"; tekil çalışmanın yaptığı geçmiş zamanla ("Yazar (2024) … ölçtü / buldu")
  [W s. xviii; N].
- **Ton:** Yapıcı, hataya hoşgörülü; önceki çalışmaları küçümseyen dil yok, ama ortak bir yöntem hatası varsa
  açıkça belirtilir [W s. xviii]. Eleştiri ölçülü kurulur ("…sunmakla birlikte …ele almamaktadır") [N].
- Kanıtın gücüne uygun temkin: tek çalışmaya dayanan bulgu "göstermektedir" yerine "işaret etmektedir";
  "kesinlikle", "çığır açan", "ilk kez" gibi abartı yok [T: abartılı söylem yok].
- Literatürde boşluk iddiası dikkatli kurulur: "bu konuda çalışma yoktur" yerine "taranan kaynaklarda …
  incelenmemiştir" (taramanın sınırıyla bağlanır) [N].

## 5. Yapay zekâ kullanımı ve dürüstlük

- [T]'deki TÜBİTAK ÜYZ rehberi özetine göre literatür araştırması/özetleme ve dil iyileştirme **izinli**;
  taslak oluşturma ve veri yorumlama **kısıtlı** (nihai metin araştırmacının kendi analizini yansıtmalı);
  intihal, **sahte kaynak/veri üretme** ve kişisel veri paylaşımı **yasak**. ÜYZ kaynaklı künye hatası TÜBİTAK'ta
  iade nedenidir.
- Bu projenin karşılığı: sıfır uydurma, ayrı bağlamlı denetçi, künyenin Crossref'ten alınması. Bu raporlar
  öğrenme ve ön tarama içindir; tez veya makaleye aktarılan her cümle kullanıcı tarafından kaynağından
  doğrulanmalı ve kullanıcının kendi analiziyle yeniden yazılmalıdır.

## 6. Denetçi için kontrol listesi (denetim.md'ye ek)

1. Kuramsal çerçeve bölümü var mı; kuram yalnız paket kaynaklarıyla mı anlatılmış?
2. Bulgular alt başlıkları kuram yapılarına mı dayanıyor (kavram merkezli mi)?
3. Yazar merkezli ardışık özet paragrafı var mı?
4. Sonuç bölümü kurama katkıyı (destek / sınır / genişletme) açıkça söylüyor mu; yeni bilgi eklemiş mi?
5. Üslup: birinci tekil şahıs, abartı, kanıtı aşan kesinlik, yabancı terim tekrarı var mı?
