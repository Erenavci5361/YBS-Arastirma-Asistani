# Eleme ölçütleri ve dosya şemaları

Kaynak: `promptcontract.md` §2, `src/ybs_asistan/discovery/assess.py` (`RULES`, `suggest`), `render.py` (`render_review`).
Çalışan örnek: `work/2026-11-15_self-servis-is-zekasi-karar-verme/` (211 kayıt, v2).

## 1) uygunluk.json — eleyici yazar, AĞ ÇAĞRISI ÖNCESİ, yalnız künye + özet
```json
{"kayitlar": {"A40": {"grup": "dogrudan_ssbi", "uygunluk": "yuksek", "dayanak": "baslik_ozet",
  "alt_soru": ["ozerklik", "yonetisim"], "gerekce": "… (özete göre)."}}}
```
- `grup`: `dogrudan_ssbi` (SSBI/self-servis analitiği inceliyor) · `genel_bi` (genel BI; yalnız bağlam) ·
  `kuramsal` (tanım, taksonomi, kavramsal çerçeve) · `kapsam_disi`.
- `uygunluk`: `yuksek` / `orta` / `dusuk` / `yok` / `belirsiz` (özet yoksa veya geçersizse).
- `dayanak`: `baslik_ozet` · `yalniz_baslik` · `ozet_gecersiz` (başlıkla uyumsuz, başka çalışmaya ait, anahtar kelime listesi).
- Genel BI bulgusu SSBI bulgusu gibi yazılmaz; derleme/SLR gerekçede belirtilir.

## 2) Kural tabanlı öneri (`assess`, deterministik)
K1 uygunluk düşük/yok → Hariç · K2 özet yok/geçersiz → İnsana Sor · K3 tez/kitap/rapor/depo → Hariç (tür belirsiz →
İnsana Sor) · K4 konferans bildirisi → İnsana Sor · K5 dergi + hakem `dogrulandi`/`dolayli` → Dahil (doğrudan SSBI;
genel BI yalnız yüksek; kuramsal) · K5b hakem dayanağı yalnız derginin kendi beyanı → yalnız doğrudan SSBI-yüksek Dahil ·
K6 dergi + hakem `belirsiz` → İnsana Sor.

## 3) eleme.json — her kayıt (kural dışı karar gerekçeyle yazılır, `kural: "eleyici"`)
```json
{"aday_no": "A40", "karar": "dahil", "kural": "K5", "rol": "cekirdek_ssbi", "kanit_grubu": "dogrudan_ssbi",
 "uygunluk": "yuksek", "dayanak": "baslik_ozet", "alt_soru": ["ozerklik"], "gerekce": "…", "not": "…",
 "gecmis": [{"tarih": "…", "eski_karar": "haric", "eski_gerekce": "…", "yeni_karar": "insana_sor", "neden": "…"}]}
```
- `rol` (Dahil): `cekirdek_ssbi` · `destekleyici_ssbi` · `tanim_kuram` · `baglam_genel_bi`.
- `oncelik` (İnsana Sor): 1 = yüksek uygunluk, 2 = orta/kapsam kararı, 3 = özet yok/geçersiz.
- **Geçmiş silinmez:** karar değişince eski karar + eski gerekçe `gecmis`e eklenir; önceki sürümün dosyaları
  `work/<run>/surumler/<sürüm>/` altına kopyalanır.
- `alt_soru` değerleri (koşu #1): `hiz`, `kalite`, `ozerklik`, `okuryazarlik`, `yonetisim`, `tanim`.
