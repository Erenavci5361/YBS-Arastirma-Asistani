# OpenRouter sağlayıcısı v1 — 15 Kasım 2026

Bu geliştirme gerçek API çağrısı yapılmadan sınandı. Varsayılan `manual` ve
`allow_paid_calls=false` korunur. Yeni bağımlılık, canlı DB göçü veya CLI
araştırma akışına otomatik model çağrısı eklenmedi.

## Sözleşme ve bağlama

`OpenRouterProvider` mevcut `LLMProvider.run(Task, packet_dir) -> Result`
sözleşmesini uygular. `get_provider(llm_cfg, *, conn=None, budget_cfg=None,
run_id=None)` eski çağrıları korur; OpenRouter'a açık bütçe bağlamı geçirir.
`conn` mevcut v3 defterine bağlı, `db.connect` ile açılmış bir bağlantı;
`budget_cfg` tam ayarlar sözlüğü; `run_id` mevcut koşudur. Sağlayıcı DB açmaz,
başlatmaz veya göç ettirmez. Oluşturma sırasında anahtar okunmaz ve istek
yapılmaz; `doctor` sadece sağlayıcı nesnesini oluşturabilir.

Çağrı sırasında ücretli izin, eşleşen ayarlar, açık DB işlemi bulunmaması,
koşu, v3 defteri, yeni çıktı ve koşunun çalışma alanındaki yollar doğrulanır.
API anahtarı yalnız `api_key_env` ile belirtilen ortam değişkeninden, `run`
sırasında okunur; ayarlara, loga, deftere veya dosyaya yazılmaz.
İstek gövdesinde anahtar varsa gönderim reddedilir; yanıtta anahtar yankısı
varsa çıktıdan kaldırılır. Ham HTTP hata gövdesi ve istisna metni saklanmaz.

## İstek ve bütçe

- Sabit HTTPS adresi: `https://openrouter.ai/api/v1/chat/completions`.
- Rol modeli ayarlardan alınır; router, preset ve varyant sonekleri yoktur.
- Tek POST; streaming, otomatik retry, proxy, yönlendirme ve fallback kapalı.
- Sistem mesajında görev kuralları ve veri/talimat ayrımı uyarısı bulunur.
  Önceki çağrıların sohbeti taşınmaz; denetçi de yeni mesaj listesi alır.
- `timeout_seconds` ve `max_tokens` zorunlu, pozitif ve doğrulanmıştır.
  `max_tokens` HTTP gövdesinde uygulanır; sağlayıcı parametre desteği gerekir.
- Model fiyatı, fiyat doğrulama kaydı, `context_window_tokens`,
  `context_verification` ve `text_only_pricing_verified=true` zorunludur.
  Gerçek model/fiyat kodda gömülmez veya ağdan otomatik keşfedilmez.
- Tokenizer tahmini yapılmaz. Doğrulanmış model bağlam sınırının tamamı girdi
  üst sınırı olarak, ayrıca `max_tokens` çıktı üst sınırı olarak rezerve edilir.
  Bu ihtiyatlı yaklaşım küçük bir istem için bile bütçe reddine yol açabilir.
- HTTP'den önce mevcut `budget.reserve` zorunludur. `provider.max_price`
  doğrulanmış girdi/çıktı fiyatlarını tavan yapar; istek başına fiyat tavanı 0'dır.
  Araçlar, ek ücretli eklentiler ve mesaj dönüşümleri etkinleştirilmez.

`usage.prompt_tokens` ve `usage.completion_tokens` yalnız negatif olmayan JSON
tam sayıları olarak ayrıştırılır; boolean token sayısı değildir.
`usage.cost` yalnız sonlu, negatif olmayan JSON sayısı olarak Decimal ile
okunur. `cost_details.upstream_inference_cost` hesap maliyeti yerine geçmez.
Maliyet yok/geçersizse `budget.complete(require_reported_cost=True)` tokenlardan
maliyet uydurmaz; rezervasyonu tutar ve `maliyet_belirsiz` kaydeder. Görev 05
ile bu yol ayrıca kalıcı güvenlik alarmı üretir; isteğe bağlı bütçe ayarından
bağımsız olarak sonraki ücretli çağrılar engellenir. Dry Run'ın varsayılan
sonuçlandırma ve başarısızlık davranışı korunur.

