# Şu ana kadar yaptıklarımız — 15–29 Kasım 2026

Bu belge projede bugüne kadar yapılan her şeyi tek yerde toplar. Kaynaklar: git geçmişi (16 commit),
`docs/` belgeleri, `work/` ve `reports/` dosyaları. Testler 29 Kasım'da yeniden çalıştırıldı:
**297 test, hepsi geçti** (yaklaşık 29 sn).

> Önceki özetler: `docs/durum-raporu-2026-11-24.md`, `docs/proje-ozeti-2026-11-27.md`.
> Bu belge onları kapsar ve 27 Kasım akşamından sonra olanları ekler.

---

## 1. Projenin amacı

Her gün tek bir YBS konusu için hakemli literatürü tarayan ve sonunda **Türkçe, APA 7, 3–4 sayfalık,
kaynaklı bir sentez** üreten, yerelde çalışan bir araştırma asistanı. İleride VPS'ye taşınacak.

```
konu → sorgu planı → kaynak keşfi → eleme (insan onayı) → tam metin/özet çıkarımı
     → sentez → atıf kontrolü → BAĞIMSIZ denetim → yayın (reports/) → wiki
```

İlkeler: uydurma yok · `raw/` dokunulmaz · ücretli çağrı varsayılan kapalı (`manual`) ·
denetçi sentezleyiciden ayrı bağlamda çalışır.

---

## 2. Zaman çizelgesi

### 15 Kasım — İskelet, ilk tarama, panel
- **Motor** (`src/ybs_asistan/`): SQLite durum makinesi (`resume` desteği) ve bir-kez-yaz `rawstore`.
- **Anahtarsız keşif bağlayıcıları**: OpenAlex, Crossref, DOAJ; sorgu/doğrulama önbelleği.
- **Proje skill'leri**: `academic-search`, `screen-papers`, `resume-research`.
- **Koşu #1** — *Self-servis iş zekâsı ve karar verme*: v1'de 30 aday eksik bulundu; v2'de kapsam
  genişletilip **211 kayıt** değerlendirildi → 18 Dahil önerisi, 5 "İnsana Sor".
  Yayıncı sayfaları otomatik isteğe 403/429 verdi (aşılmadı). 3 kaynaklı pilot taslak yazıldı.
- **Panel** (`src/ybs_panel/`, salt okunur) v4 kararlı; ekran görüntüleri `docs/ekran-goruntuleri/`.
- **15 günlük plan** (`plans/plan_15gun.toml`, sürüm 2) ve panelden düzenlenen `plans/donemler/D01.json`
  (taslak, revizyon 7, başlangıç tarihi yok).
- **Bütçe koruması + ağsız dry run** (`docs/dry-run.md`): gerçek harcama sıfır.

### 16 Kasım — OpenRouter ve bütçe güvenliği
- OpenRouter sağlayıcısı v1 (`docs/openrouter-v1.md`): tek istek, fiyat tavanı, tekrar gönderim kilidi.
- Kalıcı bütçe güvenliği: maliyeti belirsiz çağrı sonrakileri engeller.
- Ağsız sentez paketi: `synthesis-preview / export / check`, SHA-256 manifest, yapısal atıf kontrolü.

### 17 Kasım — Onay, çıkarım, denetim kapıları
- `onay.json` (`docs/onay-json.md`), `fetch-extract`, `audit-export` (paket kimliği), yayın kapısı
  (denetim biçimi + doğru pakete bağlılık), `run-pipeline --plan`, `synthesis-run`.
- Pipeline simülasyonu (`docs/pipeline-simulasyon.md`) ve bağlam politikası (`docs/baglam-politikasi.md`).

### 19–20 Kasım — Gerçek model denemeleri
- A24 s. 4–6 sınırlı sentez denemesi; kesik yanıtlar taslak olarak saklandı.
- OpenRouter denetim pilotu; DeepSeek denetçi denemesi `max_tokens` sınırına takıldı.
- Reddedilen OpenRouter yanıtları "inceleme taslağı" olarak saklanıyor.
- **İzole koşu** (`Desktop\YBS-Izole\2026-11-20_powerbi_187c2cd`) — *Power BI veri yenilemede veri
  kalitesi*: v2–v4 "düzeltme", **v6 geçti**, yayımlandı ve wiki'ye bağlandı (ana depoda değil).

