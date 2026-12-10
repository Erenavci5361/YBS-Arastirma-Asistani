---
name: yayin-revizyon-denetimi
description: >-
  Bu projede yayımlanmış bir rapora `publish-revision` ile açılan yeni sürümü (reports/<tarih>/<slug>/surum-N/)
  salt okunur doğrular — test takımı, motor kaydı (revision_published / revision_ingested), yayın kapısının
  yeniden doğrulanması, yayin_kaydi.json SHA-256 değerlerinin diskle, wiki kaydının ve paket kimliğinin yayınla
  eşleşmesi, denetim kararının gecti olması, ilk yayının korunması, satır sonu ve commit kapsamı.
  Revizyon yayımlandıktan veya ingest sonrası, commit öncesi kullan.
when_to_use: >-
  Örnek istekler — revizyonu doğrula; sürüm-2'yi kontrol et; publish-revision sonrası kontrol;
  wiki kaydı yayınla tutuyor mu; revizyonu commit'e hazırla.
---

# yayin-revizyon-denetimi

Akış ve yayın kapısı: `docs/manuel-akis.md` → "Yayımlanmış rapora denetimli revizyon". Bu skill proje dosyası
yazmaz; yalnız okur, hesaplar ve raporlar. `reports/`, `wiki/`, `work/`, `raw/`, `state/` değiştirilmez.

## Prosedür
1. **Hedefi motor kaydından belirle (klasör adından değil):** DB'yi salt okunur aç
   (`file:state/ybs.sqlite3?mode=ro`), koşunun `stage_log` satırlarında `event = 'revision_published'` notunu
   (JSON: `surum`, `klasor`, `paket_kimligi`) al: kullanıcı sürüm belirttiyse o `surum`'un kaydını, belirtmediyse
   en son kaydı seç. Kayıt yoksa revizyon yok → **dur**.
   Ingest yapıldıysa aynı `surum` ve `paket_kimligi` ile eşleşen bir `revision_ingested` satırı beklenir; yoksa
   "ingest bekleniyor" diye raporla.
2. **Testler (ayrı adım):** `.venv\Scripts\python -m unittest discover -s tests` → toplam, hata, başarısız.
   Testler kendi geçici klasörlerine yazar, proje dosyalarına dokunmaz. Revizyon kapısı testleri
   (`tests/test_revision.py`): `test_wrong_packages_rejected`, `test_changed_inputs_rejected`,
   `test_ingest_rejects_revision_with_changed_inputs`, `test_repeated_call_creates_no_duplicate`.
   Ad değişmişse `grep -n "def test_" tests/test_revision.py`.
3. **Kapıyı yeniden doğrula:** `revision.verify_revision(run=..., draft=<taslak_klasoru>, packet=<denetim_klasoru>)`
   salt okunur çağrısı (yollar `yayin_kaydi.json`'dan) manifesti, paket kimliğini ve girdi özetlerini yeniden
   hesaplar; hata vermemeli ve `package_id` kayıttakiyle aynı olmalı. Ardından `surum-N/` içindeki her yayın
   dosyasını dönen `gate.files` baytlarıyla birebir karşılaştır (yayın kaydındaki hash'ler bunu tek başına kanıtlamaz).
4. **Yayın kaydı ↔ disk:** `surum-N/yayin_kaydi.json` → `tur = rapor_revizyonu`, `surum = N`, `karar = gecti`;
   `dosyalar` altındaki her dosyanın SHA-256'sını diskten yeniden hesapla, birebir eşleşmeli.
5. **Denetim:** `surum-N/denetim.md` son karar satırı `Karar: gecti`; `Denetlenen paket:` değeri
   `paket_kimligi` ile aynı.
6. **Wiki ↔ yayın (ingest yapıldıysa):** `wiki/raporlar/<tarih>_<slug>.md` içinde `Sürüm: N`, `Denetlenen paket`,
   `rapor.md SHA-256`, `denetim.md SHA-256` 4–5. adımdaki değerlerle aynı; rapor ve denetim bağlantıları tam olarak
   `surum-N/` dosyalarına gidiyor; "Önceki sürümler" bağlantıları var olan dosyalara çıkıyor;
   `wiki/index.md`'de bu rapor için **tek** satır var ve aynı wiki kaydına gidiyor.
7. **İlk yayın korunmuş mu (bayt düzeyinde):** `reports/<tarih>/<slug>/rapor.md` ve `denetim.md` ile
   `work/<koşu>/sentez.md` ve `denetim.md` dosyalarının SHA-256'sını bilinen önceki değerle karşılaştır
   (ilk yayının manifesti / wiki'deki önceki kayıt / `git show <commit>:<yol>`). `git diff --stat` tek başına yetmez.
8. **Satır sonu:** `git check-attr -a -- reports/<tarih>/<slug>/surum-N/rapor.md` → `text: unset` beklenir
   (`reports/.gitattributes`). Yoksa VPS'te SHA-256 tutmaz; bildir, kendiliğinden ekleme.
9. **Commit kapsamı önerisi** (commit atma, yalnız öner): geniş klasör kalıbı değil, bu işe ait doğrulanmış
   dosyaların tek tek listesi — kod/test/doküman ayrı, yayın (`surum-N/` dosyaları, wiki kaydı, `wiki/index.md`)
   ayrı. `src/ybs_panel/` (Antigravity) ve `CLAUDE.md` ayrı karar; katma.
10. **Codex denetimi:** sonuç özetini `codex-cli` (`-s read-only`) ile gönder, kararı kullanıcıya aktar.

## Rapor biçimi
Tek tablo: kontrol · beklenen · bulunan · sonuç (✓/✗). Ardından önerilen commit listesi ve açık kararlar.
Bir ✗ varsa düzeltmeye girişme: nedeni ve ilgili dosya kesitini göster, **dur**.

## Notlar
- `yayin_kaydi.json` içindeki mutlak Windows yolları kayıttır; düzeltme veya yeniden yazma yapılmaz.
- Panel görünümü (varsayılan sürüm, `yayın-1` seçimi) bu skill'in dışındadır: "Bu tasarım/panel işi
  Antigravity'ye yönlendirilmeli" de ve kısa prompt ver.
