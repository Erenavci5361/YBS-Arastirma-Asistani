# Antigravity görev promptu — Arka plan işçisi, Faz 4 (başlatıcı + onay penceresi + Windows bildirimi)

> Hazırlayan: Claude Code, 2026-12-13. Backend sözleşmesi (Faz 1–3) hazır ve testli; Faz 1–2 Codex onaylı.

Aşağıdaki metni Antigravity penceresine yapıştırın:

```text
Görev: YBS Araştırma Paneli masaüstü başlatıcısına (scripts/panel_app.pyw) arka plan işçisi tetiklemesi,
yerel onay penceresi ve Windows bildirimi ekle. Yalnız scripts/panel_app.pyw ve tests/test_panel_app.py
dosyalarına dokun. src/ybs_asistan/ (motor) ve src/ybs_panel/ (panel sunucusu) DEĞİŞMEZ.

Kurallar:
- Yalnız Python standart kütüphanesi (ctypes, subprocess, json, threading...). Üçüncü taraf paket, ağ çağrısı,
  telefon/WhatsApp/Telegram YOK. Panel sunucusu motoru import etmez; başlatıcı da motoru import ETMEZ,
  yalnız CLI'yi alt süreç olarak çağırır: <repo>\.venv\Scripts\python.exe -m ybs_asistan isci ...
- İşçi hatası, zaman aşımı veya bozuk JSON panelin açılmasını ASLA engellemez; yalnız günlüğe yazılır
  (mevcut logs_dir/log_file düzeni) ve kısa bir bildirim gösterilir.
- Panel hem yeni açıldığında hem zaten çalışıyorken (mevcut probe yolu) işçi akışı bir kez tetiklenir.
  Paneli bloklamamak için akış ayrı bir iş parçacığında/alt süreçte yürür.

Akış (backend sözleşmesi, çıktı hep JSON, UTF-8):
1. `isci --plan` çağır. Alanlar: karar, is_var, insan_gerekli, gerekce, hedef_tarih,
   secim{baslik, arastirma_sorusu, revizyon, sha256, ...}, kosu, isci_yetkisi.
   Çıkış kodu 2 = cakisma/okuma_hatasi (gerekce'yi bildirimle göster, başka işlem yapma).
2. karar == "secim_gerekli"  -> `isci --sec --tarih <hedef_tarih>` çağır; dönen "plan" ile 3. adıma geç.
   Seçim YAPILMASI onay DEĞİLDİR.
3. karar == "acilis_onayi_bekliyor" -> Evet/Hayır onay penceresi (ctypes MessageBoxW yeterli) göster:
     Başlık: "YBS Asistanı — <hedef_tarih> konusu"
     Metin : başlık + araştırma sorusu + "Onaylarsanız koşu açılır, seçim kilitlenir ve işçi kaynak
             elemesine kadar arka planda tarar. Sentez/denetim/yayın otomatik yapılmaz."
     Düğmeler: "Koşuyu aç ve kaynak elemeye kadar tara" (Evet) / "Şimdi değil" (Hayır)
   Evet -> `isci --onayla --tarih <hedef_tarih> --revizyon <secim.revizyon> --sha256 <secim.sha256>`
           (değerler PENCEREDE GÖSTERİLEN plan çıktısından alınır, yeniden okunmaz).
   Hayır / pencere kapatıldı -> hiçbir komut çağırma.
   onayla "sonuc" değerleri: acildi, zaten_acik (başarılı) · zaten_acik_yetkisiz · eski_onay (seçim değişmiş:
   1. adımdan yeniden başla, yeni pencere göster) · cakisma · hata (gerekce'yi göster).
4. karar == "kosu_suruyor" ve isci_yetkisi == true (onayla "acildi"/"zaten_acik" sonrası da) ->
   `isci --calistir --tarih <hedef_tarih>` ARKA PLANDA (ağ çağrısı yapar, dakikalar sürebilir; paneli bekletme).
   Bildirim: "<tarih>: kaynak taraması başladı". calistir "sonuc" değerleri:
     eleme_bekliyor  -> bildirim: "<tarih>: adaylar hazır, kaynak eleme bekliyor (Claude Code oturumu)"
     tarama_hatasi   -> bildirim: "<tarih>: tarama tamamlanamadı" + gerekce (sonraki açılışta tekrar dener)
     zaten_calisiyor -> sessiz · is_yok -> sessiz · hata -> bildirim + gerekce
5. karar == "eleme_bekliyor" -> bildirim: "<tarih>: adaylar hazır, kaynak eleme bekliyor".
6. karar == "acilis_yarim_kaldi" -> bildirim: "Koşu açılışı yarım kaldı" + gerekce (otomatik onay verme).
7. karar == "insan_incelemesinde" -> bildirim: "<tarih>: koşu onayınızı/incelemenizi bekliyor".
8. Diğer kararlar (uygun_konu_yok, tamamlandi, elle_acilmis_kosu): sessiz; yalnız günlüğe yaz.

Çift tıklama: başlatıcı ikinci kez açılırsa ikinci onay penceresi açmasın (kullanıcı başına adlandırılmış
Windows mutex'i veya mevcut probe ile tek örnek). Backend zaten ikinci koşu açmaz, ama ikinci pencere de çıkmasın.

Windows bildirimi: standart kütüphaneyle (ör. ctypes Shell_NotifyIconW balon bildirimi). Bildirim metninde
yalnız tarih, durum ve gereken eylem olsun.

Testler (tests/test_panel_app.py, mevcut stil; isci alt sürecini mock'la, gerçek koşu açma):
- plan -> sec -> onay(Evet) -> onayla doğru argümanlarla çağrılır; Hayır'da onayla çağrılmaz.
- eski_onay -> akış yeniden başlar; işçi zaman aşımı/bozuk JSON/çıkış 2 panel açılışını engellemez.
- panel zaten açıkken de akış bir kez tetiklenir; ikinci başlatıcı ikinci pencere açmaz.
Doğrulama: .venv\Scripts\python -m unittest discover -s tests ve masaüstü kısayoluyla elle bir deneme.
```

## Backend tarafındaki garantiler (Claude Code, testli)
- `isci --plan` seçim, koşu, DB içeriği, kilit veya günlük yazmaz.
- `isci --onayla` tarih kilidi altında kaydı yeniden okur. Revizyon veya SHA-256 tutmazsa hiçbir şey yazmaz
  (`eski_onay`). Eşzamanlı ya da çift onay tek koşu açar. Yetki seçim bağındaki `isci_onayi` ile stage_log'daki
  `worker_authorized` kaydında tutulur.
- Elle açılan koşu (`new-run --title` veya `--secim`) işçi yetkisi almaz. Elle `new-run` aynı tarih kilidini
  beklediği için onayla yarışamaz.
- `isci --calistir` yalnız yetkili koşuda çalışır, tek örnektir (`state/isci.kilit`), aday toplamada
  (`searched`) durur. Kaynak eleme model yargısı gerektirdiği için kullanıcının Claude Code oturumunda yapılır.
  Ücretli API yoktur.