HTTP/ağ hataları, timeout ve yanıt okunurken bağlantı kesilmesi
`budget.fail(cost_uncertain=True)` ile `maliyet_belirsiz` kaydedilir;
rezervasyon tutulur ve kalıcı alarm oluşturulur. 401/429/500 dahil HTTP
hatalarında ücret oluşmadığı varsayılmaz. Bozuk JSON da belirsiz maliyettir.
Maliyet biliniyorsa hatalı, kesik veya üst sınırı aşmış yanıtın maliyeti
kaydedilir fakat çıktı yazılmaz. Başarılı çıktı yalnız beklenen model,
assistant mesajı ve `finish_reason=stop` ile kabul edilir.

## Görev 05 — kalıcı maliyet güvenliği blokajı

İki yüksek denetim bulgusu kaynak koddan doğrulandı: belirsiz ağ sonucunun
yalnız `basarisiz` sayılması ve rezervasyon aşımının kalıcı durdurma oluşturmaması.

Mevcut `meta` tablosundaki `llm_safety_block:<call_id>:<tur>` anahtarları
belirsiz maliyet veya rezervasyon aşımı alarmını tutar. Şema değişmedi;
canlı göç gerekmedi ve yapılmadı. Alarm hiçbir zaman otomatik temizlenmez.

Çağrı durumu, gerçek maliyet ve alarm aynı `BEGIN IMMEDIATE` işleminde
sonuçlandırılır. `reserve` aynı yazma kilidi içinde alarmı kontrol eder.
Alarm varken sağlayıcı, model, koşu, gün/ay veya
`block_on_unknown_cost=false` değişikliği yeni ücretli rezervasyona izin vermez.
İnsan incelemesi gerektiği hem sağlayıcı hem bütçe hata mesajında belirtilir.
Alarm listesi `budget.summary` sonucunda `guvenlik_blokajlari` alanındadır.

Gerçek maliyet rezervasyonu aşarsa mikro-USD defterine yukarı yuvarlanarak
tam tutar yazılır, rezervasyon tutarına kırpılmaz. Sağlayıcının bildirdiği
ondalık tutar da aşım alarmında metin olarak korunur. Önceden rezerve edilmiş
başka çağrının güvenli tamamlanması mevcut alarmı temizlemez.

İlk hata yakalama turundan sonra 8 yeni test ve güncellenen hata testleriyle
tüm takım **93/93** geçti (önceki 85 + yeni 8). Yeni testler farklı isteğin
timeout sonrası engellenmesini, okuma sırasında bağlantı kesilmesini, aşımı,
yeni Python sürecinde/döneminde/sağlayıcısında kalıcı blokajı, sonuçlandırma
yazma kilidiyle yarışan 8 rezervasyonun reddini ve otomatik alarm temizlenmemesini
kapsar. 429 ve 500 vakaları mevcut HTTP hata testine eklendi. Yalnız geçici
SQLite, sentetik anahtar ve sahte/engellenmiş HTTP kullanıldı.

Alarm kaydedilmeden önce gönderilmiş uzak istekler geriye dönük iptal
edilemez. Saklama ortamının kaybı veya DB'nin eski kopyadan geri yüklenmesi
bu yerel kalıcılık garantisinin dışındadır. Önceki orta/düşük denetim konuları
(fiyat/bağlam doğrulaması, takvim mutabakatı, dosya tabanlı tekrar engeli)
bu sınırlı görevde değiştirilmedi. Sağlayıcı hesabının kendi harcama sınırları
ayrıca gereklidir; gerçek çağrılar hâlâ kapalıdır.

