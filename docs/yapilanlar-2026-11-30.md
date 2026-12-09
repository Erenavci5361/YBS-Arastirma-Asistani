# Şu ana kadar yaptıklarımız — 15–30 Kasım 2026

Bu belge projede bugüne kadar yapılan her şeyi tek yerde toplar. 15–29 Kasım arası ayrıntılı olarak
`docs/yapilanlar-2026-11-29.md` içindedir; burada kısaca özetlenir. 29 Kasım akşamı yapılan işler (3., 4. ve 5.
kod açıkları ve Koşu #2 pilotu) ayrıntılı yazılmıştır.

Durum (30 Kasım): **305 test, hepsi geçiyor.** Son commit `1313fdc`; aşağıdaki kod değişikliklerinin hiçbiri
commit edilmedi.

---

## 1. Projenin amacı

Her gün tek bir YBS konusu için hakemli literatürü tarayan ve **Türkçe, APA 7, 3–4 sayfalık, kaynaklı bir sentez**
üreten yerel araştırma asistanı. İleride VPS'ye taşınacak.

```
konu → sorgu planı → kaynak keşfi → eleme (insan onayı) → tam metin/özet çıkarımı
     → sentez → atıf kontrolü → BAĞIMSIZ denetim → yayın (reports/) → wiki
```

İlkeler: uydurma yok · `raw/` dokunulmaz · ücretli çağrı varsayılan kapalı · denetçi ayrı bağlamda çalışır.

---

## 2. Kısa zaman çizelgesi (15–27 Kasım)

| Tarih | Ne yapıldı |
|---|---|
| 15 Kasım | Motor (SQLite durum makinesi, `rawstore`), OpenAlex/Crossref/DOAJ bağlayıcıları, proje skill'leri, salt okunur panel, 15 günlük plan taslağı, bütçe koruması. Koşu #1 (SSBI) taraması: 211 kayıt. |
| 16 Kasım | OpenRouter sağlayıcısı v1, kalıcı bütçe güvenliği, ağsız sentez paketi. |
| 17 Kasım | `onay.json`, `fetch-extract`, `audit-export`, yayın kapıları, `synthesis-run`, pipeline simülasyonu. |
| 19–20 Kasım | Gerçek model denemeleri (A24 pilotu). İzole koşuda Power BI raporu v6 ile denetimden geçti. |
| 24 Kasım | `ingest` komutu; biçimsiz denetim satırları reddediliyor. |
| 27 Kasım | Ortak PDF kimlik doğrulaması. **Koşu #1 uçtan uca tamamlandı:** denetim `gecti`, rapor yayımlandı ve wiki'ye bağlandı. |

---

## 3. 29 Kasım — Kod açıklarının kapatılması

### 3. açık — Kanıt grubu etiketleri SSBI'ye sabitti
- **Sorun:** `render_review()` özet sütunlarında ve tablo hücrelerinde "Doğrudan SSBI", "Genel BI" gibi etiketler
  kullanıyordu; SSBI dışı konularda yanlış görünüyordu.
- **Değişiklik:** `render.py` içinde tek sıralı eşleme `EVIDENCE_GROUPS`. Özet sütunları ve hücreler bu eşlemeyi
  kullanıyor. Yeni etiketler: `Doğrudan kanıt`, `Genel bağlam`, `Tanım/kuram`, `Kapsam dışı`.
- **Korunanlar:** `eleme.json` grup kimlikleri, toplamlar, kararlar. Rol etiketleri (ör. "çekirdek SSBI") kullanıcı
  isteğiyle eski değerinde bırakıldı.
- **Test:** `tests/test_review_v2.py → ReviewLabelTest` (SSBI dışı sentetik veri).

### 4. açık — Koşu başlığı ve paket sorusu için CLI desteği yoktu
- **Sorun:** DB'deki koşu başlığını değiştiren komut yoktu; `fetch-extract` pakete `soru` alanı yazamıyordu.
- **Değişiklik:**
  - `set-title <koşu> --title "…" --reason "…"`: yalnız DB konu başlığını değiştirir; gerekçe zorunlu;
    `stage_log`'a `title_changed` kaydı düşer. **Konu başka koşularla paylaşılıyorsa hiçbir şey yazmadan
    reddeder** (iki devir notu da "mevcut koşu" diyor).
  - Başlık güncellemesi ve kayıt aynı DB işleminde; kayıt yazılamazsa başlık da geri alınır.
  - `fetch-extract --soru "…"`: `kaynaklar.json`'a üst düzey `soru` yazar; geçersiz soruyla paket üretilmez.
- **Dosyalar:** `db.py`, `cli.py`, `fetch_extract.py`, `tests/test_flow.py`, `tests/test_fetch_extract.py`.

### 5. açık — Süreç eki denetim bağına girmiyordu
- **Sorun:** Paket kimliği yalnız `kaynaklar.json`, metinler ve sentezden hesaplanıyordu; `audit-export` ek dosya
  kabul etmiyordu. İzole koşuda v5 bu yüzden denetlenememişti.
- **Değişiklik:** `audit-export --surec-eki <dosya>`:
  - Ek denetçiye `<SUREC_EKI>` veri bloğu olarak sunulur. Kural: ek yalnız süreç üst verisi (onay, hakem
    dayanağı, sürüm) için kullanılabilir, bulgu dayanağı olamaz. `SYSTEM` metni değişmedi.
  - Ekin SHA-256'sı manifeste ve paket kimliğine girer; ek değişir veya silinirse denetim bağı bozulur.
  - Ek verilmezse paket kimliği eskisiyle bayt bayt aynıdır (Koşu #1'in yayın bağı bozulmaz).
  - Güvensiz ek (boş, UTF-8 değil, veri sınırı etiketi veya `Karar:` satırı) reddedilir.
- **Dosyalar:** `audit_export.py`, `cli.py`, `tests/test_audit_export.py`, `tests/test_audit_gate.py`.

### Test sayılarının seyri
297 → 298 (3. açık) → 300 (4. açık) → 302 (4. açık düzeltmesi) → **305** (5. açık).

---

## 4. 29 Kasım — Koşu #2 pilotu (SSBI dışı)

**Soru:** İş yerinde üretken yapay zekâ araçlarına duyulan güven, çalışanların kullanım niyetiyle nasıl ilişkilidir?
**Klasör:** `work/2026-11-29_uretken-yz-guven-kullanim-niyeti/` · **Durum:** `waiting_human` (onay bekliyor).

### Yapılan adımlar
1. `new-run` ile koşu #2 açıldı (Koşu #1'e dokunulmadı).
2. `sorgular.toml`: 11 sorgu (OpenAlex + Crossref, TR + EN; çekirdek, alt boyutlar, genel bağlam, 2015 öncesi temel
   kaynak). `discover` → **485 tekil aday**, hata yok.
3. Ağsız uygunluk (`uygunluk.json`): 89 kayıt tek tek okundu, diğerlerine kavram tabanlı gerekçe.
4. 50 kayda `enrich` ve `check-pages --konumlar`; ardından `assess`.
5. `eleme.json` + `eleme_ozet.md`, `render`, `advance searched`, `advance screened`.

### Öneri
- **15 Dahil:** 10 çekirdek (A19, A64, A207, A216, A243, A378, A395, A417, A451, A483), 3 destekleyici (A17, A234,
  A290), 2 kuram (A07 Lee ve See 2004; A399 LLM benimseme meta-analizi).
- **29 İnsana Sor:** öncelik-1 A77, A478, A481 (uygunluk yüksek, hakem dayanağı yok).
- **Kapsam kararı bekleyen:** 11 öğretmen/öğretim üyesi örneklemli kayıt (eğitim sektörü çalışanı sayılsın mı?).
- **441 Hariç.**

### Kanıt sınırları (özet)
- Güvenin niyete doğrudan etkisi çalışmalar arasında ayrışıyor (A19, A207, A478, A483 ile A395, A417, A481).
- Çekirdek kanıt ağırlıkla kesitsel anket + PLS-SEM; nedensellik desteklenmez.
- Dahil 15 kaynaktan 6'sının yasal tam metni var; 9'u yalnız özet.
- OpenAlex çağrı başı 100 kayıt sınırı: beş sorgu kesildi (Q11 kısmen telafi etti). Türkçe iş yeri sorgusu 0 sonuç.

### Bu koşuda bulunan sorunlar (koda dokunulmadı)
1. `kaynak_inceleme.md` başlığı koda sabit: "Kaynak inceleme tablosu (koşu #1, v2)".
2. Dahil hücrelerinde rol etiketleri "çekirdek SSBI" / "destekleyici SSBI" görünüyor (15 yerde).

Kanıt grubu etiketleri (3. açık) bu koşuda doğru çalıştı. Yeniden üretme: `.venv\Scripts\python -m ybs_asistan render 2`.

---

## 5. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif → ingest tüm komutlar; yeni: `set-title`, `fetch-extract --soru`, `audit-export --surec-eki` |
| Testler | 305 test, hepsi geçiyor |
| Koşu #1 (SSBI) | Tamamlandı: denetim `gecti`, yayımlandı, wiki'de (commit edilmedi) |
| Koşu #2 (üretken YZ güven) | Eleme önerisi hazır; insan onayı bekliyor |
| İzole koşu (Power BI) | v6 denetimden geçti, yayımlandı (ana depo dışında) |
| 15 günlük plan | Taslak; başlatılmadı |

---

## 6. Açık noktalar

**Commit edilmemiş iş:**
- Kod: `audit_export.py`, `cli.py`, `db.py`, `discovery/render.py`, `fetch_extract.py` ve beş test dosyası
  (3., 4., 5. açıklar).
- Koşu #1: `wiki/index.md`, `eleme.json`, `eleme_ozet.md`, `sorgular.toml`, `tarama_kaydi.md`; izlenmeyen
  `reports/2026-11-15/`, `wiki/raporlar/`.
- Koşu #2 klasörü, `docs/` altındaki özet belgeleri, `plans/donemler/`, `.claude/launch.json`.
- Depo kökünde izlenmeyen `YBS-Gelistirme/`, `YBS-Izole/`, `YBS-Yedekler/` klasörleri (bu oturumda oluşturulmadı).

**Bekleyen kararlar ve işler:**
- Koşu #2: 15 önerinin onayı ve öğretmen kapsamı kararı → sonra `approve`, `fetch-extract --soru`, sentez,
  bağımsız denetim, yayın.
- Koşu #2'nin sonraki aşamalarında doğrulanacaklar: sorunun pakete yazılması, süreç eki kullanılırsa denetçinin
  eki yalnız süreç bilgisi olarak değerlendirmesi, yayın sonrası denetim bağının ilk çalışma klasörüne bağımlılığı.
- `render.py` içindeki iki SSBI kalıntısı (başlık ve rol etiketleri) için karar.
- İzole koşunun eski DB başlığı (`set-title` ile düzeltilebilir; depo dışı).
- `publish` süreç ekini `reports/` altına kopyalamıyor (yayın akışı kapsamı).
- Boş `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` klasörü (silinecekse onayla).
