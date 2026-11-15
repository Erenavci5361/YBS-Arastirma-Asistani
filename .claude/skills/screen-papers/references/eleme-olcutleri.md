# Eleme ölçütleri ve eleme.json şeması

Kaynak: `promptcontract.md` §2 ve `src/ybs_asistan/discovery/render.py` (`CRITERIA`, `render_screening`).
Çalışan örnek: `work/2026-11-15_self-servis-is-zekasi-karar-verme/eleme.json` (30 karar).

## Karar ölçütleri
| Karar | Koşul |
|---|---|
| `dahil` | En az bir alt boyuta doğrudan katkı + hakemli dergi + hakem `dogrulandi` veya `dolayli` |
| `insana_sor` | İçerik ilgili ama hakem `belirsiz`, yayın yeri/üst veri tutarsız ya da yalnız künye |
| `haric` | Konu dışı; kitap/tez/depo raporu; üst veri tutarsız; özette karar sonucuna dair içerik yok |

Ek kurallar:
- Derleme/meta-analiz: `derleme: true`; birincil çalışma sayısına katılmaz, bağlam olarak kullanılır.
- 2015 öncesi temel kaynak: `temel: true`; yalnız tanım/kavramsal çerçeve için.
- `yalnizca_kunye` kaynak bulgu dayanağı olamaz (en fazla İnsana Sor).
- Genel BI çalışması SSBI sorusunda kullanılabilir ama genelleme sınırı `gerekce` içinde yazılır.

## eleme.json kaydı
```json
{"aday_no": "A14", "karar": "insana_sor", "oncelik": 1,
 "gerekce": "… (özete göre) … Hakem kanıtı bulunamadı.",
 "not": "Hakem süreci dergi sayfasından teyit edilirse Dahil'e alınmalı.",
 "alt_soru": ["kalite", "okuryazarlik"], "temel": false, "derleme": false}
```
`alt_soru` değerleri (koşu #1): `hiz`, `kalite`, `ozerklik`, `okuryazarlik`, `yonetisim`, `tanim`.
Konu değişince alt boyutları araştırma sorusundan yeniden türet.
`oncelik`: yalnız `insana_sor` için; 1 = en doğrudan ilgili.