## Tekrar gönderim koruması

Koşunun çalışma klasöründe `.openrouter-requests/<HTTP-gövdesi-SHA256>.request`
dosyası atomik, özel oluşturmayla alınır. Yalnız çağrı kimliği yazılır; istem
ve anahtar yazılmaz. Bütçe reddinde, HTTP öncesi bu işaret kaldırılır. Gönderim
sonrası hata, zaman aşımı veya başarıda kalır. Yeni süreç/sağlayıcı örneği aynı
isteği otomatik gönderemez; eşzamanlı aynı isteklerden yalnız biri geçer.
İşaretleri temizleyen otomasyon eklenmedi.

## Doğrulama

```powershell
.venv\Scripts\python -m unittest discover -s tests -p test_openrouter.py
.venv\Scripts\python -m unittest discover -s tests
```

İlk v1 geliştirmesinde 85 test geçti: önceki 65 + yeni 20. Yeni testlerde yalnız geçici
SQLite ve sentetik anahtar kullanıldı; DNS sahte, socket bağlantıları engelli.
Başarı, 401, 429, timeout, bozuk JSON, eksik/geçersiz maliyet, bütçe reddi,
eksik fiyat/bağlam, kapalı izin, gizli bilgi, yönlendirme, eşzamanlı tekrar,
yanlış model ve hatalı token değerleri sınandı. İlk test turu eksik sağlayıcı
nedeniyle başarısız oldu; iki ek olumsuz test de düzeltmeden önce hatayı yakaladı.
Mevcut PDF olumsuz örneklerinin pypdf tanı mesajları test başarısızlığı değildir.

Son SHA-256 karşılaştırmasında korunan 267 dosyadan yalnız bu görevin hedefi
olan `config/settings.example.toml` değişti; kalan 266 dosya aynı, korunan
alanlara yeni dosya eklenmedi. Canlı SQLite aynı özette ve hâlâ v2.
Dry Run, DB ve CLI kaynakları değişmedi. Yerel `config/settings.toml` yok;
örnek ayarlardaki `manual` ve kapalı ücretli çağrı kilidi doğrulandı.
Git HEAD hâlâ `a0907b15cfec1c72c341299a563eccab4ab4bb19`, stage alanı boş.
Önceden var olan araştırma dosyası değişiklikleri korunmuştur.

## Sınırlar ve sonraki tek adım

Fiyat ve bağlam doğrulama alanları operatörün doğru, güncel bilgisine dayanır;
metin doğrulama etiketi tek başına harici doğrulama kanıtı değildir. Yalnız
girdi/çıktı fiyatlı metin modeli desteklenir; çoklu ortam, web/araçlar, ek
ücretler ve sağlayıcı fiyatlandırma ihlalleri için mutlak harcama garantisi yoktur.
Model adının yanıtta farklı normalleştirilmesi güvenli ret yaratabilir.

Timeout kesin toplam süre değil, standart urllib socket zaman aşımıdır.
Süreç kesilmesi açık rezervasyon ve işaret bırakır. Tekrar engeli aynı koşu ve
aynı HTTP gövdesi içindir; farklı gövde veya başka koşu yeni istek sayılır.
Dosya sistemi/SQLite ile uzak servis arasında dağıtık transaction yoktur;
tam bir exactly-once veya sonuç kurtarma garantisi verilmez. Hata mutabakatı
ve işaret kaldırma insan incelemesi gerektirir; otomatik retry yoktur.

Sonraki tek öneri: gerçek çağrıları açmadan bu değişikliklerin kod ve bütçe
güvenliği incelemesini yapmak. Bu görevde commit/push yapılmaz.

### Denetim pilotu: A24 v2 (`a24-v2-or-1`) — 19 Kasım 2026

