# Şu ana kadar yaptıklarımız — 15 Kasım – 2 Aralık 2026

Bu belge projede bugüne kadar yapılan işleri tek yerde toplar. Önceki özetleri kapsar
(`durum-raporu-2026-11-24.md`, `proje-ozeti-2026-11-27.md`, `yapilanlar-2026-11-29.md`,
`yapilanlar-2026-11-30.md`). Ayrıntı gerektiğinde o belgelere bakılabilir.

Kaynaklar: git geçmişi (16 commit, son `1313fdc`), `docs/`, `work/`, `reports/` dosyaları ve
`python -m ybs_asistan status`. **Testler 2 Aralık'ta yeniden çalıştırıldı: 305 test, hepsi geçti (~34 sn).**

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
| 19–20 Kasım | Gerçek model denemeleri (A24 s. 4–6 sentezi, OpenRouter denetim pilotu; DeepSeek denetçi `max_tokens` sınırına takıldı). Reddedilen yanıtlar inceleme taslağı olarak saklanıyor. **İzole koşu** (Power BI veri kalitesi): v6 denetimden geçti, yayımlandı, wiki'ye bağlandı (ana depo dışında). |
| 24 Kasım | `ingest` komutu; denetim tablosundaki biçimsiz satırlar artık reddediliyor; durum raporu. |
| 27 Kasım | Ortak PDF kimlik doğrulaması (`pdf_kimlik.py`, `assess` + `fetch-extract`). **Koşu #1 uçtan uca tamamlandı:** ilk denetim `duzeltme`, revize sentez `gecti`; rapor `reports/2026-11-15/…` altında yayımlandı ve `wiki/`'ye işlendi. |
| 29 Kasım | Kod açıkları 3–5 kapatıldı (aşağıda). **Koşu #2 açıldı** ve tarandı. Testler 297 → 305. |
| 30 Kasım | Koşu #2: eleme v2, kullanıcı onayı, `fetch-extract`, sentez v1–v3 ve üç denetim paketi (aşağıda). |
| 2 Aralık | Testler yeniden çalıştırıldı (305/305) ve bu özet yazıldı. Kod değişikliği yok. |

---

## 3. 29 Kasım — Kapatılan kod açıkları (commit edilmedi)

- **Açık 3 — Kanıt grubu etiketleri SSBI'ye sabitti:** `render.py` içinde `EVIDENCE_GROUPS` eşlemesi;
  yeni etiketler `Doğrudan kanıt`, `Genel bağlam`, `Tanım/kuram`, `Kapsam dışı`.
