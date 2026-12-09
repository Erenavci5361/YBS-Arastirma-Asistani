# Ağsız Dry Run — 15 Kasım 2026

Kapsam: devir belgesinin yalnız Bölüm 7 görevi. Gerçek API, ağ bağlantısı,
anahtar okuma, canlı göç, otomasyon, commit veya push yapılmadı.

## Kullanım ve sınırlar

```powershell
.venv\Scripts\python -m ybs_asistan.providers.dry_run
```

Bu açık seçim üretim sağlayıcısını değiştirmez. `DryRunProvider`,
`LLMProvider.run(Task, packet_dir) -> Result` sözleşmesini uygular;
üretim `get_provider` kaydına eklenmez. Kendi geçici klasörünü, v3 SQLite
defterini ve simülasyon koşusunu oluşturur. DB yolu dışarıdan alınmaz.
Çıktı/paket yolları geçici alanla sınırlıdır; mevcut çıktı ezilmez.
Oturum kapanınca yalnız kendisinin oluşturduğu geçici alan temizlenir.

`budget.reserve`, `complete`, `fail` değişmeden kullanılır. Sabit sahte yanıt
SIMÜLASYON etiketlidir; akademik kaynak veya bulgu üretmez. Sentetik fiyatlar
gerçek model fiyatları değildir. 100000/50000 token üst sınırı 200000 mikro-USD
rezervasyon; 40000/10000 sahte kullanım 60000 mikro-USD simülasyon kaydı üretir.
Gerçek harcama sıfırdır.

Ücretli çağrı izni yalnız bu yeni geçici defterin özel, sentetik bütçe
ayarında açılır; üretim ayarı ve bütçe kapısı gevşetilmez. Genel sağlayıcı
ayarları, ortam anahtarları ve canlı DB bu akışa verilmez. Başarısız çağrı
rezervasyonu korur; belirsiz maliyet sonraki çağrıyı engeller ve çıktı üretmez.

## Bağımsız doğrulama

- Başlangıç Git HEAD: `837074d`. Bütçe v1 dosyaları mevcut; bütçe/CLI/DB/örnek
  ayar değişiklikleri ve diğer çalışma ağacı değişiklikleri önceden vardı.
- Bütçe kodunda Decimal/mikro-USD hesabı, BEGIN IMMEDIATE rezervasyonu,
  belirsiz maliyet engeli ve yalnız ekleyen v3 göçü incelendi.
- Panel DB erişiminde `mode=ro`; CLI bütçe görünümünde salt okunur bağlantı
  ve v3 tablosu yoksa göç yapmadan dönüş doğrulandı.
- Değişiklik öncesi `.venv\Scripts\python -m unittest discover -s tests`:
  59/59 geçti.
- Yeni `.venv\Scripts\python -m unittest discover -s tests -p test_dry_run.py`:
  önce eksik sağlayıcı nedeniyle altı hata; uygulamadan sonra 6/6 geçti.
- Son `.venv\Scripts\python -m unittest discover -s tests`: 65/65 geçti.
- Testler başarı, limit reddi, belirsiz maliyet, çağrı hatası, eşzamanlı
  rezervasyon ve dış/mevcut çıktıyı korumayı kapsar. Başarı testi socket
  oluşturma ve getenv erişimini hata vererek engeller.
- Bağımsız örnek komut başarıyla çalıştı; çıktı SIMÜLASYON etiketi taşıdı.
- İlk sandbox test çalışması geçici SQLite erişiminde başarısız oldu;
  izinli ortamda tekrar çalıştırıldı. PDF olumsuz örnek testleri pypdf
  tanı mesajları yazıyor; test başarısızlığı yok.

## Veri koruma kontrolü

`raw`, `work`, `reports`, `wiki`, `state`, `plans`, `config` ve panel kaynakları
altındaki 267 dosyanın başlangıç/son SHA-256 değerleri aynı; eklenen dosya yok.
`__pycache__` bu karşılaştırmanın dışında tutuldu. Canlı DB salt okunur
kontrolde başlangıçta ve sonda şema v2; `llm_calls` tablosu yok.
Yerel `config/settings.toml` mevcut değil; örnek ayarlardaki
`provider="manual"`, `allow_paid_calls=false` değiştirilmedi.
Önceden var olan Git değişiklikleri korundu.

## Değişiklikler ve kalan sınırlar

Yalnız üç yeni dosya: `src/ybs_asistan/providers/dry_run.py`,
`tests/test_dry_run.py`, bu belge. Mevcut kaynak dosyaları değiştirilmedi.

Bu doğrulama gerçek sağlayıcı, fiyatlandırma, ağ hatası veya üretim
harcama garantisi sağlamaz. Süreç zorla sonlandırılırsa işletim sisteminin
geçici klasörü kalabilir; canlı veri içermez. Aynı oturum, işçi çağrıları
bitmeden kapatılmamalıdır. Panelin görsel boyutları ve eski yedeğin
280/280 doğrulama iddiası bu görevde yeniden sınanmadı.
