# YBS Araştırma Paneli — Full-stack ve UI/UX Değerlendirmesi

**Tarih:** 11 Aralık 2026 · **İncelenen sürüm:** commit `efea86f` (panel sürümü 5) · **Değerlendiren:** Claude Code

## Kapsam ve yöntem

- **Kod:** `src/ybs_panel/` (server.py 2089 satır, study.py 1126, styles.py 670, notestore, archive, sources), `scripts/panel_app.pyw`, `scripts/masaustu_kisayol.ps1`.
- **Çalışan panel:** `http://127.0.0.1:8765`, 1440×900 masaüstü ve 375×812 mobil görünüm; Bugün, Alıştırma, Kaynaklar, Defter, Arşiv ekranları; açık/koyu mod.
- **Testler:** `python -m unittest discover -s tests` → **431 test, hepsi geçti** (21 sn). Çıktıda 2 adet `ResourceWarning` var.
- **Ölçümler:** Bugün sayfası 173 KB HTML, ~1.500 DOM düğümü, 40 `<details>`, 291 bağlantı, ~14.850 px uzunluk, yanıt ~0,3 sn.

## Genel karar

Panel sağlam bir temele oturuyor: yalnız standart kütüphane, betiksiz CSP, CSRF + Origin + Host denetimi, atomik yazma, revizyon çakışma denetimi, salt okunur SQLite ve 431 geçen test. Önceki UI/UX notundaki (`PANEL-UI-UX-DEGERLENDIRMESI.md`) önerilerin çoğu uygulanmış.

Ana sorunlar şunlar: (1) **açık tema, varsayılan palette çalışmıyor**, (2) **GET isteklerinde Host denetimi yok**, (3) 646 adaylık kaynak listesi **tek sayfada 479 KB** olarak geliyor ve (4) `server.py` dosyası 2.000 satırı aşan tek bir dosya hâline geldi. Masaüstünde rapor hâlâ ikinci ekrandan başlıyor.

| Alan | Puan (5 üzerinden) | Kısa gerekçe |
|---|---|---|
| Güvenlik | 4 | POST tarafı örnek düzeyde. GET'te DNS yeniden bağlama açığı var. |
| Kod mimarisi | 2,5 | Tek dosyada HTML, yönlendirme ve iş mantığı birlikte. Fonksiyon imzaları çok uzun. |
| Test | 4 | Kapsam geniş. Tema/CSS ve performans testi yok. |
| Performans | 3 | Küçük veride hızlı. Sayfalama ve önbellek yok. |
| Görsel tasarım | 4 | Palet ve tipografi tutarlı. Açık mod hatası ve rozet yoğunluğu puanı düşürüyor. |
| Bilgi mimarisi / akış | 3 | Mobilde iyi. Masaüstü ilk ekranı hâlâ durum kartına ayrılmış. |
| Erişilebilirlik | 4 | Atlama bağlantısı, `focus-visible`, `aria-current` ve azaltılmış hareket desteği var. Başlık tekrarları var. |

---

## 1. Kritik ve yüksek öncelikli hatalar

### 1.1 Açık tema varsayılan palette çalışmıyor (Yüksek · doğrulandı)
- **Belirti:** İşletim sistemi koyu moddayken, "Görünüm modu → Açık" seçilse de *Gece & Zümrüt* paletinde sayfa koyu kalıyor. `<html data-theme='acik'>` özniteliği doğru basılıyor.
- **Neden:** `styles.py:17` satırındaki `@media (prefers-color-scheme:dark){:root{…}}` bloğu `data-theme` değerini dikkate almıyor. Diğer paletlerin bloğu (`styles.py:632`) `html:not([data-theme="acik"])` ile korunmuş, ama bu blok korunmamış.
- **Düzeltme:** Satır 17'deki seçiciyi `:root:not([data-theme="acik"])` yap. Ardından her palet × mod birleşimini (3 × 3) ekran görüntüsüyle doğrula.

### 1.2 GET isteklerinde Host denetimi yok (Yüksek · güvenlik · doğrulandı)
- `_check_post` yalnız POST isteklerinde Host başlığını denetliyor. `Host: evil.example:8765` başlığıyla `GET /w/` isteği **200** döndü.
- **Risk:** DNS yeniden bağlama saldırısıyla, kötü niyetli bir web sayfası tarayıcı üzerinden `work/`, `plans/` ve `reports/` dosyalarını, ayrıca not içeren sayfaları okuyabilir. Veri yerel ve akademik olsa da kişisel notlar da açığa çıkıyor.
- **Düzeltme:** `do_GET` başında `Host not in self._allowed_hosts()` ise 421 veya 403 dön. Bunu testle sabitle.

