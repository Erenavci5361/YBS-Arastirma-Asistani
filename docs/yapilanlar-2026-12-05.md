# Nerede kaldık? — 15 Kasım – 5 Aralık 2026

Bu belge projede bugüne kadar yapılanları ve **en son nerede kalındığını** tek yerde toplar. Önceki özetleri
kapsar (`yapilanlar-2026-12-03.md` ve öncesi); ayrıntı için onlara bakılabilir.

Kaynaklar: git geçmişi (17 commit, son `9b81e56`, 3 Aralık), `work/`, `work/paketler/`, `reports/`, `wiki/`
dosyaları ve `python -m ybs_asistan status`. **Testler 5 Aralık'ta çalıştırıldı: 310 test, hepsi geçti (~17 sn).**

---

## 1. Kısaca: en son nerede kaldık?

> **Koşu #3 (YZ destekli karar vermede uygun güvenme)** sentez aşamasında.
> Sentez taslağı **v2**, 3 Aralık'ta temiz bağlamda denetlendi → karar **`duzeltme`** (7 madde, 1'i önemli).
> **Sıradaki adım:** bu 7 düzeltmeyle **sentez v3** yazmak, yeni denetim paketi çıkarıp bağımsız denetime
> göndermek; `gecti` gelirse `publish` + `ingest`.

DB durumu: koşu #3 `running`, son aşama `approved`, sıradaki `fetched` (çıkarım dosyaları üretildi ama
aşama DB'de henüz ilerletilmemiş görünüyor — devam ederken `resume-research` ile kontrol edilmeli).

---

## 2. Projenin amacı

Her gün tek bir YBS konusu için hakemli literatürü tarayan ve **Türkçe, APA 7, 3–4 sayfalık, kaynaklı bir
sentez** üreten, yerelde çalışan araştırma asistanı. İleride VPS'ye taşınacak.

```
konu → sorgu planı → kaynak keşfi → eleme (insan onayı) → tam metin/özet çıkarımı
     → sentez → atıf kontrolü → BAĞIMSIZ denetim → yayın (reports/) → wiki
```

İlkeler: uydurma yok · `raw/` dokunulmaz · ücretli çağrı varsayılan kapalı (`manual`) ·
denetçi sentezleyiciden ayrı, temiz bağlamda çalışır.

---

## 3. Zaman çizelgesi

| Tarih | Ne yapıldı |
|---|---|
| 15 Kasım | Motor iskeleti (SQLite durum makinesi + `resume`, bir-kez-yaz `rawstore`), OpenAlex/Crossref/DOAJ anahtarsız keşif, proje skill'leri, salt okunur panel v4, 15 günlük plan taslağı, bütçe koruması, ağsız dry run. Koşu #1 taraması (211 kayıt). |
| 16 Kasım | OpenRouter sağlayıcısı v1 (tek istek, fiyat tavanı, tekrar gönderim kilidi), kalıcı bütçe güvenliği, ağsız sentez paketi (SHA-256 manifest, yapısal atıf kontrolü). |
| 17 Kasım | `onay.json`, `fetch-extract`, `audit-export`, yayın kapıları, `run-pipeline --plan`, `synthesis-run`, pipeline simülasyonu, bağlam politikası. |
| 19–20 Kasım | Gerçek model denemeleri (A24 sentezi, OpenRouter denetim pilotu). İzole Power BI koşusu v6 denetimden geçti (ana depo dışında). |
| 24 Kasım | `ingest` komutu; denetimde biçimsiz tablo satırları reddediliyor. |
| 27 Kasım | Ortak PDF kimlik doğrulaması. **Koşu #1 tamamlandı** (`gecti`, yayımlandı, wiki'de). |
| 29 Kasım | Kod açıkları 3–5 kapatıldı (commit edilmedi). Koşu #2 açıldı ve tarandı (485 aday). |
| 30 Kasım | Koşu #2: onay (15 kaynak), çıkarım, sentez v1–v3. |
| 2 Aralık | **Koşu #2 tamamlandı** (v3 `gecti`, yayımlandı, wiki'de). Koşu #3 açıldı, tarandı (343 kayıt), elendi (v5). |
| 3 Aralık | `discover --sorgu` commit'i. Koşu #3: kullanıcı onayı, `fetch-extract`, sentez v1 → denetim `duzeltme`, sentez v2 + süreç eki → denetim `duzeltme`. |
| 5 Aralık | Testler çalıştırıldı (310/310) ve bu özet yazıldı. Kod değişikliği yok. |

