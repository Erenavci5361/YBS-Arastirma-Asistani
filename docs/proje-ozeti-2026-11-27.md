# Şu ana kadar ne yaptık? — Proje özeti (27 Kasım 2026)

Bu belge, 15–27 Kasım 2026 arasında projede yapılan işleri sade bir dille anlatır.
Kaynaklar: git geçmişi (16 commit), `docs/` belgeleri, `work/` koşu kayıtları ve
`docs/durum-raporu-2026-11-24.md`. Testler bu özet yazılırken yeniden çalıştırıldı:
**297 test, hepsi geçti** (yaklaşık 27 saniye).

---

## 1. Projenin amacı (kısaca)

Her gün tek bir YBS konusu seçip hakemli literatürü tarayan, sonunda **Türkçe, APA 7,
3–4 sayfalık, kaynaklı bir sentez** üreten yerel bir araştırma asistanı. Önce bilgisayarda
çalışıyor; ileride VPS'ye taşınacak.

Akışın ana fikri:

```
konu → sorgu planı → kaynak keşfi → eleme (insan onayı) → tam metin/özet çıkarımı
     → sentez → atıf kontrolü → BAĞIMSIZ denetim → yayın (reports/) → wiki
```

Temel ilkeler: uydurma yok, ham veri (`raw/`) dokunulmaz, ücretli API çağrısı varsayılan
olarak kapalı, denetçi sentezleyiciden ayrı bağlamda çalışır.

---

## 2. Zaman çizelgesi

### 15 Kasım — İskelet, ilk tarama, panel
- **Motor kuruldu** (`src/ybs_asistan/`): SQLite tabanlı durum makinesi (her aşama kaydedilir,
  yarıda kalan iş `resume` ile sürer) ve `raw/` için bir-kez-yaz deposu (`rawstore`).
- **Ücretsiz, anahtarsız keşif bağlayıcıları**: OpenAlex, Crossref, DOAJ; sorgu ve doğrulama önbelleği.
- **Proje skill'leri**: `academic-search`, `screen-papers`, `resume-research`.
- **Koşu #1 (pilot)** — *Self-servis iş zekâsı ve karar verme*:
  - v1'de yalnız 30 aday alınmıştı; bunun eksik kaldığı fark edildi.
  - v2'de kapsam genişletildi → **211 kayıt** ağ çağrısı yapmadan değerlendirildi.
  - Öneri: **18 Dahil** (6 çekirdek SSBI, 5 destekleyici, 3 tanım/kuram, 4 yalnız bağlam),
    5 kayıt "İnsana Sor" (öncelik 1).
  - Dahil 18 kaynaktan yalnız 4'ünün yasal tam metni doğrulandı; yayıncı sayfaları
    otomatik isteğe 403/429 verdi (aşılmadı).
  - 3 kaynakla (A24, A63, A25) **sınırlı bir pilot sentez taslağı** yazıldı. Bağımsız denetimden
    geçmediği için yayımlanmadı. A63'ün kimliği kesin doğrulanamadı.
- **Panel** (`src/ybs_panel/`, salt okunur): v4 kararlı sürüm; ekran görüntüleri
  `docs/ekran-goruntuleri/`.
- **15 günlük konu planı** (`plans/plan_15gun.toml`, sürüm 2): taslak, onaylanmadı, hiçbir konu
  taranmadı. Panelden düzenlenen dönem kaydı: `plans/donemler/D01.json` (taslak).
- **Bütçe koruması ve ağsız dry run** (`docs/dry-run.md`): sahte sağlayıcıyla bütçe
  rezervasyon/tamamlama mantığı sınandı; gerçek harcama sıfır.

### 16 Kasım — OpenRouter ve bütçe güvenliği
- **OpenRouter sağlayıcısı v1** (`docs/openrouter-v1.md`): tek istek, tekrar deneme/akış/yedek
  model yok, fiyat tavanı, tekrar gönderim kilidi. Varsayılan hâlâ `manual` ve
  `allow_paid_calls=false`.
- **Kalıcı bütçe güvenliği**: maliyeti belirsiz bir çağrı sonraki çağrıları engeller.
- **Ağsız sentez paketi**: `synthesis-preview / export / check` komutları; yalnız dahil kaynaklar,
  erişim düzeyi etiketli; SHA-256 manifest; yapısal atıf kontrolü.

### 17 Kasım — Onay, çıkarım, denetim kapıları
- `onay.json` (yapılandırılmış insan onayı, `docs/onay-json.md`).
- `fetch-extract`: onaylı kaynakların yerel PDF/özetinden hash doğrulamalı sentez paketi.
- `audit-export`: temiz bağlamlı denetçi görevi + girdi hash'li manifest (paket kimliği).
- Yayın kapısı: denetim raporu biçim kontrolü + denetimin doğru pakete bağlı olduğu kontrolü.
- `run-pipeline --plan`: salt okunur akış planı.
- `synthesis-run`: kontrollü tek sentez çağrısı (varsayılan yalnız plan; Windows'ta ayrılmış dosya
  adları ve SQLite hataları için düzeltmeler).
- **Pipeline simülasyonu** (`docs/pipeline-simulasyon.md`): sahte sağlayıcılarla uçtan uca akış;
  çıktı "SİMÜLASYON" etiketli, akademik kalite kanıtı değildir.