### 1.3 Kaynak listesinde sayfalama yok (Yüksek · performans)
- `/kaynaklar/7?g=tumu` isteği 646 adayı **tek sayfada, 479 KB** olarak döndürüyor. Koşu sayısı arttıkça bu sayfa ağırlaşacak; mobilde kaydırma ve bellek sorun olur.
- **Düzeltme:** 50'lik sayfalama ekle (`?s=2`). Toplam sayıyı ve "önceki/sonraki" bağlantılarını göster. Filtre durumu zaten URL'de taşındığı için kolay eklenir.

### 1.4 Var olmayan rapor için 200 dönülüyor (Orta)
- `/rapor/yok` isteği **200** ve "Rapor okuyucu" sayfasını döndürüyor. Doğrusu 404 olmalı. Bu, yer imlerinde ve testlerde yanlış sinyal veriyor.

### 1.5 Beklenmeyen istisnalar kullanıcıya boş yanıt olarak dönüyor (Orta)
- `do_GET` yalnız `StoreError` yakalıyor. Örneğin `/kartlar/indir/<id>` içinde rapor dosyası okunamazsa (`OSError`), ya da bozuk JSON veya `None` gelirse, bağlantı yarıda kesiliyor ve tarayıcı boş sayfa gösteriyor.
- **Düzeltme:** `do_GET` ve `do_POST` için genel bir `try/except Exception` ekle. Bu blok 500 sayfası çizsin, ayrıntıyı `logs/panel.log` dosyasına yazsın. `log_message` şu an tamamen susturulmuş durumda; masaüstü başlatıcıda stdout/stderr de `DEVNULL`'a gidiyor, yani **hata izi hiçbir yerde kalmıyor**.

### 1.6 Aralıklı tekrar mantığında tutarsızlıklar (Orta)
- `notestore.due_cards_count`: "tekrar" puanı verilen kart, `sonraki` tarihi yarın olsa bile **bugün de "bekliyor"** sayılıyor. Kart puanlandıktan sonra sayaç düşmüyor.
- "bildim" kartı 7 gün sonra hem "pekiştirildi" hem "tekrar bekliyor" sayılıyor.
- Aralıklar sabit (1 / 3 / 7 gün). Başarılı tekrarlarda aralık uzamıyor, yani bu gerçek bir aralıklı tekrar değil.
- Tüm puanlar tek bir `KARTLAR.json` dosyasında, `metin` alanının içinde JSON metni olarak tutuluyor. Bu alan `MAX_NOTE` = 20.000 karakterle sınırlı. Kart başına yaklaşık 80 karakterle, **~250 karttan sonra puan kaydı hata vermeye başlar.**
- **Düzeltme:** Puanları ayrı bir yapıda (`kartlar` sözlüğü) tut ve onu sınırla. Basit bir SM-2 uygula: `aralık × kolaylık` hesabı ve `tekrar_sayisi` alanı. "Bekliyor" sayımı yalnız `sonraki <= bugün` koşuluna baksın.

### 1.7 Sahiplik kuralı belgelerle uyumsuz (Orta · süreç)
- AGENTS.md, `panel_notlari/` için "kişisel makale notu; koşu + aday kimliğiyle" diyor. Oysa panel artık aynı klasöre `OZET`, `DURUM` ve `KARTLAR` kayıtlarını da yazıyor. Kural tablosu ve `server.py` docstring'i ("Yazma: yalnız…") bu yeni yazma türlerini anlatmıyor.
- **Düzeltme:** AGENTS.md tablosunu ve docstring'i güncelle. Bu iş Claude Code / Codex tarafında yapılmalı.

---

## 2. Masaüstü başlatıcı (`panel_app.pyw`)

| Bulgu | Etki | Öneri |
|---|---|---|
| Docstring, pencere kapanınca sunucunun "temizce sonlandırılır" dediğini söylüyor. Kod ise sunucuyu bilerek arka planda bırakıyor. | Görünmez bir `pythonw` süreci sonsuza kadar açık kalıyor. Kullanıcı bunu Görev Yöneticisi dışında kapatamıyor. | Docstring'i düzelt. Panele "Paneli kapat" eylemi (CSRF'li POST) veya boşta kalınca kendini kapatma (ör. 2 saat istek gelmezse) ekle. |
| Sunucu çıktısı `DEVNULL`'a gidiyor. | Açılış hatası "yanıt vermedi" diye genel bir mesaj olarak kalıyor. | stderr'i `logs/panel-baslatici.log` dosyasına yönlendir. Hata kutusunda bu dosyanın yolunu göster. |
| `panel_endpoint`, ayar dosyasındaki `host` değerini denetlemiyor. | Yerel olmayan bir host yazılırsa sunucu açılmıyor, kullanıcı yalnız "yanıt vermedi" görüyor. | Sunucudaki `is_loopback` denetimini burada da uygula, anlamlı bir mesaj ver. |
| 6 saniyelik bekleme süresi. | Soğuk açılışta veya antivirüs taramasında yetmeyebilir. | 15 saniyeye çıkar ve bir açılış penceresi göster. |
| Ayar okuma mantığı sunucudan kopyalanmış. | İki yer ayrı ayrı bakım istiyor. | `ybs_panel.config` gibi ortak küçük bir modüle taşı. |

