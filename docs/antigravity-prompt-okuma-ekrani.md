# Antigravity görev promptu — Rapor okuma ekranı UI/UX düzeltmeleri

> Aşağıdaki metni olduğu gibi Antigravity penceresine yapıştır.

---

**Rol:** Kıdemli UI/UX tasarımcısı ve ön yüz geliştiricisisin. Konu insan-bilgisayar etkileşimi ve okuma ergonomisi.

**Proje:** YBS Araştırma Paneli. Kod `src/ybs_panel/` altında. Değiştireceğin ana dosyalar:
- `styles.py` (CSS)
- `study.py` (okuma stüdyosu HTML'i)
- gerekirse `server.py` içindeki görünüm fonksiyonları

## Değişmez kurallar

1. **Betik yok.** CSP `default-src 'none'` kuralıyla JavaScript'i kapatıyor. Tüm etkileşim HTML ve CSS ile, ayrıca `<details>`, `:target`, `:has()`, bağlantı ve form öğeleriyle kurulmalı. Satır içi `<script>` veya `onclick` ekleme.
2. **Yalnız Python standart kütüphanesi.** Dış font, CDN ya da npm paketi kullanma.
3. **Panel motoru import etmez.** `raw/`, `reports/`, `wiki/`, `work/` ve `state/` klasörlerine yazma.
4. **Sıfır uydurma.** Ekranda yalnız rapordan ve kayıtlardan gelen veri gösterilir. Örnek veya sahte metin ekleme.
5. **Testler geçmeli.** İş bitince `.venv\Scripts\python -m unittest discover -s tests` çalıştır; 448 testin hepsi geçmeli. Bir test metni değişirse yalnız gerçekten değişen davranış için güncelle. Her düzeltme için yeni test ekle.
6. **Ekran doğrulaması.** Her maddeyi 1440×900, 1024×768 ve 390×844 boyutlarında, koyu ve açık modda ekran görüntüsüyle doğrula.

---

## A. Hatalar (önce bunları düzelt)

### A1. Bir bilgi kartı açılınca yanındaki kart da açılmış gibi görünüyor
- **Belirti:** "Bilgi kartları" ızgarasında bir kart açılınca aynı satırdaki komşu kart da aynı yüksekliğe uzuyor. Kart kapalı olduğu hâlde içi boş, açılmış bir kutu gibi görünüyor. Kullanıcı kartın açıldığını sanıyor.
- **Kök neden (ölçüldü):** `styles.py` içindeki `.cards-grid{display:grid; grid-template-columns:repeat(2,…)}` kuralı varsayılan `align-items: normal` ile çalışıyor. Bu, `stretch` gibi davranıyor; aynı satırdaki `details.flashcard` öğeleri en uzun kartın yüksekliğine geriliyor.
- **İstenen:**
  - `.cards-grid{align-items:start}` ekle. Böylece her kart yalnız kendi içeriği kadar uzar.
  - Açık kart görsel olarak ayrışmaya devam etsin (zümrüt kenarlık, "−" simgesi).
  - Açılan kart, komşusunu itip kaydırarak düzeni bozmasın. Gerekirse açık kart `grid-column:1/-1` ile tam genişliğe geçsin. İki seçeneği karşılaştır ve okunurluğu daha iyi olanı seç.
  - Aynı sorun **Kendini sına** ve **Kavram haritası** ızgaralarında da varsa onları da düzelt. Tüm açılır kart ızgaralarını tek bir ortak kurala bağla.

### A2. Bölüm bağlantısına tıklayınca başlık yapışkan çubuğun altında kalıyor
- **Belirti:** Rapordaki bölüm çipine tıklanınca (Kısa özet, Bulgular, Kanıt sınırları…) sayfa kayıyor ama bölüm başlığı görünmüyor. Kullanıcı yanlış yere geldiğini sanıyor.
- **Ölçüm (1440×900, 6. Gün raporu):**
  - `.jumpbar-wide` 89 px yüksekliğinde, `position:sticky; top:0`.
  - Hedef başlıkların `scroll-margin-top` değeri yalnız 24 px (`styles.py:23`: `[id]{scroll-margin-top:var(--s5)}`).
  - Bulgular, Kanıt sınırları, Bilgi kartları ve Kaynakça için atlamadan sonra başlığın üstü 16–24 px'te, çubuğun altı ise 89 px'te. **Dört başlık da çubuğun altında kaldı.**
  - Çubuk dar ekranda 3 satıra sarıyor ve yaklaşık 150 px oluyor; sorun orada büyüyor.
- **İstenen:**
  - Yapışkan çubuğun yüksekliğini tek bir CSS değişkeninde tut (ör. `--jump-h`). Hedeflerin kaydırma payını `scroll-margin-top: calc(var(--jump-h) + var(--s4))` olarak buna bağla.
  - Çubuğu **tek satıra** indir: yatay kaydırılabilir şerit kullan (`overflow-x:auto; flex-wrap:nowrap`), kenarlarda solma maskesi olsun. Böylece yükseklik sabit ve öngörülebilir kalır.
  - "Okumaya başla" düğmesinin hedefi (`#okuma-alani`), metin içi atıf hedefleri (`#ref-…`) ve kaynakça hedefleri de aynı kaydırma payını kullansın.
  - `html{scroll-behavior:smooth}` ekle; `prefers-reduced-motion: reduce` durumunda kapat.
  - Hedefe varıldığını göster: `:target` ile hedef başlıkta kısa bir vurgu animasyonu kullan (sol kenarda zümrüt çizgi ve açık arka plan, yaklaşık 1,5 sn). Hareket azaltma tercihinde animasyon olmasın, yalnız statik vurgu kalsın.
  - Her ana bölüm başlığının yanına küçük bir "↑ Bölümler" bağlantısı koy. Uzun bölümlerden çubuğa dönüş kolaylaşır.
  - **Kabul ölçütü:** Her çip için, atlamadan sonra başlığın üst kenarı çubuğun alt kenarının en az 8 px altında olmalı. Bunu 1440, 1024 ve 390 genişliklerde doğrula. Sunucu tarafında üretilen HTML için bir test yaz: tüm `.jumpbar a[href^="#"]` hedefleri sayfada var ve tekil olmalı.

### A3. Tekrar eden HTML kimlikleri
- **Ölçüm:** Aynı sayfada `cite-A39`, `cite-A08`, `cite-A30`, `cite-A109`, `cite-A84` gibi kimlikler birden çok kez kullanılıyor; `side-q` (yan menü arama kutusu) da iki kez var. Bu geçersiz HTML ve şu sonuçları doğuruyor:
  - Kaynakçadaki "metne dön" bağlantıları her zaman ilk atfa gidiyor.
  - Ekran okuyucular yanlış etiket okuyor.
- **İstenen:**
  - Atıf kimliklerini sıra numarasıyla tekilleştir: `cite-A39-1`, `cite-A39-2`…
  - Kaynakça kartında kaynağın metinde kaç kez geçtiğini göster ("Metinde 3 kez: ¹ ² ³"). Her numara ilgili atfa gitsin.
  - Mobil ve masaüstü arama formlarına ayrı kimlik ver (`side-q`, `top-q`).
  - Bir test yaz: rapor sayfasında yinelenen `id` olmamalı.

---

## B. Rapor başlığı ve araç çubuğu yeniden tasarımı (2. ekran görüntüsü)

Şu anki üst bölüm sırası şöyle:
1. Büyük başlık
2. Yoğun meta satırı ("6. Gün · 10 Aralık 2026 · Sürüm yayın-1 · ~16 dk okuma · 16 kaynak (4 tam metin) · Hakemli: 2 doğrulandı · 13 dolaylı · 15 bilgi kartı")
3. "Okumaya başla", Tümü/Özet/Tam rapor/Alıştırma, "Okudum", "Tekrar et" düğmeleri
4. Ayrı satırda "Rapor seçenekleri"
5. Üç satırlık bölüm çipleri

Okuma metni ancak ikinci ekranda başlıyor. Düğmelerin anlamı ve hiyerarşisi belirsiz.

Aşağıdaki HCI ilkelerine göre yeniden tasarla: tanıma hatırlamadan iyidir, aşamalı açılım, Fitts yasası, tutarlılık, görünür sistem durumu.

### B1. Meta satırını tarama dostu yap
- Meta bilgisini ikon ve etiketli küçük "bilgi çiplerine" böl: `⏱ 16 dk` · `📄 16 kaynak · 4 tam metin` · `✓ Hakemli 2 doğrulandı / 13 dolaylı` · `🃏 15 kart`. Simgeler dekoratif olsun (`aria-hidden`); metin her zaman görünsün.
- Gün, tarih ve sürüm başlığın üstünde küçük bir üst satır olsun ("6. GÜN · 10 ARALIK 2026 · YAYIN-1").
- Hakem durumu çipine dokununca `<details>` ile kısa bir açıklama açılsın: "dolaylı" ne demek? Hakem durumunu kullanıcı genellikle bilmiyor.

### B2. Görünüm seçicisini netleştir
- "Tümü / Özet / Tam rapor / Alıştırma" yerine okuma amacına göre adlandırılmış üç sekme kullan: **Hızlı bakış** (özet ve yalın anlatım), **Oku** (tam rapor), **Çalış** (kartlar, kendini sına, Feynman). "Tümü" seçeneğini kaldır veya "Rapor seçenekleri" altına "Hepsini tek sayfada göster" olarak taşı. Böylece 15.000 px'lik tek sayfa varsayılan olmaktan çıkar.
- Sekmeler gerçek bağlantılar olsun (`?gorunum=`) ve `aria-current="page"` taşısın. Seçili sekmenin altında kalın gösterge çizgisi olsun.
- Her sekmenin altında tek satırlık bir ipucu bulunsun ("~4 dk · özet ve sade anlatım").

### B3. Eylem hiyerarşisini düzelt
- Tek birincil eylem olsun. Kullanıcı raporu okumamışsa **Okumaya başla**, okuduysa **Kartlarla çalış**. Bağlama göre değişsin.
- "Okudum" ve "Tekrar et" düğmelerini tek bir **okuma durumu seçicisine** dönüştür: `○ Okunmadı / ✓ Okudum / ↻ Tekrar okuyacağım` (üç seçenekli segment).
  - **"Tekrar et" etiketi kart puanlamadaki "Tekrar et" ile çakışıyor.** Rapor düzeyindeki seçeneğin adını "Tekrar okuyacağım" yap.
- "Rapor seçenekleri" ayrı satıra düşmesin. Sağa hizalı bir "⋯ Seçenekler" düğmesi olsun. İçinde yazı boyutu, serif, satır genişliği, odak modu, Markdown indir ve eski sürümler yer alsın.
- Masaüstünde araç çubuğu tek satır, en fazla 56 px yüksekliğinde olsun. Mobilde birincil eylem tam genişlikte, diğerleri ikinci satırda dursun.

### B4. Okuma ilerlemesi ve konum farkındalığı (betiksiz)
- Başlık bloğunun altında bölüm sayısını gösteren bir "Bu raporda 7 bölüm" satırı ve bölümleri numaralı gösteren ince bir ilerleme şeridi olsun. Her bölümün tahmini okuma süresini sunucu tarafında kelime sayısından hesapla ("Bulgular · 6 dk").
- Masaüstünde (≥1150 px) sağ sütunda yapışkan ve numaralı bir **İçindekiler** listesi olsun. Hedef bölümde `:target` ile aktif madde vurgulansın. Yatay çip çubuğu yalnız dar ekranda kalsın; böylece iki ayrı gezinme aynı anda görünmez.
- **"Kaldığın yerden devam et":** Son açılan bölümü çerezde tut (sunucu tarafı; ör. `?bolum=bulgular` bağlantısıyla). Başlık bloğunda "Bulgular bölümünden devam et →" bağlantısı göster.

### B5. "Bugünkü çalışma" bandı
- Geçmiş bir gün açıkken üstte görünen "Bugünkü çalışma: …" bandı kafa karıştırıyor. Band, okunan raporun bugünkü olmadığını açıkça söylesin: "Şu an 6. Günü okuyorsun · Bugünün konusu: … →". Ayrıca bandı kapatılabilir yap (`<details>` veya çerez).

---

## C. Okuma alanı (5. ekran görüntüsü)

### C1. Atıf çipleri
- `[A109, özet]` ve `[A30, s. 2–3]` çipleri, hemen önündeki APA atfını tekrarlıyor ve satır ritmini bozuyor.
- Çip yerine APA atfının kendisini bağlantıya çevir: "(Wiemer et al., 2019, PDF s. 2–3)". Ardına yalnız küçük bir üst simge koy (`↗` ya da kaynak numarası).
- Erişim düzeyi (tam metin / özet) üst simgenin rengiyle ve `title` ile verilsin. Tam metin zümrüt olsun, özet nötr ve kesik alt çizgili olsun. Bilgi yalnız renkle verilmesin, `title` ve ekran okuyucu metni de taşısın.
- Odak modunda simgeler tamamen gizlensin.

### C2. Atıf önizlemesi (betiksiz)
- Atfa tıklanınca sayfanın sonuna atlamak yerine, kaynakça sütunundaki ilgili kart `:target` ile vurgulansın ve açılsın (`details` + `:target` veya `:has(:target)`). Kartta "← Okuduğum yere dön" bağlantısı olsun ve tekil atıf kimliğine (A3) dönsün.

### C3. Okuma tipografisi
- Gövde metni için satır uzunluğu 60–75 karakter, satır aralığı 1,6–1,75 olsun. Paragraflar arası boşluk satır aralığının yaklaşık 0,75 katı olsun.
- H2 ve H3 başlıkları arasında net bir ölçek farkı olsun. Bölüm başlığının üstünde ince ayırıcı ve bölüm numarası bulunsun ("03 · Bulgular").
- "Kanıt sınırları" ve "Ayrışan bulgular" bölümleri görsel olarak ayrışsın: kehribar sol kenarlık ve ikon. Akademik okur bu bölümleri ararken hemen tanısın.

---

## D. Bilgi kartları ve alıştırma

### D1. Kart başlıkları çok uzun
- Kart başlığı şu an tüm yazar listesini içeriyor: "Balt, E., Salmi, S., Bhulai, S., … (2025) bu konuya ne katkı sunuyor?".
- Kart başlığında kısa atıf kullan ("Balt vd. (2025) bu konuya ne katkı sunuyor?"). Tam künye açılan kısmın altında küçük yazıyla yer alsın.

### D2. Kart durumu görünür olsun
- Kapalı kartta, kartın tekrar durumunu gösteren küçük bir rozet olsun: Yeni / Bugün tekrar / ✓ 12 gün sonra. Veri `KARTLAR` kayıtlarından gelir; sunucu zaten `sonraki` ve `aralik` alanlarını tutuyor.
- Açma simgesi (+/−) tüm açılır öğelerde aynı olsun: bilgi kartı, kendini sına, kavram haritası, kaynakça.

### D3. Tek kart modu
- Tek kart modunda klavye kısayolları tanımla (`accesskey`): Yanıtı göster, Tekrar, Zor, Biliyorum, Sonraki. Kısayolları düğme üzerinde küçük `kbd` etiketiyle göster.

---

## E. Erişilebilirlik ve tutarlılık kontrol listesi

- Tüm etkileşimli öğeler en az 44×44 px olsun. Çipler ve sekmeler dahil.
- Kontrast WCAG AA olsun: gövde metni ve küçük çip yazısı en az 4,5:1, büyük başlık en az 3:1. Bunu 3 palet × 2 mod için ölç ve sonuçları bir tabloyla raporla.
- `:focus-visible` halkası, yapışkan çubuğun altında kalmasın (`scroll-padding-top`).
- Başlık sırası H1 → H2 → H3 atlamasız olsun. Sayfada tek H1 bulunsun.
- `prefers-reduced-motion` desteği tüm yeni animasyonlarda olsun.

---

## Teslim

1. Değişiklik özeti: her madde için hangi dosya ve satırların değiştiği.
2. Önce/sonra ekran görüntüleri: 1440×900 ve 390×844, koyu ve açık mod. Özellikle A1 (komşu kart), A2 (bölüme atlama) ve B (başlık bloğu) için.
3. Yeni testler ve tüm test takımının çıktısı (`Ran N tests … OK`).
4. Bu metindeki herhangi bir öneriyi uygulamadıysan nedenini yaz. Betik gerektiren bir fikirse betiksiz alternatifini öner.

**Öncelik sırası:** A1 → A2 → A3 → B2/B3 → C1/C2 → B1/B4 → D → B5 → E.
