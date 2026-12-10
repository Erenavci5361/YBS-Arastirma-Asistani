---
name: egitici-okuma-tasarimi
description: YBS Araştırma Paneli (betiksiz CSP, sıfır uydurma, yalnız standart kütüphane) için akademik makale okuma, derin özümseme bileşenleri (bilgi kartları, kavram/kanıt haritası, kendini sına, Feynman özeti) ve göz yormayan EdTech renk paletleri tasarım rehberi.
when_to_use: Panele yeni öğrenme/pekiştirme bileşeni, okuma stüdyosu yerleşimi, renk paleti veya etkileşimli (betiksiz) çalışma aracı eklerken kullan.
---

# egitici-okuma-tasarimi

Bu beceri, `panel-tasarimi` ve `frontend-design` becerilerini **öğrenme ve derin özümseme (ICAP çerçevesi: Pasif → Aktif → Yapıcı)** ekseninde tamamlar.

## Temel Kurallar
1. **Sıfır uydurma:** Tüm bilgi kartları, kavram haritası düğümleri ve eleştirel okuma soruları yalnızca raporun kendi doğrulanmış bölümlerinden (`Kısa özet`, `Bulgular`, `Kanıt sınırları`, `Ayrışan bulgular ve boşluklar`, `Yalın anlatım`) ve onaylı kaynak kayıtlarından türetilir.
2. **Betiksiz etkileşim (`default-src 'none'`):**
   - Açılır/kapanır öğrenme kartları: `<details>` / `<summary>` (Masked-Reveal deseni).
   - Metin içi atıf → sağ kaynakça vurgusu: `<a href='#ref-A01'>` + CSS `:target`.
   - Kalıcı renk paleti seçimi: `GET /tema?palet=...&geri=...` → `Set-Cookie: ybs_tema=...; SameSite=Lax; HttpOnly` + 303 yönlendirme → `<html data-palette='...'>`.
   - Kişisel özümseme notu (Feynman): CSRF'li `POST /ozet/<run_id>` → `panel_notlari/kosu-<id>/OZET.json` (atomik yazma, revizyon kilidi, silme yok; araştırma kanıtı değildir).
3. **Tek birincil eylem:** Stüdyo içindeki indirme ve kişisel özet düğmeleri ikincil `.btn` olarak kalır; sayfanın `class='btn primary'` sayısı her zaman `1` olur.

## Derin Özümseme Akışı (`src/ybs_panel/study.py`)
1. **APA 7 Literatür Sentezi** (`studio-apa`): Tıklanabilir `[A01, s. N]` atıf rozetleri, sağda yapışkan **Kaynakça ve DOI doğrulama** paneli (`#kaynakca`).
2. **Yalın Anlatım** (`.plain-box`): Sol vurgulu, göz dinlendiren sadeleştirilmiş özet kutusu.
3. **Kısa Bilgi Kartları** (`.cards-grid` + `details.flashcard`): Ön yüzde kategori + soru + *"Cevabı gör"*; arka yüzde doğrulanmış özet + rapora/kaynağa geri dönüş bağlantısı.
4. **Kavram ve Kanıt Haritası** (`.concept-sec`): Kanıt derinliği çubuğu (`tam metin / yalnız özet / hakemli`) + `Bulgular` `###` alt başlıklarından türetilen numaralı kavram düğümleri ve destekleyen kaynak kodları.
5. **Kendini Sına** (`.quiz-sec`): Nedensellik/tasarım sınırı, kanıt derinliği ve YBS uygulama boşluğu üzerine 3 eleştirel okuma kartı.
6. **Feynman Özeti** (`.feynman-sec`): 3 adımlı rehber + kişisel özet metin kutusu (`panel_notlari/kosu-<id>/OZET.json`).

## EdTech Renk Paletleri (Açık + Koyu Tema)
Saf beyaz (`#FFFFFF`) üzerine saf siyah (`#000000`) kullanma (göz yorgunluğu / halation); sıcak-mat okuma zeminleri ve koyu temada %15–20 doygunluğu azaltılmış vurgular seç:
- **Gece & Zümrüt (`odak`, varsayılan imza paleti):** Gece Mavisi `#1B2A4A` (ana renk + sol kenar çubuğu), Antrasit Gri `#2D3134` (ikincil/gövde metni), Kırık Beyaz `#F4F4F0` (zemin), Zümrüt `#1E5631` (birincil vurgu/başarı), Kehribar Altın `#D4A338` (metrik/detay vurgusu). Koyu tema: `#111827` zemin · `#17223B` kart · `#3E9A5D` zümrüt · `#D4A338` altın.
- **Parşömen (`parsomen`):** Sıcak fildişi `#fbf8f1` · odak indigo `#2b4c9b` · koyu `#11141f` / `#60a5fa`.
- **Adaçayı (`adacayi`):** Keten `#f7f6f2` · orman yeşili `#2d5a45` · koyu `#121815` / `#6ee7b7`.

## Doğrulama
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_panel*.py" -v`
- 1440×900 ve 390×844 genişliklerde açık/koyu tema + 3 palet kontrolü; `scrollWidth <= innerWidth`.
