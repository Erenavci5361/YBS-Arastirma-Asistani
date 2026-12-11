# İlk deneme: tek konuluk manuel akış

Amaç: Otomasyon kurmadan önce tüm aşamaları **bir konu** üzerinde elle yürütmek, kuralların
(hakemlilik, erişim düzeyi, atıf, denetim ayrımı) pratikte işlediğini görmek. Ücretli API yok;
model işi sizin Claude Code oturumlarınızda yapılır (`provider = "manual"`).

Her adımın sonunda `advance` komutu ilgili kanıt dosyasını kontrol eder ve SQLite'a işler.
Kesinti olursa `python -m ybs_asistan resume` kalınan aşamayı gösterir.

Konu seçimi (koşudan önce, isteğe bağlı): `python -m ybs_asistan.konu_secimi sec` yarın için tek konu seçer ve
`plans/konu_secimleri/<tarih>.json` kaydına yazar; kullanıcı kararı `belirle` ile öncelikli. Ayrıntı: `docs/konu-secimi.md`.

| # | Aşama | Kim | Girdi → Çıktı (`work/<tarih>_<slug>/`) | Kapatma komutu |
|---|---|---|---|---|
| 1 | planned | Siz | konu başlığı → `kosu.toml` | `new-run` (otomatik) |
| 2 | searched | Betik (skill: academic-search) | `sorgular.toml` → `discover` + `enrich` → `adaylar.json/md`, `tarama_kaydi.md` | `advance <id> searched` |
| 3 | screened | Oturum A (skill: screen-papers) | `adaylar.json` → `eleme.json` → `render` → `eleme.md` | `advance <id> screened` |
| 4 | approved | **Siz** | `eleme.md` → `onay.md` (onaylanan liste) | `approve <id>` |
| 5 | fetched | Oturum A | onaylı liste → yasal/açık erişimli tam metin veya özet `raw/`'a; `kaynaklar.json` (erişim düzeyi dahil) | `advance <id> fetched` |
| 6 | extracted | Betik/oturum A | `raw/` → `metin/*.txt` (üst başlık: Yazar, Yıl, Başlık, Dergi, Kaynak No, Erişim) + şüpheli içerik taraması | `advance <id> extracted` |
| 7 | synthesized | Oturum A | `metin/` + sözleşme → `sentez.md`, `kaynak_tablosu.md` | `advance <id> synthesized` |
| 8 | audited | **Yeni oturum B** (temiz bağlam) | yalnız `sentez.md` + `kaynaklar.json` + `metin/` → `denetim.md` (`Karar: ...`) | `advance <id> audited` |
| 9 | published | Motor | `gecti` ise → `reports/<tarih>/<slug>/` | `publish <id>` |
| 10 | wiki_ingested | Arşivci (betik) | yayımlanan rapor (denetim bağı yeniden doğrulanır) → `wiki/raporlar/<tarih>_<slug>.md` + `wiki/index.md` "Raporlar" satırı; içerik kopyalanmaz, rapora göreli bağlantı | `ingest <id>` (tekrar çalıştırma idempotent) |

Erişim düzeyi iki ayrı alandadır: `sources.access_level` keşif/`check-pages`/`assess` anındaki erişilebilirlik,
`sources.synthesis_access_level` ise sentezde kullanılan düzeydir (paketteki `erisim_duzeyi`; pakette olmayan veya
hariç kaynakta boş). `advance <id> fetched|extracted` `work/<koşu>/kaynaklar.json`'dan, `publish <id>` denetim
manifestinin hash ile doğrulanan paketinden eşitler; paket sentez kurallarına aykırıysa aşama/yayın yapılmaz ve
DB değişmez. Eski koşular için ağsız, idempotent geri doldurma: `sync-access [koşu no ...] [--kuru]` (
`denetim_manifest.json` varsa onun paketi SHA-256 doğrulanarak, yoksa kök `kaynaklar.json`; `--kuru` salt okunur; `access_level` değişmez).

## Yayımlanmış rapora denetimli revizyon (`publish-revision`)
Tamamlanmış koşuda düzeltme gerekirse koşu yeniden açılmaz; ilk yayın ve denetim geçmişi korunur.
1. Düzeltilmiş taslak `work/<koşu>/<duzeltme-adı>/` altına yazılır (`sentez.md`, isteğe bağlı `kaynak_tablosu.md`,
   süreç eki). `work/<koşu>/sentez.md` ve `denetim.md` ilk yayının bağlı girdileridir; değiştirilmez.