Tek gerçek denetim çağrısı `docs/deneme_denetim.py gonder` ile, audit-export paketi
`558dbe0deb53430019ab23211b0dded77cab13dbd98e00b537ee54c227f66551` üzerinden yapıldı
(model `qwen/qwen3-235b-a22b-2507`, endpoint `deepinfra/fp8`, `max_tokens` 4000;
sentezi yazan modelle aynı model ve mevcut istem).

- Sağlayıcı çağrısı tamamlandı, `finish_reason=stop`. Ham maliyet 0.0007219 USD;
  defter kaydı 722 mikro-USD (rezervasyon 25793).
- Model taslakta `Karar: gecti` yazdı; `check_audit_report` bu kararla `kritik`
  satırlar (1, 2, 4, 5) arasındaki çelişkiyi yakaladı. Paket kimliği eşleşti,
  ancak geçerli içerik kararı oluşmadı (`icerik_karari: null`).
- Arşivdeki Claude Code denetimiyle bilgi amaçlı karşılaştırmada Qwen'in 10
  bilinen sorunun hiçbirini yakalamadığı bildirildi (tüm iddialar `desteklendi`,
  düzeltme listesi boş, konum yorumu yok).
- Sonuç yalnız bu modele, bu isteme ve tek A24 koşusuna aittir; genellenmez.