### 24 Kasım — Wiki ve denetim sağlamlaştırma
- `ingest` komutu: yayımlanan rapor denetim bağıyla `wiki/`'ye işleniyor.
- Denetim tablosundaki biçimsiz satırlar artık reddediliyor.
- Durum raporu: `docs/durum-raporu-2026-11-24.md`.

### 27 Kasım — PDF kimlik doğrulaması ve **ana depoda ilk yayın**
- `pdf_kimlik.py`: başlık/yazar/DOI kontrolü hem `assess` hem `fetch-extract` tarafından ortak kullanılıyor.
- **Koşu #1 uçtan uca tamamlandı** (akşam, commit edilmedi):
  1. `onay.json`: A24, A14 kullanıldı · A63 düşük güvenle · A25, A18 yalnız bağlam ·
     A81 çıkarıldı · A21, A34 hariç.
  2. `fetch-extract` → 5 kaynak metni (`work/paketler/2026-11-27_kosu1_onay-v2_fetch-extract/`).
  3. Sentez yazıldı (`..._sentez-istem/`); ilk denetim **`duzeltme`** dedi.
  4. Revize sentez (`sentez_v2.md`) temiz bağlamda yeniden denetlendi: **`Karar: gecti`** —
     26 iddia satırı, 24 desteklendi, 2 kısmen; engelleyici düzeltme yok, 3 isteğe bağlı küçük öneri.
  5. Yayın: `reports/2026-11-15/self-servis-is-zekasi-karar-verme/` (`rapor.md`, `denetim.md`).
  6. `ingest`: `wiki/raporlar/2026-11-15_self-servis-is-zekasi-karar-verme.md` ve `wiki/index.md`'ye bağlantı.
     Denetlenen paket: `9112e7cb…30dfb57cd`.
- Rapor kendi "Kanıt sınırları"nda doğrudan SSBI kanıtının sınırlı olduğunu yazıyor: 5 kaynaktan 3'ü
  doğrudan SSBI; biri yalnız özetten, biri düşük güvenle; ana çıkarımlar büyük ölçüde Passlick vd. (2023).

### 29 Kasım
- Testler yeniden çalıştırıldı (297/297) ve bu özet yazıldı. Kod değişikliği yok.

---

## 3. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif, eleme, onay, çıkarım, sentez, denetim, yayın, ingest |
| Panel | Salt okunur; dönem planı formları |
| Testler | 297 test, hepsi geçiyor |
| Yayımlanmış rapor (ana depo) | **1** — Koşu #1 SSBI, denetim: gecti (commit edilmedi) |
| Yayımlanmış rapor (izole koşu) | 1 — Power BI veri kalitesi, v6 |
| 15 günlük plan | Taslak; onaylanmadı, başlatılmadı |
| Ücretli çağrı | Varsayılan kapalı; yalnız kontrollü denemelerde kullanıldı |

---

## 4. Açık noktalar

**Commit edilmemiş iş** (`git status`):
- Değişmiş: `wiki/index.md`, Koşu #1 `eleme.json`, `eleme_ozet.md`, `sorgular.toml`, `tarama_kaydi.md`.
- İzlenmeyen: `reports/2026-11-15/`, `wiki/raporlar/`, `plans/donemler/`, `.claude/launch.json`,
  `docs/dry-run.md`, `docs/durum-raporu-2026-11-24.md`, `docs/proje-ozeti-2026-11-27.md`,
  `docs/ekran-goruntuleri/` ve bu dosya. (`work/` altındaki yeni paketler git'te izlenmiyor gibi görünüyor;
  commit öncesi kontrol edilmeli.)

**Kod açıkları** (24 Kasım raporundan; 1 ve 2 kapatıldı):
3. Rapor şablonundaki grup etiketleri SSBI'ye sabit.
4. Mevcut koşunun sorusunu/başlığını güncelleyen CLI komutu yok.
5. `audit-export` süreç ekini paket hash bağına alamıyor.
6. Yanlış yoldan kalma boş klasör `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` (silinecekse onayla).

**Koşu #1 için isteğe bağlı:** denetçinin 3 küçük iyileştirme önerisi (A18 sayfa atfı, bir fiilin
yumuşatılması, A24 %17 atfı). Rapor başlığında hâlâ "(taslak)" ifadesi var.

---

## 5. Olası sonraki adımlar (hiçbiri başlatılmadı)
- Koşu #1 yayınını ve belge dosyalarını gözden geçirip commit etmek.
- Kod açıkları 3–5 için küçük düzeltmeler.
- 15 günlük planı onaylayıp başlangıç tarihi vermek (zamanlama yalnız açık istekle).