---

## 3. Kod mimarisi ve bakım

1. **`server.py` (2089 satır) bölünmeli.** Önerilen yapı: `routes.py` (URL → görünüm tablosu), `views/` (bugun, kaynaklar, plan, arsiv, defter, okuyucu), `ui.py` (layout, badge, form parçaları), `cookies.py` (tercihler).
2. **Yönlendirme zinciri.** `do_GET` ve `do_POST` uzun `if / re.fullmatch` zincirlerinden oluşuyor. Bunu `[(desen, metot, işleyici)]` tablosuna çevirmek hem okunurluğu hem test edilebilirliği artırır.
3. **Görünüm imzaları çok uzun.** `view_today(..., gorunum, kart, odak, kart_gorunum, kart_no, tur_bitti)` gibi imzalar var. Bunların yerine tek bir `ViewState` dataclass'ı kullan; çerez ve sorgu ayrıştırması tek yerde olsun.
4. **HTML'in f-string ile üretilmesi.** Kaçışlama disiplini iyi (`esc`), ama 2.000 satırlık f-string HTML'de hata yapmak kolay. `string.Template` tabanlı küçük parça şablonları veya bileşen fonksiyonları (`card()`, `pill()`, `btn()`) tutarlılığı artırır.
5. **CSS Python dizesi içinde (66 KB).** Bu CSS her sayfaya satır içi gömülüyor ve `Cache-Control: no-store` yüzünden her istekte yeniden iniyor. `/static/panel.css` adresine taşı ve uzun önbellekle sun (sürüm parametresiyle, ör. `?v=5`). CSP içinde `style-src 'self'` kullanılabilir; `'unsafe-inline'` kaldırılabilir. Böylece CSS dosyası düzenleyicide renk desteğiyle düzenlenebilir.
6. **Her istekte tekrarlanan işler.** `layout()` her sayfada `due_cards_total()` çağırıyor: tüm koşuların KARTLAR dosyalarını okuyor. `do_GET` her istekte `planstore.ensure_initial()` çağırıyor. Ayrıca `st.archive()` ve `st.runs()` aynı istek içinde birden çok kez çağrılıyor. İstek ömrü boyunca geçerli bir önbellek (`functools.cached_property` + istek başına `Store`) bunları tek okumaya indirir.
7. **HEAD desteği yok.** `curl -I` isteği 501 döndürüyor. `do_HEAD` eklemek küçük ama doğru bir iş.
8. **Test uyarıları.** 2 `ResourceWarning` görünüyor. Kapatılmamış dosya veya soket var; bu ileride Windows'ta dosya kilidine yol açabilir.
9. **Eksik test türleri.** Tema/palet birleşimleri için HTML öznitelik ve CSS seçici testi (1.1 bu testle yakalanırdı), GET Host testi, 404 testleri, büyük liste performans testi.

---

## 4. UI/UX değerlendirmesi

### 4.1 Önceki nottan uygulananlar ✔
- Mobilde **Rapor seç** kontrolü ve önceki güne geçiş (← 6. Gün).
- **Kaldığın yerden devam et** kartı (`ybs_son_okuma` çerezi).
- **Özet / Tam rapor / Alıştırma** görünüm ayrımı, odak modu, yazı boyutu, satır genişliği ve satır aralığı ayarları.
- Tek kartlık alıştırma görünümü, boş defterden "Son raporu okumaya başla" bağlantısı.

### 4.2 Hâlâ açık olan sorunlar

