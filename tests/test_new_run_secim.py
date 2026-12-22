"""new-run --secim: kaydedilmiş konu seçiminden koşu açma — geçici YBS_HOME; ağ/API yok."""
import hashlib
import io
import json
import re
import os
import shutil
import sqlite3
import tempfile
import threading
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from ybs_asistan import cli, db, konu_secimi as ks
from ybs_asistan.config import load_settings

ROOT = Path(__file__).resolve().parents[1]
TARIH = "2026-12-09"
KONU = {"id": "K12-veri-okuryazarligi", "baslik": "İş zekâsı kullanımında veri okuryazarlığı",
        "arastirma_sorusu": "Veri okuryazarlığı iş zekâsı kullanımıyla nasıl ilişkilidir?", "alan": "Test",
        "anahtar_tr": ["veri okuryazarlığı", "iş zekâsı"], "anahtar_en": ["data literacy", "business intelligence"],
        "dahil": ["hakemli ampirik çalışma"], "haric": [], "durum": "bekliyor"}


class NewRunSecimTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        prof = self.home / "config" / "research_profile.toml"
        prof.write_text(re.sub(r"(?m)^uretim_baslangic_gunu.*$", "", prof.read_text(encoding="utf-8")
                              .split("[konu_secimi]")[0]), encoding="utf-8")  # gerçek üretim başlangıç günü testlere girmez
        (self.home / "plans" / "donemler").mkdir(parents=True)
        (self.home / "plans" / "donemler" / "D01.json").write_text(json.dumps(
            {"id": "D01", "durum": "taslak", "revizyon": 1, "konular": [KONU]}, ensure_ascii=False), encoding="utf-8")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    # --- yardımcılar
    def cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(argv))
        return code, buf.getvalue()

    def belirle(self, **kw):
        buf = io.StringIO()
        argv = ["belirle", "--tarih", TARIH, "--konu-id", KONU["id"], "--gerekce", "test kararı"]
        for k, v in kw.items():
            argv += [f"--{k}", v]
        with redirect_stdout(buf):
            self.assertEqual(ks.main(argv), 0, buf.getvalue())

    def kayit_yolu(self):
        return self.home / "plans" / "konu_secimleri" / f"{TARIH}.json"

    def kayit(self):
        return json.loads(self.kayit_yolu().read_text(encoding="utf-8"))

    def kosular(self):
        p = self.home / "state" / "ybs.sqlite3"
        if not p.exists():
            return []
        c = sqlite3.connect(p)
        try:
            return c.execute("SELECT r.id, r.run_date, r.stage, t.title, t.slug FROM runs r "
                             "JOIN topics t ON t.id=r.topic_id ORDER BY r.id").fetchall()
        finally:
            c.close()

    def work(self):
        return self.home / "work" / f"{TARIH}_{cli.slugify(KONU['baslik'])}"

    # --- mutlu yol
    def test_secimden_kosu_acar_toml_ve_kayit_baglanir(self):
        self.belirle()
        ham = self.kayit_yolu().read_bytes()
        rev = self.kayit()["revizyon"]
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        [(rid, tarih, stage, title, slug)] = self.kosular()
        self.assertEqual((tarih, stage, title), (TARIH, "planned", KONU["baslik"]))
        with (self.work() / "kosu.toml").open("rb") as fh:
            t = tomllib.load(fh)
        self.assertEqual(t["baslik"], KONU["baslik"])
        self.assertEqual(t["slug"], slug)
        self.assertEqual(t["tarih"], TARIH)
        self.assertEqual(t["arastirma_sorusu"], KONU["arastirma_sorusu"])
        self.assertEqual(t["anahtar_tr"], "veri okuryazarlığı; iş zekâsı")
        self.assertEqual(t["anahtar_en"], "data literacy; business intelligence")
        self.assertEqual(t["secim_kaydi"], f"plans/konu_secimleri/{TARIH}.json")
        self.assertEqual(t["secim_sha256"], hashlib.sha256(ham).hexdigest())
        self.assertEqual(t["secim_revizyon"], rev)
        self.assertEqual(t["dahil_olcutleri"], ["hakemli ampirik çalışma"])
        k = self.kayit()
        self.assertEqual(k["kosu"]["run_id"], rid)
        self.assertEqual(k["kosu"]["kayit_sha256"], t["secim_sha256"])
        self.assertEqual(k["kosu"]["work_dir"], f"work/{self.work().name}")
        self.assertEqual(k["revizyon"], rev + 1)
        self.assertEqual(k["gecmis"][-1]["olay"], "kosu_acildi")
        md = self.kayit_yolu().with_suffix(".md").read_text(encoding="utf-8")
        self.assertIn(f"Koşu #{rid}", md)
        self.assertIn(f"Kayıt revizyonu: {rev + 1}", md)

    def test_tirnakli_baslik_gecerli_toml(self):
        self.belirle(baslik='"Self-servis" BI ve veri okuryazarlığı \\ test', soru="Soru \"tırnaklı\" mı?")
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        work = Path(self.home / self.kayit()["kosu"]["work_dir"])
        with (work / "kosu.toml").open("rb") as fh:
            t = tomllib.load(fh)
        self.assertEqual(t["baslik"], '"Self-servis" BI ve veri okuryazarlığı \\ test')
        self.assertEqual(t["arastirma_sorusu"], 'Soru "tırnaklı" mı?')

    # --- yeniden deneme ve eşzamanlılık
    def test_yeniden_deneme_ikinci_kosu_acmaz_kayit_degismez(self):
        self.belirle()
        self.assertEqual(self.cli("new-run", "--secim", TARIH)[0], 0)
        once = self.kayit_yolu().read_bytes()
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        self.assertIn("ikinci koşu açılmadı", out)
        self.assertEqual(len(self.kosular()), 1)
        self.assertEqual(self.kayit_yolu().read_bytes(), once)

    def test_eszamanli_cagri_tek_kosu(self):
        self.belirle()
        kodlar, engel = [], threading.Barrier(4)

        def calis():
            engel.wait()
            kodlar.append(cli.main(["new-run", "--secim", TARIH]))

        with redirect_stdout(io.StringIO()):
            th = [threading.Thread(target=calis) for _ in range(4)]
            for t in th:
                t.start()
            for t in th:
                t.join()
        self.assertEqual(kodlar, [0, 0, 0, 0])
        self.assertEqual(len(self.kosular()), 1)
        self.assertEqual(self.kayit()["kosu"]["run_id"], self.kosular()[0][0])
        self.assertEqual(sum(g["olay"] == "kosu_acildi" for g in self.kayit()["gecmis"]), 1)

    # --- eksik seçim, geçersiz bağımsız değişken
    def test_eksik_secim_hicbir_sey_yazmaz(self):
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 1)
        self.assertIn("seçim kaydı yok", out)
        self.assertEqual(self.kosular(), [])
        self.assertFalse((self.home / "work").exists() and any((self.home / "work").iterdir()))

    def test_secim_ile_elle_alan_ve_farkli_tarih_reddedilir(self):
        self.belirle()
        code, out = self.cli("new-run", "--secim", TARIH, "--title", "Başka")
        self.assertEqual(code, 1, out)
        code, out = self.cli("new-run", "--secim", TARIH, "--date", "2026-12-10")
        self.assertEqual(code, 1, out)
        code, out = self.cli("new-run", "--secim", "2026-13-40")
        self.assertEqual(code, 1, out)
        self.assertEqual(self.kosular(), [])
        self.assertNotIn("kosu", self.kayit())

    def test_title_ve_secim_yoksa_hata(self):
        code, out = self.cli("new-run")
        self.assertEqual(code, 1)
        self.assertIn("--secim", out)

    # --- tarih çakışması
    def test_ayni_tarihte_farkli_konulu_kosu_cakisma(self):
        self.belirle()
        once = self.kayit_yolu().read_bytes()
        self.assertEqual(self.cli("new-run", "--title", "Tamamen başka ERP konusu", "--date", TARIH)[0], 0)
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 2, out)
        self.assertIn("ÇAKIŞMA", out)
        self.assertEqual(len(self.kosular()), 1)
        self.assertEqual(self.kayit_yolu().read_bytes(), once)

    def test_elle_acilmis_ayni_konu_baglanmaz(self):
        self.belirle()
        self.assertEqual(self.cli("new-run", "--title", KONU["baslik"], "--date", TARIH)[0], 0)
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 2, out)
        self.assertIn("bağlı değil", out)
        self.assertEqual(len(self.kosular()), 1)
        self.assertNotIn("kosu", self.kayit())

    def test_baglanan_kayit_belirle_ile_degismez(self):
        self.belirle()
        self.assertEqual(self.cli("new-run", "--secim", TARIH)[0], 0)
        once = self.kayit_yolu().read_bytes()
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = ks.main(["belirle", "--tarih", TARIH, "--baslik", "Başka konu", "--soru", "Başka soru?"])
        self.assertEqual(code, 1, buf.getvalue())
        self.assertEqual(self.kayit_yolu().read_bytes(), once)
        # DB kaybolsa bile kayıttaki koşu bağı değişikliği engeller
        (self.home / "state" / "ybs.sqlite3").unlink()
        for ek in ("-wal", "-shm"):
            Path(str(self.home / "state" / "ybs.sqlite3") + ek).unlink(missing_ok=True)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(ks.main(["belirle", "--tarih", TARIH, "--baslik", "Başka", "--soru", "S?"]), 1)
        self.assertEqual(self.kayit_yolu().read_bytes(), once)
        code, out = self.cli("new-run", "--secim", TARIH)   # bağ var, koşu yok: yeni koşu açılmaz
        self.assertEqual(code, 1, out)
        self.assertEqual(self.kosular(), [])

    # --- yarıda kesilen işlem
    def test_db_adiminda_kesilirse_yeniden_deneme_tamamlar(self):
        self.belirle()
        with mock.patch.object(db, "create_run", side_effect=sqlite3.OperationalError("disk I/O error (test)")):
            code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 1, out)
        self.assertIn("kaldığı yerden", out)
        self.assertTrue((self.work() / "kosu.toml").exists())
        self.assertEqual(self.kosular(), [])
        self.assertNotIn("kosu", self.kayit())
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.kosular()), 1)
        self.assertEqual(self.kayit()["kosu"]["run_id"], self.kosular()[0][0])

    def test_kayit_baglanmadan_kesilirse_ayni_kosuya_baglanir(self):
        self.belirle()
        gercek = ks._yaz
        with mock.patch.object(ks, "_yaz", side_effect=ks.SecimHatasi("Karar KAYDEDİLMEDİ (test)")):
            code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 1, out)
        [(rid, *_)] = self.kosular()
        self.assertNotIn("kosu", self.kayit())
        self.assertIs(ks._yaz, gercek)
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        self.assertEqual([r[0] for r in self.kosular()], [rid])
        self.assertEqual(self.kayit()["kosu"]["run_id"], rid)

    def test_yarim_denemeden_sonra_secim_degisirse_toml_yenilenir(self):
        self.belirle()
        with mock.patch.object(db, "create_run", side_effect=sqlite3.OperationalError("test")):
            self.assertEqual(self.cli("new-run", "--secim", TARIH)[0], 1)
        self.belirle(soru="Daraltılmış yeni soru nedir?")      # DB'de koşu yok: kullanıcı hâlâ değiştirebilir
        self.assertEqual(self.cli("new-run", "--secim", TARIH)[0], 0)
        with (self.work() / "kosu.toml").open("rb") as fh:
            t = tomllib.load(fh)
        self.assertEqual(t["arastirma_sorusu"], "Daraltılmış yeni soru nedir?")
        self.assertEqual(t["secim_sha256"], self.kayit()["kosu"]["kayit_sha256"])

    def test_md_yazilamazsa_bag_json_da_kalir(self):
        self.belirle()
        with mock.patch.object(ks, "_md_yaz", side_effect=PermissionError(13, "Erişim engellendi (test)")):
            code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 2, out)
        self.assertIn("GÜNCELLENEMEDİ", out)
        self.assertIn("kosu", self.kayit())
        code, out = self.cli("new-run", "--secim", TARIH)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.kosular()), 1)

    # --- manuel kullanım korunur
    def test_manuel_new_run_degismedi(self):
        code, out = self.cli("new-run", "--title", "Elle konu", "--kw-tr", "a; b", "--kw-en", "x", "--date", TARIH)
        self.assertEqual(code, 0, out)
        t = (self.home / "work" / f"{TARIH}_elle-konu" / "kosu.toml").read_text(encoding="utf-8")
        self.assertEqual(t, 'baslik = "Elle konu"\nslug = "elle-konu"\ntarih = "2026-12-09"\n'
                            'anahtar_tr = "a; b"\nanahtar_en = "x"\n'
                            '# Bu koşuya özgü daraltmalar (sözleşmeyi gevşetemez):\nyil_araligi = [2015, 2026]\n'
                            'dahil_olcutleri = []\nharic_olcutleri = []\n')


if __name__ == "__main__":
    unittest.main()