- **Açık 4 — Koşu başlığı/paket sorusu için CLI yoktu:** `set-title <koşu> --title … --reason …`
  (gerekçe zorunlu, `stage_log`'a kayıt, paylaşılan konuda reddeder) ve `fetch-extract --soru "…"`.
- **Açık 5 — Süreç eki denetim bağına girmiyordu:** `audit-export --surec-eki <dosya>`; ekin SHA-256'sı
  paket kimliğine girer, ek verilmezse paket kimliği eskisiyle bayt bayt aynıdır.

---

## 4. Koşu #2 — Üretken YZ'ye güven ve kullanım niyeti

**Soru:** İş yerinde üretken yapay zekâ araçlarına duyulan güven, çalışanların kullanım niyetiyle nasıl ilişkilidir?
**Klasör:** `work/2026-11-29_uretken-yz-guven-kullanim-niyeti/`
**DB durumu:** `running`, son aşama `extracted`, sıradaki `synthesized`.

### 29 Kasım — Tarama ve ilk eleme
- 11 sorgu (OpenAlex + Crossref, TR + EN) → **485 tekil aday**.
- Ağsız uygunluk: 89 kayıt tek tek okundu; 50 kayda `enrich` + `check-pages`, ardından `assess`.
- İlk öneri (v1, `surumler/v1_ilk_eleme/`): 15 Dahil, 29 İnsana Sor, 441 Hariç.

### 30 Kasım — Onay ve çıkarım
- Kullanıcı kararı: **A115 Dahil, A234 Hariç** (A234'ün sonuç değişkeni kullanım niyeti değil).
- Eleme v2: 15 Dahil, 28 İnsana Sor, 442 Hariç.
- **Onay** (`onay.json`, `onay.md`): 15 kaynak —
  çekirdek A19, A64, A207, A216, A243, A378, A395, A417, A451, A483 · destekleyici A17, A115, A290 ·
  kuram A07, A399. A290 düşük güvenle; A07 ve A399 yalnız bağlam.
- **`fetch-extract`** (`work/paketler/2026-11-30_kosu2_onay-v1_fetch-extract/`):
  7 kaynak tam metin (A64, A115, A207, A378, A395, A399, A483; PDF hash + kimlik doğrulandı),
  8 kaynak yalnız özet.

### 30 Kasım — Sentez ve denetim döngüsü

| Sürüm | Denetim paketi | Paket kimliği (kısa) | Karar |
|---|---|---|---|
| Sentez v1 | `…_onay-v1_denetim/` | `232d8187…` | **`duzeltme`** — 4 önemli satır (A378 aracılık çelişkisi, A451'de varsayılan yolun bulgu gibi sunulması, yetenek inancı genellemesi, A399'un "yalnız bağlam" rolüne aykırı kullanımı) + 8 küçük düzeltme |
| Sentez v2 | `…_sentez-v2_denetim/` | `d15de45b…` | **`duzeltme`** — 1 önemli (Prasad vd. yılı 2025 → PDF künyesine göre 2026) + 3 küçük |
| Sentez v3 | `…_sentez-v3_denetim/` | — | Paket hazırlandı (`hazirlandi_denetlenmedi`); **denetim henüz yapılmadı** |

Denetimlerde kritik uydurma bulunmadı; tam metin kaynaklardaki sayısal iddiaların büyük çoğunluğu PDF
konumlarında birebir doğrulandı. Şüpheli (talimat benzeri) içerik saptanmadı.

### Koşu #2'nin kanıt sınırları (özet)
- Güvenin niyet/kullanım üzerindeki doğrudan etkisi çalışmalar arasında tutarsız.
- Çekirdek kanıt ağırlıkla kesitsel anket + PLS-SEM; nedensellik desteklenmez.
- 15 kaynaktan 8'i yalnız özetten okundu.
- OpenAlex 100 kayıt sınırı nedeniyle beş sorgu kesildi; Türkçe iş yeri sorgusu 0 sonuç verdi;
  DergiPark/TR Dizin bağlayıcısı yok.

---

## 5. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif → ingest tüm komutlar; yeni: `set-title`, `fetch-extract --soru`, `audit-export --surec-eki` |
| Panel | Salt okunur; dönem planı formları (`planstore.py`) |
| Testler | 305 test, hepsi geçiyor (2 Aralık) |
| Koşu #1 (SSBI) | Tamamlandı: denetim `gecti`, yayımlandı, wiki'de |
| Koşu #2 (üretken YZ güven) | Sentez v3 hazır; bağımsız denetimi bekliyor |
| İzole koşular (`YBS-Izole/`) | Power BI (v6 geçti, yayımlandı) ve `2026-11-24_bilgi-kalitesi_e410aa8` (bu özette incelenmedi) |
| 15 günlük plan | Taslak; onaylanmadı, başlatılmadı |
| Ücretli çağrı | Varsayılan kapalı; yalnız kontrollü denemelerde kullanıldı |

---

## 6. Açık noktalar

**Commit edilmemiş iş** (son commit `1313fdc`, 27 Kasım):
- Kod: `audit_export.py`, `cli.py`, `db.py`, `discovery/render.py`, `fetch_extract.py` ve beş test dosyası (açık 3–5).
- Koşu #1 yayını: `wiki/index.md`, koşu dosyaları; izlenmeyen `reports/2026-11-15/`, `wiki/raporlar/`.
- Koşu #2 klasörü ve paketleri, `docs/` altındaki özet belgeleri, `plans/donemler/`, `.claude/launch.json`.
- Depo kökünde izlenmeyen `YBS-Gelistirme/` (worktree'ler: `audit-report-fix`, `ingest`, `pdf-kimlik`),
  `YBS-Izole/`, `YBS-Yedekler/` klasörleri — git'e girmemeli; `.gitignore` kararı gerekiyor.

**Bekleyen işler:**
1. Koşu #2 sentez v3'ün **temiz bağlamda bağımsız denetimi** → `gecti` ise `publish` + `ingest`.
2. Koşu #2'de açık kalan kararlar: 28 İnsana Sor (öncelik-1 A77, A478, A481) ve 10 öğretmen örneklemli kayıt.
3. `render.py`'deki iki SSBI kalıntısı: sabit `kaynak_inceleme.md` başlığı ("koşu #1, v2") ve
   "çekirdek SSBI" rol etiketleri.
4. `publish` süreç ekini `reports/` altına kopyalamıyor.
5. İzole Power BI koşusunun eski DB başlığı (`set-title` ile düzeltilebilir).
6. Boş `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` klasörü (silinecekse onayla).
7. 15 günlük planın onayı ve başlangıç tarihi (zamanlama yalnız açık istekle).
