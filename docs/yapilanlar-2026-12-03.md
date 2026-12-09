# Şu ana kadar yaptıklarımız — 15 Kasım – 3 Aralık 2026

Bu belge projede bugüne kadar yapılan işleri tek yerde toplar ve önceki özetlerin hepsini kapsar
(`durum-raporu-2026-11-24.md`, `proje-ozeti-2026-11-27.md`, `yapilanlar-2026-11-29.md`,
`yapilanlar-2026-11-30.md`, `yapilanlar-2026-12-02.md`). Ayrıntı için o belgelere bakılabilir.

Kaynaklar: git geçmişi (16 commit, son `1313fdc`), `docs/`, `work/`, `reports/`, `wiki/` dosyaları ve
`python -m ybs_asistan status`. **Testler 3 Aralık'ta yeniden çalıştırıldı: 305 test, hepsi geçti (~24 sn).**

---

## 1. Projenin amacı

Her gün tek bir YBS konusu için hakemli literatürü tarayan ve **Türkçe, APA 7, 3–4 sayfalık, kaynaklı
bir sentez** üreten, yerelde çalışan araştırma asistanı. İleride VPS'ye taşınacak.

```
konu → sorgu planı → kaynak keşfi → eleme (insan onayı) → tam metin/özet çıkarımı
     → sentez → atıf kontrolü → BAĞIMSIZ denetim → yayın (reports/) → wiki
```

İlkeler: uydurma yok · `raw/` dokunulmaz · ücretli çağrı varsayılan kapalı (`manual`) ·
denetçi sentezleyiciden ayrı, temiz bağlamda çalışır.

---

## 2. Zaman çizelgesi

| Tarih | Ne yapıldı |
|---|---|
| 15 Kasım | Motor iskeleti (SQLite durum makinesi + `resume`, bir-kez-yaz `rawstore`), OpenAlex/Crossref/DOAJ anahtarsız keşif, proje skill'leri (`academic-search`, `screen-papers`, `resume-research`), salt okunur panel v4, 15 günlük plan taslağı, bütçe koruması ve ağsız dry run. **Koşu #1 (SSBI)** taraması: 211 kayıt. |
| 16 Kasım | OpenRouter sağlayıcısı v1 (tek istek, fiyat tavanı, tekrar gönderim kilidi), kalıcı bütçe güvenliği, ağsız sentez paketi (`synthesis-preview/export/check`, SHA-256 manifest, yapısal atıf kontrolü). |
| 17 Kasım | `onay.json`, `fetch-extract`, `audit-export` (paket kimliği), yayın kapıları, `run-pipeline --plan`, `synthesis-run`, pipeline simülasyonu, bağlam politikası. |
| 19–20 Kasım | Gerçek model denemeleri (A24 sentezi, OpenRouter denetim pilotu; DeepSeek denetçi `max_tokens` sınırına takıldı). Reddedilen yanıtlar inceleme taslağı olarak saklanıyor. **İzole koşu** (Power BI veri kalitesi): v6 denetimden geçti (ana depo dışında). |
| 24 Kasım | `ingest` komutu; denetim tablosundaki biçimsiz satırlar reddediliyor; durum raporu. |
| 27 Kasım | Ortak PDF kimlik doğrulaması (`pdf_kimlik.py`). **Koşu #1 tamamlandı:** ilk denetim `duzeltme`, revize sentez `gecti`; yayımlandı ve wiki'ye işlendi. |
| 29 Kasım | Kod açıkları 3–5 kapatıldı (aşağıda). **Koşu #2 açıldı** ve tarandı (485 aday). Testler 297 → 305. |
| 30 Kasım | Koşu #2: eleme v2, kullanıcı onayı (15 kaynak), `fetch-extract`, sentez v1–v3; v1 ve v2 denetimleri `duzeltme`. |
| 2 Aralık | **Koşu #2 tamamlandı:** sentez v3 temiz bağlamda denetlendi → `gecti`; yayımlandı ve wiki'ye işlendi. **Koşu #3 açıldı**, tarandı ve elendi (onay bekliyor). |
| 3 Aralık | Testler yeniden çalıştırıldı (305/305) ve bu özet yazıldı. Kod değişikliği yok. |

---

## 3. Kod tarafında yapılanlar

### Ana bileşenler (commit edilmiş, 15–27 Kasım)
- **Motor** (`src/ybs_asistan/`): keşif → eleme → onay → çıkarım → sentez → denetim → yayın → ingest.
- **Panel** (`src/ybs_panel/`): salt okunur; dönem planı formları (`planstore.py`).
- **Güvenlik:** bütçe koruması, ücretli çağrı varsayılan kapalı, tekrar gönderim kilidi, paket hash bağı,
  yayın kapısı, PDF kimlik doğrulaması.

### 29 Kasım — Kapatılan açıklar (commit edilmedi)
- **Açık 3:** Kanıt grubu etiketleri SSBI'ye sabitti → `render.py` içinde `EVIDENCE_GROUPS`
  (`Doğrudan kanıt`, `Genel bağlam`, `Tanım/kuram`, `Kapsam dışı`).
- **Açık 4:** `set-title <koşu> --title … --reason …` (gerekçe zorunlu, `stage_log` kaydı) ve
  `fetch-extract --soru "…"`.
- **Açık 5:** `audit-export --surec-eki <dosya>`; ekin SHA-256'sı paket kimliğine girer, ek verilmezse
  paket kimliği eskisiyle aynıdır.

---

## 4. Araştırma koşuları

