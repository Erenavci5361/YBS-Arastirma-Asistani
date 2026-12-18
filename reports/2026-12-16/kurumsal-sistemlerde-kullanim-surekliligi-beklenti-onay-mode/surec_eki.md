# Koşu #9 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md`, `onay.json` ve
`cikarim_raporu.md` dosyalarından 18 Aralık 2026'da okundu.

- 15 Aralık 2026'da 4 sorgu gönderildi (arka plan işçisi, kural tabanlı): OpenAlex O01, O02, O03 (Türkçe) ve Crossref
  C01. Yıl aralığı 2015–2026.
- Sorgu başına toplam sonuç / alınan: O01 84/50, O02 0/0, O03 0/0. C01 Crossref ilgililik sıralı; 20 kayıt alındı.
- Tekrar birleşmedi (0); 70 tekil kayıt havuza alındı.
- Ağsız uygunlukta 18 kayıt yüksek/orta/belirsiz işaretlendi (4 yüksek, 11 orta, 3 belirsiz); 52 kayıt düşük
  uygunlukla elendi.
- `check-pages` bu 18 kayda uygulandı (38 yeni istek, 1 önbellek; makale ve dergi sayfalarından hakem politikası ve
  açık erişim tam metin kontrolü).
- `assess` önerisi 4 dahil, 14 insana sor, 52 hariç idi. Kural dışı (eleyici) karar yok.
- İnsana Sor öncelik-1'de (yüksek uygunluk) kalan tek kayıt A38: kamu çalışanlarına yönelik bir sistemde zorunlu kullanımı açıkça
  inceleyen çalışma; hakem dayanağı bulunamadığı için (kural K6) onaylı kümeye girmedi.
- Sorgu ifadeleri (`sorgular.toml`): O01 `"IS continuance" AND ("expectation-confirmation model" OR "ERP post-adoption"
  OR "continuance intention")`; O02 üç anahtar ifadenin kesişimi; C01 aynı ifadelerle Crossref bibliyografik sorgu; O03
  `"kullanım sürekliliği" AND ("beklenti-onay modeli" OR "kurumsal kaynak planlaması" OR "kullanım sonrası davranış")`.
  "ERP continuance", "enterprise system post-adoption" ve "mandatory use continuance" için ayrı sorgu yok.
- Operatör 18 Aralık 2026'da önerilen 4 kaynağı değişiklik yapmadan onayladı (`onay.md`, `onay.json`; 4 `kullanildi`).
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 4 kaynak `dolayli` (A01, A23, A25, A69; dayanak yalnız
  dizin/yayıncı beyanı). `dolayli` sözleşmedeki üç değerli sınıflamada `dogrulandi` sayılmaz; raporda kesin hakemli diye
  sunulmaz.
- Onaylı 4 kaynağın hiçbiri için doğrulanmış yerel PDF yok; dördünden de özet çıkarıldı (`cikarim_raporu.md`).
- Birincil ampirik çalışma 4 (A01, A23, A25, A69); profil hedefi (en az 6) karşılanmadı.
- Sentez 18 Aralık 2026'da operatörün açık isteğiyle ("#9 ve #12'yi de bitir") manuel sağlayıcıyla yazıldı; API
  çağrısı yapılmadı.
- 1. tur bağımsız denetim (paket 014e2fe2…) `gecti` verdi; küçük notlar (A25'te özette olmayan "aynı kullanıcılar"
  ifadesi, zorunlu/gönüllü ayrımı cümlesi, yararlılık/fayda terim birliği, eksik atıf, süreç eki dayanakları) sıfır
  uydurma kuralı gereği düzeltildi ve sentez 2. tur denetime gönderildi (18 Aralık 2026).