| # | Öncelik | Sorun | Öneri |
|---|---|---|---|
| U1 | Yüksek | **Masaüstünde rapor ikinci ekrandan başlıyor.** 1440×900 görünümde ilk ekranı ilerleme satırı, gün şeridi ve büyük durum kartı (10 aşama çubuğu, "Raporu oku", "Kayıt ayrıntıları") kaplıyor. Rapor başlığı ancak ekranın altında görünüyor. | Koşu tamamlandıysa durum kartını tek satırlık bilgi şeridine indir ("✓ Yayımlandı · 15 kaynak · ~15 dk"). Rapor başlığı ve özet ilk ekranda görünsün. |
| U2 | Yüksek | **Rapor başlığı iki kez yazılıyor.** Durum kartındaki H2 ile rapor H1/H2'si aynı metin. Ekran okuyucuda da iki kez okunuyor. | Durum kartında başlığı kaldır veya küçük etiket yap. |
| U3 | Orta | **Atıf çipleri metni bölüyor.** `[A195, s. 7]` gibi yeşil çipler "(Balt et al., 2025, PDF s. 7)" atfının hemen arkasından geliyor. Bilgi iki kez veriliyor ve satır ritmi bozuluyor. | Çipi atfın kendisine bağlantı olarak göm, ya da yalnız simge (↗) göster. Odak modunda çipleri gizle. |
| U4 | Orta | **Kaynakça sütunu yoğun.** 15 kart; her kartta etiket, yazar, erişim rozeti, hakem rozeti ve + düğmesi var. Görsel ağırlık metinle yarışıyor. | Kapalı hâlde tek satır göster ("Balt vd. 2025 · Tam metin"). Rozetleri açılan ayrıntıya taşı. |
| U5 | Orta | **Gün şeridi masaüstünde yatay kaydırma çubuğuyla geliyor.** Tarayıcı kaydırma çubuğu görünür ve sonraki gün kartı kesiliyor. | Son 5 günü sabit ızgarada göster, kalanları "Tüm günler →" bağlantısıyla aç. |
| U6 | Orta | **Bugün sayfası çok uzun** (~14.850 px, 40 açılır öğe). Okuma ile alıştırma aynı sayfaya yükleniyor. | Varsayılan görünüm "Özet" olsun. Tam rapor ve alıştırma ayrı sekmelerde yüklensin; sayfa ağırlığı yarıdan fazla düşer. |
| U7 | Düşük | Kaynaklar listesinde "Tam metin, PDF doğrulanamadı" turuncu rozeti, onaylı kaynakların çoğunda görünüyor ve uyarı rengini sıradanlaştırıyor. | Uyarı rengini gerçek eylem gerektiren durumlara ayır. Bu durumu nötr bir metinle göster. |
| U8 | Düşük | Kenar çubuğunun altındaki palet ve mod seçicileri her sayfada yer kaplıyor. | Bunları "Görünüm ayarları" adlı tek bir açılır öğeye topla. |
| U9 | Düşük | Tema ve yazı ayarları GET bağlantılarıyla değişiyor. Başka bir site kullanıcının temasını değiştirebilir. | Etki zararsız; yine de tercih değişikliklerini küçük POST formlarına çevirmek daha doğru olur. |

### 4.3 Erişilebilirlik
- **İyi:** `lang='tr'`, içeriğe geçiş bağlantısı, `:focus-visible`, `aria-current`, `role=status/alert`, `prefers-reduced-motion`, 44 px dokunma hedefi değişkeni, adsız düğme yok.
- **Eksik:** Başlık tekrarı (U2). Etkin olmayan 3 paletin kontrast oranları ölçülmedi; özellikle zümrüt-üstü-koyu metin ve küçük rozet yazıları için WCAG AA (4,5:1) kontrolü yapılmalı. Gün şeridi kartlarında "Hazır" durumu yalnız renkle değil, metinle de ayrışıyor; bu iyi.

---

## 5. Yenilik ve geliştirme önerileri

Projenin kuralları gözetilerek (sıfır uydurma, betiksiz CSP, ücretli API yok) önerildi:

1. **Kişisel ilerleme paneli.** Haftalık okunan gün, yazılan Feynman özeti, kart başarı oranı. Sunucu tarafında SVG ile çizilir, betik gerektirmez.
2. **Kavramlar arası bağ.** Wiki'deki kavramları raporlar arasında bağla ("Bu kavram 3 raporda geçti"). Okuyucuda kavrama tıklanınca diğer raporlardaki kanıtlar listelensin.
3. **Arşivde tam metin arama dizini.** Arama şu an her istekte dosyaları tarıyor. SQLite FTS5 ile panel tarafında ayrı bir **salt okunur türev dizin** kurulabilir (`state/` dışında, ör. `panel_notlari/.index`). Rapor sayısı büyüdükçe gerekecek.
4. **Kaynak karşılaştırma görünümü.** Seçilen 2–3 makaleyi yöntem / örneklem / bulgu sütunlarıyla yan yana göster. Yalnız `kaynak_inceleme` verisinden beslenmeli, alan yoksa "belirtilmemiş" yazmalı.
5. **Anki dışa aktarımı.** Mevcut TSV aktarımına Anki'nin içe aktarabildiği başlık satırını ve etiketleri ekle (`#separator:tab`, `#tags column`).
6. **Yazdırma ve PDF görünümü.** `@media print` bloğu var. "Raporu PDF olarak kaydet" eylemi ve APA kaynakçalı temiz bir baskı şablonu eklenebilir.
7. **Klavye kısayolları (betiksiz).** `accesskey` ile "Sonraki kart", "Yanıtı göster" ve "Bildim / Zor / Tekrar" kısayolları tanımlanabilir.
8. **Panel sağlık sayfası.** `/durum` sayfası: sürüm, açılış zamanı, veritabanı erişimi, son hata günlüğü satırları, açık koşu. Başlatıcıyla birlikte hata ayıklamayı çok kolaylaştırır.
9. **Durum bildirimi.** Masaüstü başlatıcıda tepsi simgesi; bekleyen insan onayı veya bugünün tekrar kartı sayısı burada görünebilir. Bu iş sonraki faza bırakılmalı.

---

## 6. Önerilen yol haritası

| Sprint | İş | Kim |
|---|---|---|
| 1 (hemen) | 1.1 açık tema, 1.2 GET Host, 1.4 404, 1.5 hata günlüğü ve 500 sayfası, başlatıcı docstring ve log düzeltmesi | 1.1 → Antigravity (CSS). Diğerleri → Claude Code. |
| 2 | 1.3 sayfalama, 1.6 aralıklı tekrar düzeltmesi, 1.7 AGENTS.md güncellemesi, istek önbelleği | Claude Code (backend) + Antigravity (sayfalama arayüzü) |
| 3 | U1–U6 ilk ekran ve okuma akışı düzenlemesi | Antigravity |
| 4 | `server.py` bölünmesi, CSS'in statik dosyaya taşınması, tema testleri | Claude Code ile Antigravity eşgüdümlü (aynı dosyalara dokunuyorlar) |
| 5+ | Bölüm 5'teki yenilikler | Önce plan (Codex) |

---

## Ek A — Antigravity için görev promptu (yalnız arayüz)

> YBS Araştırma Paneli'nde (`src/ybs_panel/`, yalnız standart kütüphane, betiksiz CSP) şu arayüz düzeltmelerini yap:
> 1. `styles.py:17` satırındaki `@media (prefers-color-scheme:dark){:root{…}}` seçicisini `:root:not([data-theme="acik"])` yap. Sistem koyu moddayken "Açık" mod Gece & Zümrüt paletinde de açık görünmeli. 3 palet × 3 modun hepsini ekran görüntüsüyle doğrula.
> 2. Bugün ekranında koşu tamamlandıysa büyük durum kartını tek satırlık bilgi şeridine indir. Rapor başlığı ve kısa özet 1440×900 ilk ekranda görünsün. Durum kartındaki tekrar eden başlığı kaldır.
> 3. Metin içi atıf çiplerini (`[A195, s. 7]`) sadeleştir: atfın kendisine bağlantı ya da küçük simge olsun. Odak modunda gizlensin.
> 4. Kaynakça sütununda kapalı kartı tek satıra indir (yazar-yıl · erişim düzeyi). Rozetleri açılan ayrıntıya taşı.
> 5. Masaüstü gün şeridini yatay kaydırma yerine son 5 günlük ızgara + "Tüm günler" bağlantısı yap.
> 6. Kenar çubuğundaki palet ve mod seçicilerini tek bir "Görünüm ayarları" açılır öğesine topla.
> Kurallar: Betik ekleme, motor kodunu import etme, `raw/` `reports/` `wiki/` `work/` klasörlerine yazma. Mevcut 431 test geçmeye devam etmeli.

## Ek B — Claude Code için backend işleri (özet)

- `do_GET` başına Host denetimi ekle ve testini yaz.
- Genel istisna yakalayıcı, 500 sayfası ve `logs/panel.log` ekle.
- `/rapor/<yok>` için 404 dön. `do_HEAD` ekle.
- Kaynak listesine 50'lik sayfalama ekle (yalnız veri ve URL katmanı; görsel tarafı Antigravity'de).
- `KARTLAR` yapısını sınırla ve SM-2'ye geçir; "bekliyor" sayımını düzelt.
- Başlatıcı: docstring, stderr günlüğü, loopback denetimi, 15 saniyelik bekleme.
- AGENTS.md'de `panel_notlari/` satırını OZET, DURUM ve KARTLAR kayıtlarını kapsayacak şekilde güncelle.