Dosyalar (`C:\Users\W11'\Desktop\YBS-Yedekler\2026-11-19_a24-v2_denetim_paketi\`):
- Geçersiz taslak: `denetim_calismalari\a24-v2-or-1\denetim.GECERSIZ_INCELEME_GEREKIR.md`
  (koşu kaydı aynı dizinde `rapor.json`).
- Manuel (Claude Code, temiz bağlam) denetim raporu: `denetim_a24_v2_pilot.md`
  (`Karar: duzeltme`, `check_audit_report` geçerli).

Mevcut çalışma biçimi: denetim **manuel** yürütülür (temiz bağlamlı Claude Code
oturumu/alt ajanı). OpenRouter denetimi karar kaynağı olarak kullanılmaz.

Sonraki model karşılaştırması için kabul ölçütleri (aynı paket ve istemle):
1. Rapor `check_audit_report` geçer; `Denetlenen paket:` satırı beklenen kimlikle
   eşleşir; karar tablodaki sonuç/ciddiyet satırlarıyla tutarlıdır.
2. Yanlış yazar ve sayfa atıflarını (ör. veri yönetimi → Imhoff ve White, s. 4;
   Moore ile Alpar ve Schulz ayrımı) PDF sırası belirtilerek somut kaynak
   dayanağıyla yakalar.
3. Kaynakta dayanağı olmayan iddiaları (ör. teknik altyapı, daha geniş kitle,
   inovasyon) somut kaynak dayanağıyla `desteklenmedi`/`asiri_genelleme` olarak işaretler.

### İkinci denetçi denemesi: DeepSeek (`a24-v2-ds-2`) — 19 Kasım 2026

Aynı paket, istem ve `max_tokens` 4000 ile `deepseek/deepseek-v3.2`, endpoint
`gmicloud/fp8` (0.2088 / 0.3096 USD/Mtok, bağlam 163840; resmi endpoint verisi
2026-11-19; `discount: 0.28` alanı vardı). Yapılandırma yalnız bellekte, scratchpad'deki
sürümlenmemiş bir sarmalayıcıyla `deneme_denetim.send(llm=…, cfg=…)` üzerinden verildi;
Qwen ayarları değişmedi. `reasoning` alanı gönderilmedi (model düzeyi varsayılan
`default_enabled: false`; endpoint'e özel varsayılan yayınlanmamış). Gövde SHA-256
`c2972208c6fc53b614c90e3c91c2f58066eb5bb49efa62609567b4c2c65fae0f`, rezervasyon 35449 mikro-USD.

- `a24-v2-ds-1`: anahtar ortamda yoktu; HTTP, rezervasyon ve kilit oluşmadı (yalnız `rapor.json`).
- `a24-v2-ds-2`: çağrı gitti, `finish_reason=stop`, yanıt modeli eşleşti; ancak
  **14369 çıktı tokenı** döndü (`max_tokens` 4000, girdi 4156). Sağlayıcının üst sınır
  doğrulaması yanıtı reddetti; **metin saklanmadı**, rapor doğrulaması ve içerik kararı yok.
- Maliyet: ham 0.0053164152 USD, defter 5317 mikro-USD (rezervasyonun altında).
  Pilot DB'de ay toplamı 6039 mikro-USD. Bu gövdenin kilidi oluştu; aynı istek tekrar gönderilemez.
- Neden belirsiz: endpoint `max_tokens` sınırını uygulamamış görünüyor; akıl yürütme
  tokenları mı yoksa sınırın yok sayılması mı olduğu `completion_tokens_details`
  kaydedilmediği için ayırt edilemedi. Bu deneme DeepSeek'in denetim kalitesi hakkında
  bilgi vermez.

Sonuçlar ve sınırlar:
- Bütçe rezervasyonu çıktının `max_tokens` ile sınırlı kalacağını varsayar; bu endpoint bu
  varsayımı bozdu. Maliyet bu kez büyük girdi payı sayesinde rezervasyonun altında kaldı,
  ancak varsayım genel güvence sayılmamalı.
- Sağlayıcı, model/üst sınır doğrulamasını geçemeyen yanıtın metnini saklamaz (yalnız
  maliyet kaydı); ücreti ödenmiş metin kaybolabilir. Ayrı inceleme taslağı ancak kod
  değişikliğiyle mümkündür. (20 Kasım'da giderildi; aşağıya bakın. `a24-v2-ds-2` metni
  geriye dönük kurtarılamaz.)
- Çalışma biçimi değişmedi: içerik denetimi **manuel** yürütülür.

### Sağlayıcı reddinde inceleme taslağı — 20 Kasım 2026

`OpenRouterProvider.run()` maliyeti önceki gibi kaydeder; ret sırası, mesajlar, alarm ve
kilitler değişmedi. Yanıt `error` alanı içermiyorsa, geçerli JSON ise, tek `choice` ve boş
olmayan metin taşıyorsa, reddedildiğinde metin ayrı taslağa yazılır:

- Yalnız `finish_reason=length` hatası varsa: `<çıktı>.KESIK_INCELEME_GEREKIR.md` (mevcut yol).
- Diğer tüm ret yolları (maliyet alanı eksik, rezervasyon aşımı, model uyuşmazlığı, token
  değeri/üst sınır, rol, beklenmeyen `finish_reason`; `length` ile birlikte başka hata dahil):
  `<çıktı>.SAGLAYICI_RED_INCELEME_GEREKIR.md`, başlıkta doğrulama hata kodları.
- Taslak sentez/denetim çıktısı DEĞİLDİR. Anahtar ayıklanır; dosya üzerine yazılmadan (`x`)
  açılır. Yazma hatası veya mevcut dosya asıl reddi maskelemez (taslak adı kaydedilmez).
- Sonuç kaydına (`llm_cagri_sonucu:<id>`, şema aynı) `dogrulama_hatalari`, geçerliyse
  `reasoning_tokens` ve yazılan taslağın adı (`inceleme_taslagi`) eklenir. Akıl yürütme
  metni ve mesaj içeriği kaydedilmez. Token aşımı için yeni kalıcı alarm yoktur.
- `synthesis_run.py` ve iki deneme betiği, kesik/sağlayıcı ret taslağını `rapor.json`
  içinde bildirir; taslak metni konsola basılmaz.

## Resmi dayanaklar

- [API sözleşmesi ve max_tokens](https://openrouter.ai/docs/api_reference/overview)
- [Chat Completions kullanım ve cost alanları](https://openrouter.ai/docs/cookbook/administration/usage-accounting)
- [Parametre desteği, fallback ve fiyat tavanları](https://openrouter.ai/docs/guides/routing/provider-selection)
