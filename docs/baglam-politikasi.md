# Sağlayıcı-taraflı bağlam politikası (ayrı, varsayılan kapalı)

Kontrol tarihi: 2026-11-17. Kod: `tokencheck.provider_side_policy`, `tokencheck.gate`, `providers/openrouter.py`.

## Ne değildir
Yerel token sayımı **iddia etmez**: kesin sayım, kanıtlanmış üst sınır veya tahmin üretmez. Kesin-sayım politikası
(`[llm.tokenizer]` + `COUNTERS`) aynen sürer; bir model için `tokenizer` tanımı varsa yalnız o karar verir, iki
politika birlikte tanımlıysa istek reddedilir. Politika kaydı olmayan her modelde token engeli devam eder.

## Dayanak (resmi belgeler)
- Sıkıştırmayı kapatma — [Message Transforms](https://openrouter.ai/docs/features/message-transforms), giriş notu:
  `plugins: [{"id": "context-compression", "enabled": false}]`. Aynı sayfa: sıkıştırma kapalıyken bağlam aşılırsa
  "the request will fail with an error message". 8k üstü bağlamda varsayılan belgelenmemiş; bu yüzden alan her
  istekte açıkça gönderilir. Belgelenmemiş `transforms` alanı bu politikada gönderilmez.
- Bağlam hatası — [Errors](https://openrouter.ai/docs/api-reference/errors): `context_length_exceeded` → HTTP 400.
- Endpoint kısıtı — [Provider Routing](https://openrouter.ai/docs/features/provider-routing), "Targeting Specific
  Provider Endpoints": varyantlı slug (`deepinfra/fp8`) `order`, `only`, `ignore` alanlarında geçerli; temel slug
  tüm varyantları kapsar, bu yüzden politika varyantlı slug ister. `allow_fallbacks: false`, `require_parameters: true`.
- Endpoint kaydı — `https://openrouter.ai/api/v1/models/<model>/endpoints` (bağlam, max_completion_tokens, fiyat).

## Davranış
- Gövde: `provider.only=[endpoint]`, fallback kapalı, `max_price` tavanları, sıkıştırma kapalı. Tam gövde tekrar
  kilidinin (SHA-256) girdisidir.
- Rezervasyon değişmez: bağlam penceresinin tamamı girdi + `max_tokens` çıktı. Politika bağlamı fiyat kaydındaki
  `context_window_tokens` ile, `max_tokens` endpoint çıktı sınırıyla eşleşmezse reddedilir.
- HTTP 400 dahil her HTTP hatası, timeout ve eksik maliyet: `maliyet_belirsiz` + kalıcı blokaj; sıfır maliyet
  sayılmaz, içerik kırpılmaz, otomatik tekrar yok.

## Çözülmemiş sınırlar
- Yanıt şemasında hizmet veren sağlayıcıyı bildiren alan belgelenmemiştir; endpoint uyumu yanıttan doğrulanamaz.
  Kısıt yalnız `only` + fallback kapalı ile sağlanır. `model` alanı uyuşmazlığı mevcut kuralla yayımlanmaz.
- Sağlayıcının sohbet şablonu ve ek token gideri belgelenmemiştir (bu yüzden yerel sayım yapılmaz).
- `only` ile listelenen endpoint hizmet veremezse hata mı döneceği yalnız `order` için belgelenmiştir.

## Ayar biçimi (örnek; ayar dosyasına otomatik eklenmez)
```toml
[llm.baglam_politikasi."qwen/qwen3-235b-a22b-2507"]
politika = "saglayici_baglam_hatasi"
etkin = true
model = "qwen/qwen3-235b-a22b-2507"
endpoint = "deepinfra/fp8"
endpoint_baglam_siniri = 262144
endpoint_max_cikti = 16384
endpoint_dogrulama = "2026-11-17, https://openrouter.ai/api/v1/models/qwen/qwen3-235b-a22b-2507/endpoints"
sikistirma_kapatma_dogrulama = "2026-11-17, https://openrouter.ai/docs/features/message-transforms giriş notu"
baglam_hatasi_dogrulama = "2026-11-17, https://openrouter.ai/docs/api-reference/errors context_length_exceeded=400"
```
