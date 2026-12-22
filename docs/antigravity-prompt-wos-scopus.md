# Antigravity görev promptu — WoS/Scopus dosya ekleme ekranı

> Aşağıdaki metni olduğu gibi Antigravity penceresine yapıştır.

---

YBS panelinde (src/ybs_panel; betiksiz CSP, yalnız standart kütüphane; motoru import etme, yalnız dosya oku;
planstore.py'yi değiştirme) kullanıcının Web of Science / Scopus dosyası eklemesi için ÇOK BASİT bir yol göster.
Kullanıcı teknik değil; ne yapacağını tek bakışta anlamalı. Veri katmanı hazır, yalnız gösterim yap.

1) Kolay bulunur giriş noktası
   - Sol menüye "WoS / Scopus ekle" adlı bir bağlantı ekle (Konu planı'nın hemen altına).
   - "Bugün" ekranında, sıradaki koşunun konusu için küçük bir kart göster:
     "İsteğe bağlı: Bu konu için Web of Science / Scopus listesi ekleyebilirsin → Nasıl?" (yeni sayfaya bağlantı).
     Sıradaki konu: onaylı dönemin (plans/donemler/D*.json, durum "onaylandi" veya tamamlanmamış ilk dönem) ilk
     "bekliyor" konusu (liste sırası).

2) Yeni sayfa: "WoS / Scopus ekle"
   - En üstte 3 adımlık kutu, büyük ve sade dille:
     ① "Kütüphane üzerinden Web of Science veya Scopus'a gir."
     ② "Aşağıdan konunun arama cümlesini kopyala, gelişmiş aramaya yapıştır, sonucu RIS olarak dışa aktar."
     ③ "İnen dosyayı konunun klasörüne koy. Bilgisayarı o gün açınca asistan dosyayı kendisi alır."
     Altında tek satır güvenlik notu: "Dosyalar yalnız bilgisayarında kalır, internete gönderilmez; asistan
     dosyadan yalnız künye okur."
   - Her konu için bir kart (plan sırasıyla): Gün numarası, tarih (koşu günü), başlık, dayanak kuram adı,
     **klasör yolu** (tam yol, kopyalanabilir <code>), **WoS arama cümlesi** ve **Scopus arama cümlesi**
     (seçilebilir <pre>; betik yok, "Kopyala" düğmesi koyma — CSP betiksiz).
   - Kart durumu rozetle: iceaktarim/<konu id>/wos/ ve /scopus/ klasörlerindeki .ris/.bib/.csv/.txt dosya sayısı
     ("✓ WoS: 1 dosya", "Scopus: dosya yok"). Konu tamamlandıysa "Bu konu işlendi" (soluk).
   - Arama cümleleri ve tarihler docs/wos-scopus-rehberi.md içinde hazır; bu dosyadan oku (başlıklar
     "### Gün N · <tarih> — <başlık>", ardından "Klasör:" satırı ve iki ```text bloğu). Dosya yoksa kartlarda
     "Rehber bulunamadı" yaz, uydurma cümle üretme.
   - Sayfanın altında "Ayrıntılı rehber" bağlantısı: docs/wos-scopus-rehberi.md'yi panelin Markdown görünümüyle aç.
   - Klasör yolları için Windows tam yolunu da göster (proje kökü + iceaktarim\<konu id>\wos).

3) Kurallar
   - Panel dosya YAZMAZ, klasör oluşturmaz, dosya yüklemez (yükleme formu yok); yalnız okur ve gösterir.
   - iceaktarim/ dışındaki yollar listelenmez; dosya adları HTML kaçışlı gösterilir; dosya içeriği okunmaz.
   - Mobilde kartlar tek sütun; klavye ile gezilebilir.
   - Test ekle: sayfa 200 döner, 8 konu kartı görünür, dosya konulunca rozet "1 dosya" olur, rehber yoksa uyarı.