---

## 4. 3 Aralık'tan bu yana yapılanlar (önceki özette olmayanlar)

### Kod — `discover --sorgu` (commit `9b81e56`)
- `discover <koşu> --sorgu <kimlik>`: yalnız seçilen sorgu ağa gider; diğerleri yalnız geçerli önbellekten gelir,
  önbelleği olmayanlar ağa gitmeden "KAPSAM DIŞI" kaydedilir. `--force` yalnız seçilen sorguya uygulanır.
- Seçilen sorgu hata verirse çıkış kodu 1; tarama kaydı yine yazılır. Parametresiz davranış değişmedi.
- Amaç: koşu #3'te bütçe yüzünden çalışmayan O05'i ileride tek başına çalıştırabilmek. (Henüz çalıştırılmadı.)

### Koşu #3 — onay (3 Aralık)
- Kullanıcı v5'teki **15 kaynağı** onayladı ve O03–O05'in çalışmamasını **tarama kapsamı sınırı** olarak kabul etti
  (`onay.md`, `onay.json`). Onaydan sonra koşu geri açılamaz.
  - Çekirdek (7): A15, A28, A64, A124, A149, A231, A267
  - Destekleyici (5): A04, A38, A92, A209, A263
  - Kuram (3): A01, A241, A309
- Kullanım: 9 `kullanildi`; A04, A263 `kullanildi_dusuk_guven`; A01, A38, A241, A309 `kullanildi_yalniz_baglam`.
- 56 İnsana Sor kaydı açık kaldı (öncelik-1 A12 ve A108 bu turda eklenmedi).
- Not: A28'in tam metni/Ek Tablo 1'i `raw/` içinde kayıtlı değil → sentezde yalnız özet düzeyinde kullanılıyor.

### Koşu #3 — çıkarım
- Paket: `work/paketler/2026-12-03_kosu3_onay-v1_fetch-extract/`
- **2 tam metin** (A01, A38 — ikisi de yalnız bağlam rolünde), **13 yalnız özet**. Çekirdek kaynakların hepsi özetten.

### Koşu #3 — sentez ve denetim döngüsü

| Sürüm | Denetim paketi | Karar | Özet |
|---|---|---|---|
| Sentez v1 | `2026-12-03_kosu3_denetim-v1/` | **`duzeltme`** | Kritik yok; 1 önemli satır `kismen`. Uydurma kaynak/sayı/konum hatası yok; A28 ve A124 sayıları özetlerle birebir. Nedensellik dili, YBS'ye aktarım uyarısı vb. küçük düzeltmeler. |
| Sentez v2 (+ `surec_eki_v2.md`) | `2026-12-03_kosu3_denetim-v2/` (paket `af6660d9…6ae6`) | **`duzeltme`** | Kritik yok. 7 düzeltme maddesi (aşağıda). |
| Sentez v3 | — | **Yazılmadı** | Sıradaki adım. |

**Denetim v2'nin istediği düzeltmeler** (hepsi mevcut özetlerle yapılabilir; yeni kaynak/ağ gerekmez):
1. **(önemli)** Han (2026, A124) "güvenme düzeyi farkı"nın üçüncü örneği gibi sunulmamalı; güven ile hatalı öneriyi
   kabul arasındaki ilişki olarak ayrı anlatılmalı.