### Koşu #1 — Self-servis iş zekâsı ve karar verme · **Tamamlandı**
- 211 kayıt değerlendirildi; onayla 5 kaynak kullanıldı.
- Denetim: ilk sürüm `duzeltme`, revize sentez **`gecti`** (26 iddia satırı; 24 destekli, 2 kısmen).
- Yayın: `reports/2026-11-15/self-servis-is-zekasi-karar-verme/` · Wiki: `wiki/raporlar/2026-11-15_…md`
- Sınır: doğrudan SSBI kanıtı sınırlı; ana çıkarımlar büyük ölçüde tek çalışmaya dayanıyor.

### Koşu #2 — Üretken YZ'ye güven ve kullanım niyeti · **Tamamlandı**
- 11 sorgu → 485 aday; eleme v2: 15 Dahil, 28 İnsana Sor, 442 Hariç.
- Onay: 15 kaynak (10 çekirdek, 3 destekleyici, 2 kuram); 7 tam metin, 8 yalnız özet.
- Denetim döngüsü: sentez v1 `duzeltme` → v2 `duzeltme` (Prasad vd. yılı 2025 → 2026) →
  **v3 `gecti`** (paket `c026c92d…c6b6`); engelleyici düzeltme yok, 2 isteğe bağlı küçük öneri.
- Yayın: `reports/2026-11-29/uretken-yz-guven-kullanim-niyeti/` · Wiki: `wiki/raporlar/2026-11-29_…md`
- Sınır: güvenin niyete etkisi çalışmalar arasında tutarsız; kanıt ağırlıkla kesitsel anket + PLS-SEM.

### Koşu #3 — YZ destekli karar vermede uygun güvenme · **Onay bekliyor**
- **Soru (kullanıcı onayıyla daraltıldı):** YZ destekli karar görevlerinde kullanıcıların YZ'ye duyduğu
  güven, doğru önerileri kabul etme ve hatalı önerileri reddetme davranışlarıyla nasıl ilişkilidir?
  İkincil bulgular: alan uzmanlığı, kişinin kendi kararına güveni.
- Havuz: **343 tekil kayıt**. Eleme beş sürümden geçti (`surumler/v1…v4`, güncel v5).
- **Öneri (v5): 15 Dahil** (7 çekirdek: A28, A124, A15, A64, A231, A267, A149; 5 destekleyici; 3 kuram),
  **56 İnsana Sor** (2 öncelik-1), **272 Hariç**.
- A313 tam metinden incelendi (Çince makale; künye elle doğrulandı; doğru/hatalı öneri ayrımı raporlanmıyor).
- **Kapsam sınırı:** O03, O04, O05 OpenAlex sorguları çalışmadı (günlük bütçe eşiği). Ana kombinasyon yalnız
  Crossref C06 ile tarandı; eksik kalan çalışma olabilir.
- DB durumu: `waiting_human`, son aşama `screened`, sıradaki `approved` — **`approve` kullanıcıya ait.**

### İzole koşular (`YBS-Izole/`, ana depo dışında)
- Power BI veri yenilemede veri kalitesi: v6 denetimden geçti, yayımlandı.
- `2026-11-24_bilgi-kalitesi_e410aa8`: bu özette incelenmedi.

---

## 5. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif → ingest tüm komutlar; yeni: `set-title`, `fetch-extract --soru`, `audit-export --surec-eki` |
| Panel | Salt okunur; dönem planı formları |
| Testler | 305 test, hepsi geçiyor (3 Aralık) |
| Yayımlanmış rapor (ana depo) | **2** — Koşu #1 ve Koşu #2, ikisi de denetimden `gecti` |
| Koşu #3 | Eleme önerisi (v5) hazır; insan onayı bekliyor |
| 15 günlük plan | Taslak; onaylanmadı, başlatılmadı |
| Ücretli çağrı | Varsayılan kapalı; yalnız kontrollü denemelerde kullanıldı |

---

## 6. Açık noktalar

**Commit edilmemiş iş** (son commit `1313fdc`, 27 Kasım):
- Kod: `audit_export.py`, `cli.py`, `db.py`, `discovery/render.py`, `fetch_extract.py` ve beş test dosyası (açık 3–5).
- Yayınlar: `reports/2026-11-15/`, `reports/2026-11-29/`, `wiki/raporlar/`, `wiki/index.md`.
- Koşu klasörleri (`work/2026-11-29_…`, `work/2026-12-02_…`), `docs/` özetleri, `plans/donemler/`, `.claude/launch.json`.
- Depo kökünde izlenmeyen `YBS-Gelistirme/`, `YBS-Izole/`, `YBS-Yedekler/` — git'e girmemeli; `.gitignore` kararı gerekiyor.

**Bekleyen işler:**
1. **Koşu #3:** 15 Dahil önerisinin onayı (`approve`) ve 56 İnsana Sor kaydına karar; ardından
   `fetch-extract --soru`, sentez, bağımsız denetim, yayın.
2. Koşu #3'te bütçe yenilenince eksik OpenAlex sorgusu: `reopen 3 --to planned` + `discover 3` (önce O05).
3. `render.py`'deki SSBI kalıntıları: sabit `kaynak_inceleme.md` başlığı ve "çekirdek SSBI" rol etiketleri
   (Koşu #3'te de tarihsel adlar kullanılıyor).
4. `publish` süreç ekini `reports/` altına kopyalamıyor.
5. İzole Power BI koşusunun eski DB başlığı (`set-title` ile düzeltilebilir).
6. Boş `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` klasörü (silinecekse onay gerekir).
7. 15 günlük planın onayı ve başlangıç tarihi (zamanlama yalnız açık istekle).
