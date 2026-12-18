# Koşu #10 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md`, `onay.json` ve
`cikarim_raporu.md` dosyalarından 18 Aralık 2026'da okundu.

- 16 Aralık 2026'da 4 sorgu gönderildi (arka plan işçisi, kural tabanlı): OpenAlex O01, O02, O03 (Türkçe) ve Crossref
  C01. Yıl aralığı 2015–2026.
- Sorgu başına toplam sonuç / alınan: O01 148/50, O02 6/6, O03 0/0. C01 Crossref ilgililik sıralı; 20 kayıt alındı.
- 9 tekrar birleştirildi; 67 tekil kayıt havuza alındı.
- Ağsız uygunlukta 36 kayıt yüksek/orta/belirsiz işaretlendi ve özetleri okundu; 31 kayıt düşük uygunlukla elendi.
  Elenenlerin çoğu YZ benimsemesinin yalnız sonuçlarını (performans, verimlilik) inceliyordu.
- `check-pages` 36 kayda uygulandı (100 yeni istek). `assess` önerisi 9 dahil, 25 insana sor, 33 hariç idi. Kural dışı
  (eleyici) karar yok.
- İnsana Sor öncelik-1'de kalan yüksek uygunluklu iki ampirik çalışma: A01 (Suudi Arabistan KOBİ'leri, TOE) ve A07
  (BRICS+ KOBİ'leri, üretken YZ, TOE). İkisinde de hakem dayanağı bulunamadı (kural K6); onaylı kümeye girmedi.
- Operatör 18 Aralık 2026'da önerilen 9 kaynağı değişiklik yapmadan onayladı (`onay.md`, `onay.json`; 9 `kullanildi`).
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 5 kaynak `dogrulandi` (derginin hakem politikası sayfası okundu:
  A13, A19, A41, A52, A58), 4 kaynak `dolayli` (A04, A08, A15, A50; dayanak yalnız dizin/yayıncı beyanı). `dolayli`
  sözleşmedeki üç değerli sınıflamada `dogrulandi` sayılmaz; raporda kesin hakemli diye sunulmaz.
- Onaylı 9 kaynağın 5'inden (A08, A19, A41, A52, A58) kimliği doğrulanmış PDF metni, 4'ünden (A04, A13, A15, A50) özet
  çıkarıldı. Elemede A13 tam metin görünüyordu; çıkarımda doğrulanmış yerel PDF kaydı bulunmadığı için özet kullanıldı.
- Profil hedefi (ideal 10, en az 6 birincil kaynak) karşılanmadı: birincil ampirik çalışma 4 (A04, A08, A50, A52).
  Beş kaynak (A13, A15, A19, A41, A58) derleme/kavramsal çalışmadır.
- Denetim 3 tur sonunda `duzeltme` verdiği için koşu kural gereği `failed` işaretlendi (18 Aralık 2026). Operatör aynı gün açıkça revizyon kararı verdi ("Evet, revize et"); son denetimin iki önemli maddesi düzeltildi ve sentez yeni, temiz bağlamlı bir denetime (4. tur) gönderildi. Bu tur insan kararıyla açılmıştır.
- 4. tur denetim de `duzeltme` verdi; koşu yeniden `failed` işaretlendi. Operatör 18 Aralık 2026'da 5. tur denetimi açıkça onayladı ("Evet, gönder").
