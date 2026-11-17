# Pipeline simülasyonu (sahte sağlayıcı)

**Bu bir SİMÜLASYONDUR.** Başarılı bir yürütme yalnız modüllerin birbirine doğru bağlandığını ve güvenlik
kapılarının çalıştığını gösterir. Gerçek model çağrısı yapılmaz; sahte sağlayıcı sabit metin döndürür.
Sonuç, gerçek model davranışının, sentezin akademik kalitesinin veya iddiaların kaynakta desteklendiğinin
doğrulaması DEĞİLDİR.

## Giriş noktası

CLI komutu yoktur. Yalnız Python'dan çağrılır; sağlayıcılar dışarıdan verilir:

```python
from ybs_asistan.pipeline_sim import run_simulation
sonuc = run_simulation(settings, run_dir, sim_root, synthesizer=sahte_sentezci, auditor=sahte_denetci,
                       paket=None, pdf_secim=None)   # -> SimResult(durum, neden, adimlar, rapor_dizini)
```

Sağlayıcılar `LLMProvider.run(task, packet_dir) -> Result` sözleşmesine uyan nesnelerdir. Örnek sahte
sağlayıcılar: `tests/test_pipeline_sim.py` (`FakeProvider`, `auditor_reply`).

## Sentetik kurulum (bkz. `FetchExtractChainTest.setUp`)

- Proje DIŞINDA geçici bir kök: `config/` kopyası, `settings.toml` yok (örnek ayar: `provider = "manual"`).
- Yeni SQLite DB: `init_db`, `meta('simulasyon_db', '1')` işareti, koşu kaydı. İnsan onayı (`approved`)
  kurulumda insan adına kaydedilir; yürütücü onay üretmez.
- Koşu klasöründe `adaylar.json`, `onay.json`, `sayfa_kontrol.json` (`pdf_kimlik.raw_path` + `raw_sha256`)
  ve `raw/` altında sentetik PDF'ler (`tests/test_fetch_extract.make_pdf`).
- İşaretsiz DB, proje içi yollar veya `reports/` / `work/` / koşu içindeki `sim_root` reddedilir.

## Zincir ve beklenen çıktılar

1. Koşuda hazır paket yoksa: onay doğrulanır → `fetch_extract.build_package` →
   `sim_root/paket_<onay sha12>/` (`kaynaklar.json`, `metin/`, `cikarim_raporu.md`); paket yeniden doğrulanır.
2. Sahte sentez → `check_citations`; geçerse `run_dir/sentez.md`. Taslak: `sim_root/sentez_<girdi sha12>/`.
3. `export_audit` → `sim_root/denetim_<sentez sha12>/`; sahte denetçi; `denetim_manifest.json` ve
   `denetim.md` koşuya otomatik yerleşir; `check_audit_report` + `check_audit_binding`.
4. `sim_root/rapor_SIMULASYON/`: `rapor.md` (ilk satır SİMÜLASYON uyarısı), `denetim.md`, `SIMULASYON.json`.
5. Durum: `run_dir/simulasyon_durum.json` (paket yolu ve hash'leri, girdi kimliği, adım durumları);
   simülasyon DB'sinde `fetched` → `audited` aşamaları. `publish` çağrılmaz.

## Yeniden çalıştırma

- Aynı girdilerle: kayıtlı paket hash'i doğrulanıp yeniden kullanılır; çıkarma, sentez ve denetim çağrıları
  tekrarlanmaz (örnek yürütmede 1/1/1 → 1/1/1).
- onay.json, ham PDF, paket dosyası veya `sentez.md` değişmişse eski tamamlanma kullanılmaz; gerekçeyle durur.
- Belirsiz veya yarıda kalan çağrı (`gonderiliyor` / `belirsiz`) otomatik tekrarlanmaz; insan incelemesi gerekir.
- Onay yoksa, atıf hatası, çıkarma hatası, belirsiz PDF seçimi veya kritik/geçersiz denetimde sonraki aşamaya
  geçilmez.

## Henüz bağlı olmayan adımlar

Gerçek sağlayıcı ve CLI komutu; `duzeltme` sonrası düzeltme turu; gerçek yayın (`publish`) ve wiki aktarımı;
üretilen paketin koşuya kalıcı yerleştirilmesi; anlamsal (iddia–kaynak) doğruluk denetimi.