2. `audit-export <kaynak paketi> <taslak>/sentez.md --out <yeni dizin> [--surec-eki ...]` → temiz oturumda bağımsız
   denetim → aynı dizine `denetim.md` (`Denetlenen paket:` satırı ve `Karar: gecti`).
3. `publish-revision <id> --taslak <taslak klasörü> --denetim <denetim dizini>`. Yayından önce: karar `gecti`,
   rapor/manifest/yeniden hesaplanan paket kimliği aynı, bütün girdilerin SHA-256 değeri eşleşiyor, paket bu koşuya
   ait (taslak ve süreç eki koşu klasöründe, `kosu_klasoru` eşleşiyor, kaynak kümesi ve erişim düzeyleri ilk yayınla
   aynı), ilk yayının paketi değil. Bir koşul tutmazsa hiçbir şey yazılmaz.
   Çıktı `reports/<tarih>/<slug>/surum-N/` (rapor, denetim, manifest, süreç eki, kaynak tablosu, `yayin_kaydi.json`).
   Kayıt motor üzerinden: `audits` yeni tur + `stage_log` `revision_audited` / `revision_published`; aşama değişmez.
   Aynı paket tekrar çağrılırsa yeni sürüm açılmaz; kayıt yazılmadan kesilen yayın klasörü yeniden denemede
   doğrulanıp benimsenir.
4. `ingest <id>`: arşivci revizyon kapısını yeniden uygular ve wiki kaydını en yeni sürüme bağlar (önceki sürümler
   kayıtta bağlantı olarak kalır; `revision_ingested`). Panel varsayılan olarak en yeni yayını açar; önceki yayın
   arşivde `yayın-1` olarak açılır.

`duzeltme` kararı: oturum A yalnız işaretli maddeleri düzeltir → oturum B (yine temiz) yeniden denetler.
En fazla 2 tur; sonra koşu `failed` olur ve size döner.

## Adım 2–3 kaynak dizinleri
OpenAlex, Crossref ve DOAJ uygulandı ve koşu #1'de doğrulandı (ayrıntı: `.claude/skills/academic-search/references/`).
DergiPark, TR Dizin ve Semantic Scholar henüz bağlanmadı. İlk plan notları:
- **OpenAlex** — çok disiplinli künye/özet; `type` alanı makale türünü verir, hakemliliği kanıtlamaz.
- **Crossref** — DOI üst verisi; DOI ≠ hakemli.
- **DergiPark** ve **TR Dizin** — Türkçe hakemli dergiler için birincil adaylar.
- **DOAJ** — açık erişimli dergilerin hakem süreci beyanı için kanıt kaynağı adayı.
- **Semantic Scholar** — ek özet/atıf bilgisi (oran sınırları değişkendir).
Erişim, yalnız yasal açık erişim veya kullanıcının kurumsal erişimiyle kendisinin indirdiği PDF'lerle yapılır.

## Denetçi istemi (oturum B'ye verilecek, sentez sohbeti olmadan)
1. Sentezdeki her atıf `kaynaklar.json`'da var mı; yazar/yıl/başlık birebir tutuyor mu?
2. Her sayısal değer ve önemli iddia, belirtilen sayfa/bölümde gerçekten var mı? (`metin/` içinde arayın)
3. `yalnizca_ozet` kaynağa sayfa veya özette olmayan ayrıntı atfedilmiş mi?
4. Hakem durumu `belirsiz` olan kaynak hakemli gibi sunulmuş mu?
5. Kaynakça ↔ metin içi atıf birebir mi, APA 7 biçimi doğru mu?
6. "Kanıt sınırları" bölümü eksik kanıtı dürüstçe bildiriyor mu? Metin sadeleşebilir mi?
Çıktının son satırı: `Karar: gecti` | `Karar: duzeltme` | `Karar: basarisiz`.

## Önerilen ilk deneme konusu (onayınıza bağlı)
"Self-servis iş zekâsı (Power BI) kullanımının örgütsel karar verme üzerindeki etkisi"
— TR: `self-servis iş zekâsı, Power BI, karar verme` · EN: `self-service business intelligence, Power BI, decision making`

```
python -m ybs_asistan new-run --title "Self-servis iş zekâsı ve karar verme" --kw-tr "self-servis iş zekâsı; Power BI; karar verme" --kw-en "self-service business intelligence; Power BI; decision making"
```