2. A28 aracılık cümlesi: dolaylı etki pozitif; doğrudan etki özette raporlanmamış.
3. Tıbbi deneyim cümlesine "aracı değişken özette belirtilmemiştir" eklenmeli.
4. A267: önerilerin katılımcının ilk kararıyla çeliştiği koşul ve "insan uzman danışmana kıyasla" tabanı yazılmalı.
5. YBS çıkarımında "güveni artırmaktan çok" karşıtlığı A124'e atfedilmemeli; "kaynaklar" tekile çevrilmeli.
6. Cao (A04): "etkilediğini" → "ilişkili bulunduğunu"; "ölçülmemektedir" → "özette YZ'ye güven ölçümü raporlanmamıştır".
7. `dolayli` hakem etiketi sözleşmedeki üçlüye (`belirsiz` + kanıt türü) eşlenmeli ya da fark tek cümleyle açıklanmalı.

---

## 5. Araştırma koşularının durumu

| Koşu | Konu | Durum |
|---|---|---|
| #1 | Self-servis iş zekâsı ve karar verme | **Tamamlandı** — `gecti`; `reports/2026-11-15/…`, wiki'de |
| #2 | Üretken YZ'ye güven ve kullanım niyeti | **Tamamlandı** — v3 `gecti`; `reports/2026-11-29/…`, wiki'de |
| #3 | YZ destekli karar vermede uygun güvenme | **Sentez v3 bekliyor** — v1 ve v2 denetimleri `duzeltme` |
| İzole | Power BI veri yenilemede veri kalitesi | Tamamlandı (ana depo dışında, `YBS-Izole/`) |

---

## 6. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif → ingest tüm komutlar; son eklenen `discover --sorgu` |
| Panel | Salt okunur; dönem planı formları |
| Testler | 310 test, hepsi geçiyor (5 Aralık) |
| Yayımlanmış rapor (ana depo) | 2 (koşu #1 ve #2) |
| 15 günlük plan | Taslak; onaylanmadı, başlatılmadı |
| Ücretli çağrı | Varsayılan kapalı |

---

## 7. Açık noktalar ve bekleyen işler

**Sıradaki iş (öncelikli):**
1. **Koşu #3 sentez v3** — denetim v2'nin 7 maddesini uygula → `audit-export` (+ `--surec-eki`) → temiz bağlamda
   denetim → `gecti` ise `publish` + `ingest`. Önce DB aşamasının (`approved` → `fetched`) durumu kontrol edilmeli.

**Commit edilmemiş iş** (son commit `9b81e56`):
- Kod: `audit_export.py`, `cli.py`, `db.py`, `discovery/render.py`, `fetch_extract.py` ve beş test dosyası
  (29 Kasım açık 3–5 düzeltmeleri).
- Yayınlar: `reports/2026-11-15/`, `reports/2026-11-29/`, `wiki/raporlar/`, `wiki/index.md`.
- Koşu klasörleri (`work/2026-11-29_…`, `work/2026-12-02_…`), koşu #1 dosyaları, `docs/` özetleri,
  `plans/donemler/`, `.claude/launch.json`.
- Depo kökündeki `YBS-Gelistirme/`, `YBS-Izole/`, `YBS-Yedekler/` git'e girmemeli; `.gitignore` kararı gerekiyor.

**Diğer bekleyenler:**
2. Koşu #3'te O05 sorgusu (`discover 3 --sorgu O05`) — koşu onaylandığı için artık bu koşuya eklenemez;
   ancak gelecekteki bir koşu/ek tarama için kullanılabilir.
3. Koşu #3'te 56 İnsana Sor kaydı (A12, A108 dahil) açık.
4. `render.py`'deki SSBI kalıntıları (sabit `kaynak_inceleme.md` başlığı, "çekirdek SSBI" rol etiketleri).
5. `publish` süreç ekini `reports/` altına kopyalamıyor.
6. İzole Power BI koşusunun eski DB başlığı (`set-title` ile düzeltilebilir).
7. Boş `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` klasörü (silinecekse onay gerekir).
8. 15 günlük planın onayı ve başlangıç tarihi (zamanlama yalnız açık istekle).
