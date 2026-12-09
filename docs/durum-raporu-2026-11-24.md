# Durum raporu — en son nerede kaldık (2026-11-24)

Bu rapordaki her bilgi 2026-11-24 tarihli oturumda salt okuma komutlarıyla doğrulandı. Doğrulanamayan
noktalar ayrıca belirtildi. Bu oturumda hiçbir dosya değiştirilmedi (bu rapor hariç), commit yapılmadı.

## 1. Ana depo — `C:\Users\W11'\Desktop\YBS-Arastirma-Asistani`
- Dal `main`, HEAD `187c2cd6ec5083bf1fec7b6217a4b964a9102712`
  ("Reddedilen OpenRouter yanıtlarını inceleme taslağı olarak sakla").
- `git status --short` (beklenenle aynı, dokunulmadı):
  - Değişmiş: `work/2026-11-15_self-servis-is-zekasi-karar-verme/` altında `eleme.json`, `eleme_ozet.md`,
    `sorgular.toml`, `tarama_kaydi.md`
  - İzlenmeyen: `.claude/launch.json`, `docs/dry-run.md`, `docs/ekran-goruntuleri/`, `plans/donemler/`
  - (Bu rapor dosyası da artık izlenmeyen olarak görünecek.)
- Canlı DB `state/ybs.sqlite3`: son değişiklik 15 Kasım 18:56. DB açılmadı; şema sürümü (v2) bu oturumda
  **doğrulanmadı**, önceki oturum kaydına dayanır.

## 2. `feat/ingest` dalı — worktree `C:\Users\W11'\Desktop\YBS-Gelistirme\ingest`
- Dal `feat/ingest`, taban 187c2cd; **commit yok**.
- Değişenler: `src/ybs_asistan/cli.py`, `src/ybs_asistan/pipeline_plan.py`, `tests/test_pipeline_plan.py`,
  `docs/manuel-akis.md`. Yeni: `src/ybs_asistan/ingest.py`, `tests/test_ingest.py`.
- Testler (worktree kökünde, `PYTHONPATH=<worktree>\src`, ana deponun `.venv` Python'u):
  **276 test, OK** (yaklaşık 17 sn).

## 3. İzole koşu — `C:\Users\W11'\Desktop\YBS-Izole\2026-11-20_powerbi_187c2cd`
- `YBS_HOME` = bu klasör (kendi `config/settings.toml` ve DB'si).
- `status`: `#1 2026-11-20 done son=wiki_ingested sıradaki=-`
  (DB başlığı hâlâ eski: "Power BI veri yenilemede veri kalitesi kontrolleri").
- Kayıt defteri: `work\2026-11-20_powerbi-yenileme-veri-kalitesi\acik_noktalar.md` (sürüm v1–v6, paket
  kimlikleri, kararlar).
- Sürüm özeti (kayıt defterinden): v2–v4 denetimleri `duzeltme`; v5 denetlenmedi (süreç kaydı paket
  bağına girmediği için); v6 **gecti**.

## 4. Nihai teslim dosyaları (izole koşu kökünden göreli)
| Dosya | Yol | SHA-256 |
|---|---|---|
| Rapor | `reports\2026-11-20\powerbi-yenileme-veri-kalitesi\rapor.md` (43 satır; = sentez_v6) | `bdba28e0759dec1c98fab2590c415577fe5150787829a93970cfe5b98c2dd62f` |
| Denetim | `reports\2026-11-20\powerbi-yenileme-veri-kalitesi\denetim.md` | `4f0c0162a91555998f1dfda774f75914820aa6474b3f32e3ba2f731ab881b535` |
| Süreç eki | `denetim_paketleri\surec_dogrulama_v6\surec_dogrulama.md` (rapor klasöründe değil; publish kapsamı dışında) | `695f727e9de141cd6d6e39ea0a5e413f05234f1c30af2c673e4b4844a2466acb` |
| Wiki kaydı | `wiki\raporlar\2026-11-20_powerbi-yenileme-veri-kalitesi.md` | `76d15170ba631e114e4ba46c3a5a95d4b347a625bb015a43cf66ba50e303c42f` |

- `denetim.md`: `Karar: gecti`, `Denetlenen paket: 4096644d534718105b0c8fd24d3d4dc51e4b4ac4c71f8b6eac2f6a332e26fb9d`.
- Süreç eki aynı paket kimliğini içeriyor (1 eşleşme).
- Kayıt defterine göre: `check_audit_report` gecti (43/43 satır), `check_audit_binding` BAĞLI (bu
  oturumda yeniden çalıştırılmadı).

## 5. Açık noktalar
1. `check_audit_report` satır kalıbı, Sonuç hücresinde açıklama olan satırları sessizce atlıyor.
2. `assess` erişim düzeyi ile `fetch-extract` uyuşmuyor (başlık satır sonunda bölünen PDF'ler).
3. Render grup etiketleri SSBI'ye sabit.
4. Mevcut koşuda soru/başlık güncellemenin ve pakete `soru` alanı eklemenin CLI desteği yok
   (izole koşunun DB başlığı bu yüzden eski kaldı).
5. `audit-export` süreç ekini hash bağına alamıyor (süreç eki paket kimliğine girmiyor).
6. `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` boş (önceki yanlış worktree yolundan kalma). Dikkat:
   üst klasör `C:\c\` boş değil; `C:\c\Users\W11'\AppData\Local\Claude-Data\...\scratch-workspaces\`
   altında 126 dosya var. Silinecekse yalnız `YBS-Gelistirme` klasörü, kullanıcı onayıyla.

Madde 1–5 önceki oturumun bildirdiği açıklardır; bu oturumda kodda yeniden üretilmedi.

## 6. Aday sonraki adımlar (hiçbiri başlatılmadı)
- (a) `feat/ingest` dalını commit etmek. Yalnız kullanıcı onayıyla, push yok.
- (b) Bölüm 5'teki 1–5 numaralı açıkları ele almak (`feat/ingest` veya yeni bir dalda, ana çalışma ağacı dışında).
- (c) Boş `C:\c\Users\W11'\Desktop\YBS-Gelistirme\` klasörünü silmek (onayla).

Kısıtlar: `raw/` dokunulmaz; canlı DB göçü, OpenRouter/ücretli çağrı, push ve zamanlayıcı yok.
