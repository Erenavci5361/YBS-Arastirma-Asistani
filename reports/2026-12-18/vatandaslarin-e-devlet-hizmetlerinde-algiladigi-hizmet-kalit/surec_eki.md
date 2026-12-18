# Koşu #11 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md`, `onay.json` ve
`cikarim_raporu.md` dosyalarından 18 Aralık 2026'da okundu.

- 17 Aralık 2026'da 4 sorgu gönderildi (arka plan işçisi, kural tabanlı): OpenAlex O01, O02, O03 (Türkçe) ve Crossref
  C01. Yıl aralığı 2015–2026.
- Sorgu başına toplam sonuç / alınan: O01 16/16, O02 0/0, O03 3/3. C01 Crossref ilgililik sıralı; 20 kayıt alındı.
- 1 tekrar birleştirildi; 38 tekil kayıt havuza alındı.
- Ağsız uygunlukta 22 kayıt yüksek/orta/belirsiz işaretlendi; 16 kayıt düşük uygunlukla elendi (çoğu özel sektör
  hizmet kalitesi: e-ticaret uygulamaları, otel, hastane, ATM, dijital bankacılık).
- `check-pages` 22 kayda uygulandı (45 yeni istek). `assess` önerisi 10 dahil, 12 insana sor, 16 hariç idi.
- Kural dışı (eleyici) karar: 1. A15, A13 ile aynı özet ve yazarlara sahip, aynı dergide ikinci DOI kaydı olduğu için
  mükerrer sayılmasın diye Dahil önerisinden Hariç'e alındı (`eleme.json` → `gecmis`). Kayıtlı karar 9 dahil, 12 insana
  sor, 17 hariç.
- İnsana Sor öncelik-1'de kalan yüksek uygunluklu iki ampirik çalışma: A02 (Endonezya nüfus hizmeti platformu, 379
  kullanıcı) ve A26 (Bandung kamu e-hizmetleri, 150 kullanıcı). İkisinde de hakem dayanağı bulunamadı (kural K6);
  onaylı kümeye girmedi. Türkiye'den ikinci aday A06 (e-belediye hizmet kalitesi; mülakat ve portal incelemesi, vatandaş
  anketi değil) öncelik-2 İnsana Sor'da kaldı.
- Operatör 18 Aralık 2026'da önerilen 9 kaynağı değişiklik yapmadan onayladı (`onay.md`, `onay.json`; 9 `kullanildi`).
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 2 kaynak `dogrulandi` (derginin hakem politikası sayfası okundu:
  A03, A17), 7 kaynak `dolayli` (A04, A09, A11, A13, A21, A31, A33; dayanak yalnız dizin/yayıncı beyanı). `dolayli`
  sözleşmedeki üç değerli sınıflamada `dogrulandi` sayılmaz; raporda kesin hakemli diye sunulmaz.
- Onaylı 9 kaynağın 2'sinden (A09, A17) kimliği doğrulanmış PDF metni, 7'sinden (A03, A04, A11, A13, A21, A31, A33)
  özet çıkarıldı.
- Birincil ampirik çalışma 6 (A03, A04, A11, A13, A21, A31); A09 derleme, A17 sistematik derleme ve bibliyometri, A33
  derleme + uzman anketine dayalı çerçeve çalışmasıdır ve birincil sayıya katılmaz.
- Denetim 3 tur sonunda `duzeltme` verdiği için koşu kural gereği `failed` işaretlendi (18 Aralık 2026). Operatör aynı gün açıkça yeniden denetim kararı verdi ("Evet, gönder"); 3. turun tek önemli maddesi düzeltildi ve sentez yeni, temiz bağlamlı bir denetime (4. tur) gönderildi. Bu tur insan kararıyla açılmıştır.
