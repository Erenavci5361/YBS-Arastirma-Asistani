# Koşu #12 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.md`, `uygunluk.json`, `degerlendirme.json`, `eleme.json`, `eleme_ozet.md`, `onay.json` ve
`cikarim_raporu.md` dosyalarından 18 Aralık 2026'da okundu.

- 18 Aralık 2026'da 4 sorgu gönderildi (arka plan işçisi, kural tabanlı): OpenAlex O01, O02, O03 (Türkçe) ve Crossref
  C01. Yıl aralığı 2015–2026.
- Sorgu başına toplam sonuç / alınan: O01 18/18, O02 0/0, O03 0/0. C01 Crossref ilgililik sıralı; 20 kayıt alındı.
- 5 tekrar birleştirildi; 33 tekil kayıt havuza alındı.
- Ağsız uygunlukta 19 kayıt yüksek/orta/belirsiz işaretlendi (3 yüksek, 8 orta, 8 belirsiz); 14 kayıt düşük (12) veya
  yok (2) uygunlukla elendi.
- `check-pages` bu 19 kayda uygulandı (51 yeni istek, 0 önbellek; makale ve dergi sayfalarından hakem politikası ve
  açık erişim tam metin kontrolü).
- `assess` önerisi 3 dahil (A01, A16, A21), 15 insana sor, 15 hariç idi.
- Kural dışı (eleyici) karar 1: A11, K5 İnsana Sor önerisinden Dahil'e alındı. Gerekçe: araştırma sorusu yöneticilerin
  değerlendirmesini de kapsıyor; İK uygulayıcılarının bakışını veren tek nitel çalışma; hakem politikası doğrulandı.
  A11 algılanan adaleti ölçmüyor. Son öneri: 4 dahil, 14 insana sor, 15 hariç.
- İnsana Sor öncelik-1'de kalan tek kayıt A14: özet kaydı yok; başlığa göre adalet, güven ve aday deneyimini inceliyor;
  hakem politikası doğrulandı ve tam metin var. Onaylı kümeye girmedi.
- Sorgu ifadeleri (`sorgular.toml`): O01 `"algorithmic hiring" AND ("perceived fairness" OR "AI in recruitment" OR
  "human oversight")`; O02 ilk üç ifadenin kesişimi; C01 aynı ifadelerle Crossref bibliyografik sorgu; O03
  `"algoritmik işe alım" AND ("algılanan adalet" OR "yapay zekâ etiği")`. "Applicant reactions", "procedural justice" ve
  "AI interview fairness" için ayrı sorgu yok.
- Operatör 18 Aralık 2026'da önerilen 4 kaynağı değişiklik yapmadan onayladı ("Onayla, 4 kaynak"; `onay.md`,
  `onay.json`; 4 `kullanildi`).
- Hakem dayanağı dağılımı (`kaynaklar.json` → `hakem`): 3 kaynak `dogrulandi` (A01, A11, A16; derginin hakem politikası
  sayfası okundu), 1 kaynak `dolayli` (A21; dayanak yalnız yayıncı beyanı ve dizin). `dolayli` sözleşmedeki üç değerli
  sınıflamada `dogrulandi` sayılmaz; raporda kesin hakemli diye sunulmaz.
- Onaylı 4 kaynağın dördünden de kimliği doğrulanmış PDF metni çıkarıldı (`cikarim_raporu.md`). A21'in PDF'i
  OpenAlex'e göre gönderilmiş sürüm / ön baskıdır (`degerlendirme.json` → erişim sürümü); dergi sürümü değildir.
- Birincil ampirik çalışma 3 (A01, A11, A21); A16 kısa derlemedir. Algılanan adaleti ölçen birincil çalışma 2 (A01,
  A21). Profil hedefi (en az 6 birincil) karşılanmadı.
- Sentez 18 Aralık 2026'da operatörün açık isteğiyle ("#9 ve #12'yi de bitir") manuel sağlayıcıyla yazıldı; API
  çağrısı yapılmadı.
- 1. tur bağımsız denetim (paket d387cff3…) `duzeltme` verdi: A21 sayfa aralığı (716–740) paketteki künyede vardı ama
  kaynakçada eksikti; "gerçek adaylarla çalışma yok" ifadesi A01 ile çelişiyordu. Bu iki önemli madde ve küçük notlar
  (desen konumu, kaynak karşılaştırmasının dili, yordayıcı ifadesi) düzeltildi; sentez 2. tur denetime gönderildi
  (18 Aralık 2026).
- 2. tur bağımsız denetim (paket f50be467…) `duzeltme` verdi: birleşik koşulun yalnız algoritmadan daha adil olduğu
  sonuç bölümünde test edilmiş olarak raporlanmıyor ve Tablo 2 ortalamalarıyla kısmen çelişiyordu; ayrıca üç konum
  etiketi eksikti. Düzeltildi; sentez 3. tur denetime gönderildi (18 Aralık 2026). Motor kaydında (`audits`) tur 1 ve 2
  ayrı kayıtlı değildir; iki raporun kopyası `surumler/denetim-v1` ve `surumler/denetim-v2` altındadır.