- **Bağlam politikası** (`docs/baglam-politikasi.md`): tokenizer'ı olmayan modeller için ayrı,
  varsayılan kapalı politika; çağrı sonuçlarının (maliyet, token, model) kaydı.

### 19–20 Kasım — Gerçek model denemeleri (A24 pilotu)
- A24 kaynağının s. 4–6 kesiti için sınırlı kapsamlı sentez denemesi; kesik yanıtlar taslak olarak saklandı.
- OpenRouter üzerinden denetim pilotu (plan/gönder betiği, sahte HTTP testleri).
- DeepSeek denetçi denemesi **max_tokens sınırına takıldı**; metin saklanmadı (sonuç kayda geçti).
- Reddedilen OpenRouter yanıtları artık "inceleme taslağı" olarak saklanıyor.
- **İzole koşu** (`C:\Users\W11'\Desktop\YBS-Izole\2026-11-20_powerbi_187c2cd`) —
  *Power BI veri yenilemede veri kalitesi*: v2–v4 denetimleri "düzeltme" istedi, **v6 denetimden
  geçti**, rapor yayımlandı ve wiki'ye bağlandı. (Bu bilgi 24 Kasım durum raporuna dayanır; bu
  özet yazılırken o klasör yeniden açılmadı.)

### 24 Kasım — Wiki ve denetim sağlamlaştırma
- `ingest` komutu: yayımlanan rapor, denetim bağıyla `wiki/` dizinine işleniyor
  (`docs/manuel-akis.md` 10. adım).
- Denetim raporunda biçimsiz tablo satırları artık sessizce atlanmıyor, **reddediliyor**
  (24 Kasım raporundaki 1. açık nokta).
- Durum raporu yazıldı: `docs/durum-raporu-2026-11-24.md`.

### 27 Kasım — PDF kimlik doğrulaması
- Yeni `pdf_kimlik.py`: PDF'in gerçekten beklenen makale olup olmadığını (başlık/yazar/DOI)
  denetleyen ortak mantık. Hem tarama (`assess`, sayfa kontrolü) hem `fetch-extract` artık aynı
  kontrolü kullanıyor. Bu, başlığı satır sonunda bölünen PDF'lerdeki uyuşmazlığı hedefliyor
  (24 Kasım raporundaki 2. açık nokta).

---

## 3. Bugün elimizde ne var?

| Bileşen | Durum |
|---|---|
| Motor (CLI) | Keşif, eleme, onay, çıkarım, sentez, denetim, yayın, ingest komutları var |
| Panel | Salt okunur; dönem planı formları (`planstore.py`) |
| Testler | 297 test, hepsi geçiyor |
| Yayımlanmış rapor (ana depo) | **Yok** — `reports/` boş; `wiki/` yalnız `index.md` |
| Yayımlanmış rapor (izole koşu) | 1 adet (Power BI veri kalitesi, v6, denetimden geçti) |
| Koşu #1 (SSBI pilotu) | Eleme önerisi hazır, sınırlı taslak var; denetlenmedi, yayımlanmadı |
| 15 günlük plan | Taslak; onaylanmadı, başlatılmadı |
| Ücretli çağrı | Varsayılan kapalı; yalnız kontrollü denemelerde kullanıldı |

---

## 4. Açık noktalar ve bekleyen işler

**Commit edilmemiş değişiklikler** (git status):
- Koşu #1 dosyaları değişmiş: `eleme.json`, `eleme_ozet.md`, `sorgular.toml`, `tarama_kaydi.md`
  (v2 genişletmesi).
- İzlenmeyen: `.claude/launch.json`, `docs/dry-run.md`, `docs/durum-raporu-2026-11-24.md`,
  `docs/ekran-goruntuleri/`, `plans/donemler/` ve bu özet dosyası.

**24 Kasım raporundan kalan açıklar** (1. ve 2. madde sonradan ele alındı):
1. ~~Denetim tablosunda açıklamalı satırların atlanması~~ → 24 Kasım commit'iyle reddediliyor.
2. ~~`assess` ile `fetch-extract` erişim uyuşmazlığı~~ → 27 Kasım'da ortak PDF kimlik kontrolüyle ele alındı.
3. Rapor şablonundaki grup etiketleri hâlâ SSBI'ye sabit.
4. Mevcut koşunun sorusunu/başlığını güncelleyen CLI komutu yok.
5. `audit-export`, süreç ekini paket hash bağına alamıyor.
6. `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` adlı boş, yanlış yoldan kalma klasör (silinecekse onayla).

**Koşu #1 için insan kararı gerekenler:** 5 "İnsana Sor" kaydı (A14, A21, A34, A18, A85) ve
konferans bildirilerinin kapsama alınıp alınmayacağı.

---

## 5. Olası sonraki adımlar (hiçbiri başlatılmadı)
- Commit edilmemiş koşu #1 ve belge dosyalarını gözden geçirip commit etmek.
- Koşu #1'de "İnsana Sor" kararlarını verip akışı denetim ve yayına kadar götürmek
  (ana depoda ilk yayımlanmış rapor).
- Kalan açıklar (3–5) için küçük düzeltmeler.
- 15 günlük planı onaylayıp başlangıç tarihi vermek (zamanlama yalnız açık istekle).
