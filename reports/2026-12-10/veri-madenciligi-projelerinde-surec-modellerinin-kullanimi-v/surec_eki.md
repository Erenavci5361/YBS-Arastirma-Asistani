# Koşu #6 — Süreç doğrulama eki

Bu ek, sentezin "Yöntem" ve "Kanıt sınırları" bölümlerindeki tarama ve eleme sayılarını koşunun motor kayıtlarıyla
eşler. Sayılar `tarama_kaydi.json`, `uygunluk.json`, `adaylar.json`,
`eleme.json` ve `eleme_ozet.md` dosyalarından 10 Aralık 2026'da yeniden okundu.

- 10 Aralık 2026'da 11 sorgu gönderildi: OpenAlex O01–O07, Crossref C01–C04. Türkçe sorgular O06 ve C03'tür.
  O07 ve C04 temel kaynak sorgularıdır (1996–2014). Diğer sorgular 2015–2026 aralığındadır. Bütün yanıtlar HTTP 200;
  hata kaydı yok.
- Sorgu başına toplam sonuç / alınan / havuza giren: O01 58/58/58, O02 363/100/100, O03 16/16/16, O04 52/52/52,
  O05 17/17/17, O06 8/8/8, O07 2/2/2. Crossref (ön filtre `crisp-dm` deseni): C01 20 alındı / 18 kaldı, C02 20 / 0,
  C03 20 / 0, C04 20 / 3.
- 48 tekrar birleştirildi; 226 tekil kayıt havuza alındı.
- O02'nin 100 adayından 79'u yalnız bu sorgudan geldi. O02'nin kalan 263 sonucu alınmadı.
- O06'nın 8 adayının (A06, A14, A22, A28, A34, A40, A45, A50) tamamı ağsız uygunlukta `yok` olarak işaretlendi.
- Ağsız uygunlukta 144 kayıt `yok` olarak işaretlendi; bunların hepsinde `okundu: false` (başlık ve özette anahtar
  sözcük taraması; özet tümüyle okunmadı).
- Eleme önerisi 15 dahil, 30 insana sor, 181 hariç idi. Operatör kararıyla ("15 + A37") A37 İnsana Sor'dan Dahil'e
  alındı (`eleme.json` → A37 `gecmis`); kayıtlı karar 16 dahil, 29 insana sor, 181 hariçtir.
- Onaylı 16 kaynağın 4'ünden (A30, A84, A89, A139) kimliği doğrulanmış PDF metni, 12'sinden özet çıkarıldı.
- Künye yılları: Koşunun Crossref DOI kayıtlarında (`dogrulama_onbellek.json` → `raw/2026-12-10/` altındaki DOI
  yanıtları, SHA-256 doğrulandı) basılı sayı tarihleri şöyledir: A21 published-print 2024-01-02 (online 2022-04-14),
  A39 published-print 2018-04-03 (online 2016-09-29), A46 issued/published-print 2021-08-01, A109 published-print
  2023-04-03 (online 2022-07-07). `kaynaklar.json` yılları 2022, 2016, 2019 ve 2022'dir. A46'nın Crossref kaydında published-online alanı
  yoktur; künyedeki 2019 yılının Crossref karşılığı bulunmadı. A89'un Crossref kaydında
  dergi adı "Economics and Management", çevrimiçi tarih 2025-05-22'dir.
- Sentez iki düzeltme turundan geçti. Yeni kaynak veya kaynakça girişi eklenmedi; `kaynaklar.json` ve `metin/`
  değişmedi. Önceki sürümler `surumler/sentez-v1/` ve `surumler/sentez-v2/` altındadır.
