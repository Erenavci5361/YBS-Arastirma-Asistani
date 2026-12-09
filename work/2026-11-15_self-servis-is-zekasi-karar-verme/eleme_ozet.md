## v2 özeti (eleyici notu, 2026-11-15; sentez değildir)

**Neden önce yalnız 30 kayıt?** v1'de `sorgular.toml` içinde `max_aday = 30` vardı (ilk talimattaki "en fazla 30 aday"
sınırı). Birleştirilmiş kayıtlar sorgu sırasına göre sıra-sıra (round-robin) dizildi ve ilk 30'u alındı; kalan 83 kayıt
elenmeden dışarıda kaldı. Ayrıca her OpenAlex sorgusu yalnız ilk 25 sonucu getirmişti (Q01–Q05 toplamları 33/75/59/38/123),
yani 113 de eksikti. v2'de: (1) 113 kaydın tamamı ağ çağrısı yapılmadan değerlendirildi (`uygunluk.json`); (2) eksik
kapsam yalnız SSBI'ye özgü Q01–Q04'ün kalan sonuçları ve 3 Türkçe/Türkiye varyasyon sorgusuyla (Q11–Q13) tamamlandı → 211 kayıt.
Genel BI sorgusu (Q05) genişletilmedi (yalnız bağlam).

**Önerilen set (18 Dahil; kota değildir, rolüne göre):**
- Çekirdek SSBI (6): A40, A42, A43, A55, A91, A108 — hepsi v1'in 30'unun dışındaydı.
- Destekleyici SSBI (5): A11, A46 (derleme), A63, A81, A156 (kuramsal model).
- Tanım/kuram (3): A07 (2013, temel kaynak), A24 (taksonomi), A163 (SSBI tanımı).
- Yalnız bağlam, genel BI (4): A05, A12, A25, A49 — bulguları SSBI'ye özgü bulgu olarak kullanılmamalı.

**İnsana Sor, öncelik 1 (5):** A14, A21, A34 (SSBI, yüksek uygunluk), A18, A85 (genel BI, yüksek uygunluk). A14/A18/A85'te
derginin hakem politikası okunamadı veya bulunamadı; A21 (NOKOBIT) ve A34 (ECIS 2026) konferans bildirisi — kapsam kararı sizde.
Öncelik 2: 21 kayıt (çoğu AIS konferans bildirisi veya yalnız derginin kendi hakem beyanı olan dergiler). Öncelik 3: 18 kayıt
(özeti yok/geçersiz; yalnız başlıkla kesin karar verilmedi).

**Kanıt sınırları (bu taramanın sınırı; araştırma boşluğu iddiası değildir):**
- SSBI'ye özgü **karar hızı** kanıtı Dahil sette yalnız A91'de (tek şirkette eylem araştırması, algılanan hız). **Karar
  kalitesi** için SSBI'ye özgü yalnız A91 ve A156 (kuramsal model). Hız/kalite kanıtının geri kalanı genel BI'dan (A05, A12,
  A25, A49): bağlam olarak kullanılabilir, SSBI'ye genellenemez. A14 ve A21 (öncelik 1) bu boşluğu kısmen doldurabilir.
- **Veri okuryazarlığı ve yönetişim** SSBI çalışmalarında iyi temsil ediliyor (A40, A42, A43, A91, A108); ancak bunları
  karar sonuçları üzerinde **düzenleyici değişken olarak ölçen** hakemli ampirik SSBI çalışması yok. A85 (genel BI, dijital
  okuryazarlık düzenleyici) hakem dayanağı belirsiz.
- **Erişim:** Dahil 18'den 4'ünün yasal tam metni doğrulandı (A24, A81: depoda gönderilmiş sürüm; A25: yayıncı PDF'i;
  A63: yayıncı PDF'i). Diğerleri yalnız özet; T&F, SAGE, IGI ve Elsevier sayfaları otomatik isteğe 403/429 verdi (aşılmadı).
  A91'in açık sürümü SSRN ön baskısı. Ön baskı/gönderilmiş sürümden sayfa ve ifade atfı yapılmamalı.
- **Hakem:** "dogrulandi" yalnız derginin kendi politika sayfası okunabildiğinde verildi ve dergi düzeyindedir. T&F
  dergilerinde Crossref'e yatırılmış yayıncı beyanı ve geliş/kabul tarihleri var (makale izi), fakat politika sayfası 403
  verdiği için durum "dolaylı". Hiçbir kaynak için makaleye özgü hakem raporu görülmedi.
- **Türkçe arama:** Q06 (4 Türkçe SSBI ifadesi) 0 sonuç; varyasyonlar (Q11: "self servis/öz hizmet/kendi kendine" +
  "iş zekası/zekâsı/analitik", Q12, Q13: Türkiye adresli yazarlar) 39 kayıt getirdi, yalnız A115 ilgili (genel BI, TR).
  Muhtemel nedenler (doğrulanmadı): tırnaklı ifade araması Türkçe çekim eklerini (ör. "zekâsının") eşlemeyebilir (â/a farkı sorun değil; OpenAlex aksan duyarsız); DergiPark
  makalelerinin önemli kısmında OpenAlex'te özet yok veya yalnız İngilizce özet var; kavram Türkçe metinlerde çoğunlukla
  İngilizce terimle geçiyor. **DergiPark ve TR Dizin doğrudan sorgulanmadı** (bu aşamada bağlayıcı yok). Sonuç yalnız bu
  taramanın sınırıdır; Türkçe SSBI literatürü hakkında yokluk iddiası değildir. Elle arama önerisi: dergipark.org.tr ve
  trdizin.gov.tr arama arayüzlerinde "self servis iş zekası", "self-service BI", "Power BI karar" ifadeleri.
- **Kaynak dizini değişkenliği:** OpenAlex aynı gün içinde Q02'yi 75→73, Q04'ü 38→37 sonuç olarak döndürdü; düşen A68 ve
  A98 önceki ham yanıttan korunuyor.
- **Şüpheli kayıtlar:** A154 ve A157 (IJRASET 2021) A100'ün özetini birebir taşıyor; A189 ve A192 aynı başlık/özetle iki
  dergide. Birleştirilmedi; ilgisiz oldukları için Hariç. A35'in "özeti" dergi anahtar kelime listesi.

**OpenAlex maliyeti:** Resmi belgeye göre (help.openalex.org, "Example costs" ve "Authentication", 2026-11-15 okundu) veri
ücretsiz; API kullanımı dolar cinsinden ölçülür ve anahtarsız kullanımda IP başına günlük **0,10 $ ücretsiz bütçeden** düşülür;
bütçe aşılırsa istek reddedilir (429), ücretlendirilmez. Bu proje anahtar, hesap veya ödeme yöntemi kullanmıyor: 0,010 $ gerçek
ödeme değil, ücretsiz kotadan düşülen kullanım değeridir. v2: 7 arama × 0,001 $ = 0,007 $; 35 tekil kayıt sorgusu ücretsiz
(belgede "Get single entity: Free"; yanıtta maliyet alanı yok). Günün kalan ücretsiz bütçesi son yanıtta 0,076 $.
Crossref ve DOAJ ücretsiz genel uç noktalar. Ücretli çağrı yapılmadı.
