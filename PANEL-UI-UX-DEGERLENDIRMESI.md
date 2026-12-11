# YBS Araştırma Paneli UI/UX Değerlendirmesi

Panelin renk kimliği oturmuş. Öncelik ekran hiyerarşisini iyileştirmek ve bir rapor açıldığında kullanıcının nereye bakacağını, neye dokunacağını ve okuduğu yere nasıl döneceğini netleştirmek. İlk tasarım turu Bugün ekranına, rapor okuma ekranına ve mobil kaynak geçişine odaklanmalı.

## Düzenlenmesi gerekenler

| Öncelik | Eksik | Tasarım değişikliği |
|---|---|---|
| 1 · Yüksek | **Birincil eylem bağlama uymuyor.** Geçmiş rapor seçildiğinde de “Konu planını aç” en baskın düğme. | Seçili raporun başlığını ve **Okumaya başla** düğmesini ilk ekrana al. Bugünün durumunu küçük bir bilgi satırında göster. |
| 2 · Yüksek | **Üst bölüm çok kalabalık.** Tarih, gün şeridi, durum kartı, sürümler, metrikler ve bölüm rozetleri metinden önce geliyor. | Başlık altında tek bir bilgi satırı kullan. İndirme ve eski sürümleri **Rapor seçenekleri** menüsünde topla. Özetin ilk paragrafını ilk ekranda görünür kıl. |
| 3 · Yüksek | **Mobil atıf geçişi okuma akışını kesiyor.** Kaynağa dokunmak sayfanın sonuna götürüyor. Denenen atıfta sabit üst menü kartın üstünü kapattı. | Kaynak başlığının görünür kalacağı kaydırma hizasını düzelt. Kartta **Okuduğum yere dön** eylemi sun. |
| 4 · Yüksek | **Mobil gün şeridinde seçili raporun adı kesiliyor.** 390 px görünümde seçili kartın bir bölümü ekran dışında kaldı. | Başlığı iki satıra kadar gösteren bir **Rapor seç** kontrolü kullan. Önceki ve sonraki rapora tek dokunuşla geçiş ver. |
| 5 · Orta | **Okuma ve alıştırma aynı uzun sayfaya yığılmış.** Aşağı inildikçe bölüm bağlantılarına erişim kayboluyor. | Üstte **Özet / Tam rapor / Alıştırma** geçişi kullan. Mobilde açılır **Bu raporda** menüsü, masaüstünde sade bir bölüm listesi sun. |
| 6 · Orta | **Kaynakça metinle görsel olarak yarışıyor.** Küçük yazılı kartlar, rozetler, tekrarlanan DOI bağlantıları ve ayrı kaydırma alanı sağ sütunu yoğunlaştırıyor. | Varsayılan görünümde kısa künye ve erişim durumunu göster. Tıklanan kaynağı genişlet ve her kaynak için tek DOI bağlantısı sun. |
| 7 · Orta | **Etkileşim geri bildirimi tutarsız.** Bilgi kartında açma simgesi var. Kendini sına kartında aynı işaret yok. Boş defter genel Bugün ekranına yönlendiriyor. | Açılır öğelerde ortak simge ve açık/kapalı görünümü kullan. Boş defterden son yayımlanan rapora doğrudan bağlantı ver. |

## Eklenebilecekler

- **Odak modu.** Gün şeridini ve kaynak sütununu gizle. Metni rahat bir okuma genişliğinde ortala ve yazı boyutu ayarı sun.
- **Atıf önizlemesi.** Atfa dokununca yazar, yıl, erişim düzeyi ve ilgili sayfayı kısa bir kartta göster. Kaynağın tamamını açmak için bağlantı ver.
- **Kaldığım yerden devam et.** Bugün ekranında son açık raporu ve bölümü göster. **Bulgular bölümünden devam et** gibi somut bir eylem sun.
- **Tek kartlık alıştırma görünümü.** Her ekranda bir soru, **Yanıtı göster** düğmesi ve **3 / 5** gibi bir konum göstergesi kullan.

## Görsel yön

Gece & Zümrüt paletini koru. Zümrüdü birincil eyleme ve seçili öğeye ayır, altını daha seyrek kullan. Rapor başlığıyla gövde metni arasındaki tipografi farkını artır. İlk turda rozetleri azalt, başlıkları netleştir ve okumayı ilk ekranda başlat.

## İnceleme kapsamı

Gözlemler, 9 Aralık raporunun ikinci yayınına ve ilgili panel ekranlarına dayanıyor. Ekranlar koyu temada 1440×900 ve 390×844 boyutlarında incelendi. Açık tema ve diğer paletler ayrıca görsel kontrol gerektiriyor.
