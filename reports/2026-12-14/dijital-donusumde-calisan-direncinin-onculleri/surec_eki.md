# Koşu #8 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md`, `onay.json` ve
`cikarim_raporu.md` dosyalarından 18 Aralık 2026'da okundu.

- 13 Aralık 2026'da 4 sorgu gönderildi (arka plan işçisi, kural tabanlı): OpenAlex O01, O02, O03 (Türkçe) ve Crossref
  C01. Yıl aralığı 2015–2026.
- Sorgu başına toplam sonuç / alınan: O01 12.822/50, O02 159/50, O03 6/6. C01 Crossref ilgililik sıralı; 20 kayıt
  alındı.
- 10 tekrar birleştirildi; 116 tekil kayıt havuza alındı.
- Ağsız uygunlukta 43 kayıt yüksek/orta/belirsiz işaretlendi; 73 kayıt düşük/yok uygunlukla elendi.
- `check-pages` 43 kayda uygulandı (110 yeni istek). `assess` önerisi 8 dahil, 34 insana sor, 74 hariç idi. Kural dışı
  (eleyici) karar yok.
- İnsana Sor öncelik-1'de kalan yüksek uygunluklu altı kayıt: A37, A40, A48 (dijital dönüşümde direnç üzerine çekirdek
  ampirik çalışmalar; hakem dayanağı bulunamadı, kural K6), A14 ve A33 (dijital dönüşüme özgü olmayan genel değişim;
  K6) ve A93 (sistematik derleme; dayanak yalnız dergi beyanı, K5b). Hiçbiri onaylı kümeye girmedi.
- Operatör 18 Aralık 2026'da önerilen 8 kaynağı değişiklik yapmadan onayladı (`onay.md`, `onay.json`; 8 `kullanildi`).
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 2 kaynak `dogrulandi` (derginin hakem politikası sayfası okundu:
  A59, A60), 6 kaynak `dolayli` (A03, A11, A12, A39, A67, A113; dayanak yalnız dizin/yayıncı beyanı, A39'da ek olarak
  editoryal tarihler). `dolayli` sözleşmedeki üç değerli sınıflamada `dogrulandi` sayılmaz; raporda kesin hakemli diye
  sunulmaz.
- Onaylı 8 kaynağın 2'sinden (A12, A60) kimliği doğrulanmış PDF metni, 6'sından (A03, A11, A39, A59, A67, A113) özet
  çıkarıldı.
- Birincil ampirik çalışma 7 (A03, A11, A39, A59, A60, A67, A113); A12 bibliyometrik analizdir ve birincil sayıya
  katılmaz. A60 sentezde kanıt dışı bırakıldığı için kanıt olarak kullanılan birincil çalışma 6; profil hedefi (en az 6) sınırda karşılandı.
- Sorgu ifadeleri (`sorgular.toml`): O01 `"digital transformation" AND ("resistance to change" OR "change management" OR "employee")`; O02 `"digital transformation" AND "resistance to change" AND "change management"`; C01 `digital transformation resistance to change change management employee`; O03 `"dijital dönüşüm" AND ("değişime direnç" OR "değişim yönetimi")`. Teknostres, değişime hazırlık veya kullanıcı direnci terimleri sorgularda yok.
- Denetim 3 tur sonunda `duzeltme` verdiği için koşu kural gereği `failed` işaretlendi (18 Aralık 2026). Operatör aynı gün açıkça revizyon kararı verdi ("Evet, revize et"); A60'ın hiçbir yol katsayısı kanıt sayılmayacak biçimde sentez düzeltildi ve yeni, temiz bağlamlı bir denetime (4. tur) gönderildi. Bu tur insan kararıyla açılmıştır.
- 4. tur denetim de `duzeltme` verdi; koşu yeniden `failed`. Operatör 18 Aralık 2026'da 5. tur denetimi açıkça onayladı ("Evet, gönder").
- 5. tur denetim de `duzeltme` verdi; koşu yeniden `failed`. Düzeltme listesindeki 1–6. maddeler sentezde uygulandı; 7. madde (A11 yazar soyadı biçimi) ağsız doğrulanamadığı için künye değiştirilmedi. Operatör 18 Aralık 2026'da 6. tur denetimi açıkça istedi ("#8'i 6. tur denetimine gönder").
