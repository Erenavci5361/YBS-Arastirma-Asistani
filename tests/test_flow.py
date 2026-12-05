"""Manuel akışın uçtan uca kuru denemesi (geçici YBS_HOME, ağ/API yok)."""
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan import cli

ROOT = Path(__file__).resolve().parents[1]


class ManualFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(argv))
        return code, buf.getvalue()

    def test_full_flow(self):
        self.assertEqual(self.run_cli("new-run", "--title", "Self-servis iş zekâsı", "--date", "2026-11-15")[0], 0)
        work = next((self.home / "work").iterdir())

        self.assertEqual(self.run_cli("advance", "1", "searched")[0], 1)  # kanıt dosyası yok
        (work / "adaylar.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "searched")[0], 0)
        (work / "eleme.md").write_text("x", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "screened")[0], 0)

        self.assertEqual(self.run_cli("advance", "1", "approved")[0], 2)  # yalnız approve ile
        self.assertEqual(self.run_cli("approve", "1")[0], 1)              # onay.md yok
        (work / "onay.md").write_text("ok", encoding="utf-8")
        self.assertEqual(self.run_cli("approve", "1")[0], 0)

        (work / "kaynaklar.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "fetched")[0], 0)
        (work / "metin").mkdir()
        (work / "metin" / "a.txt").write_text("t", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "extracted")[0], 0)
        (work / "sentez.md").write_text("# sentez", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "synthesized")[0], 0)

        from ybs_asistan.audit_export import export_audit
        (work / "kaynaklar.json").write_text(json.dumps({"kaynaklar": [
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt"}]}),
            encoding="utf-8")
        (work / "metin" / "A01.txt").write_text("# A01\n=== [PDF sayfa 1] ===\nx\n", encoding="utf-8")
        (work / "sentez.md").write_text("## Bulgular\nB [A01, s. 1].\n", encoding="utf-8")
        ap = export_audit(work, work / "sentez.md", self.home / "denetim_paketi")
        shutil.copyfile(self.home / "denetim_paketi" / "manifest.json", work / "denetim_manifest.json")
        table = (f"Denetlenen paket: {ap.manifest['paket_kimligi']}\n"
                 "| No | İddia | Kaynak | Konum | Sonuç | Ciddiyet |\n|---|---|---|---|---|---|\n")
        (work / "denetim.md").write_text(table + "| 1 | x | A01 | s. 1 | dogrulanamadi | onemli |\nKarar: duzeltme\n",
                                         encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "audited")[0], 1)
        self.assertEqual(self.run_cli("publish", "1")[0], 1)              # denetimden geçmedi
        (work / "denetim.md").write_text(table + "| 1 | x | A01 | s. 1 | desteklendi | onemli |\nKarar: gecti\n",
                                         encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "audited")[0], 0)
        self.assertEqual(self.run_cli("publish", "1")[0], 0)

        out = self.home / "reports" / "2026-11-15"
        self.assertTrue(any(out.glob("*/rapor.md")))
        code, text = self.run_cli("resume")
        self.assertIn("1", text)  # wiki_ingested bekliyor -> hâlâ yarım iş


    def test_set_title_updates_db_only_with_reason(self):
        from ybs_asistan import db
        self.assertEqual(self.run_cli("new-run", "--title", "Eski başlık", "--slug", "konu-x", "--date", "2026-11-20")[0], 0)
        work = next((self.home / "work").iterdir())
        kosu_before = (work / "kosu.toml").read_bytes()
        self.assertEqual(self.run_cli("set-title", "1", "--title", "Yeni başlık", "--reason", " ")[0], 1)
        self.assertEqual(self.run_cli("set-title", "1", "--title", "iki\nsatır", "--reason", "r")[0], 1)
        self.assertEqual(self.run_cli("set-title", "1", "--title", "Eski başlık", "--reason", "r")[0], 1)
        self.assertEqual(self.run_cli("set-title", "9", "--title", "Yeni", "--reason", "r")[0], 1)
        code, out = self.run_cli("set-title", "1", "--title", " Yeni başlık ", "--reason", "soru daraltıldı")
        self.assertEqual(code, 0, out)
        self.assertIn("Yeni başlık", self.run_cli("status")[1])
        self.assertEqual((work / "kosu.toml").read_bytes(), kosu_before)    # dosya değişmez
        with db.session(self.home / "state" / "ybs.sqlite3") as c:
            run = c.execute("SELECT r.stage, r.work_dir, t.slug, t.title FROM runs r JOIN topics t "
                            "ON t.id=r.topic_id WHERE r.id=1").fetchone()
            log = c.execute("SELECT stage, note FROM stage_log WHERE event='title_changed'").fetchall()
        self.assertEqual((run["stage"], run["slug"], run["title"]), ("planned", "konu-x", "Yeni başlık"))
        self.assertEqual(Path(run["work_dir"]), work)
        self.assertEqual(len(log), 1)
        self.assertIn("'Eski başlık' -> 'Yeni başlık': soru daraltıldı", log[0]["note"])

    def _titles_and_log(self):
        from ybs_asistan import db
        with db.session(self.home / "state" / "ybs.sqlite3") as c:
            titles = [r["title"] for r in c.execute(
                "SELECT t.title FROM runs r JOIN topics t ON t.id=r.topic_id ORDER BY r.id")]
            log = c.execute("SELECT COUNT(*) FROM stage_log WHERE event='title_changed'").fetchone()[0]
            upd = [r["updated_at"] for r in c.execute("SELECT updated_at FROM runs ORDER BY id")]
        return titles, log, upd

    def test_set_title_rejected_when_topic_shared_by_two_runs(self):
        for d in ("2026-11-20", "2026-11-21"):     # aynı slug -> aynı konu kaydı, iki koşu
            self.assertEqual(self.run_cli("new-run", "--title", "Ortak", "--slug", "ortak", "--date", d)[0], 0)
        before = self._titles_and_log()
        self.assertEqual(before[0], ["Ortak", "Ortak"])
        for rid in ("1", "2"):
            code, out = self.run_cli("set-title", rid, "--title", "Yalnız bu koşu", "--reason", "r")
            self.assertEqual(code, 1)
            self.assertIn("2 koşu tarafından paylaşılıyor", out)
        self.assertEqual(self._titles_and_log(), before)          # başlık, kayıt ve updated_at değişmedi

    def test_set_title_update_and_log_are_one_transaction(self):
        from ybs_asistan import db
        self.assertEqual(self.run_cli("new-run", "--title", "Eski", "--slug", "tek", "--date", "2026-11-20")[0], 0)
        before = self._titles_and_log()
        orig = db.log_stage

        def boom(conn, run_id, stage, event, note=None):
            if event == "title_changed":
                raise RuntimeError("kayıt yazılamadı")
            return orig(conn, run_id, stage, event, note)

        db.log_stage = boom
        try:
            with self.assertRaises(RuntimeError):
                self.run_cli("set-title", "1", "--title", "Yeni", "--reason", "r")
        finally:
            db.log_stage = orig
        self.assertEqual(self._titles_and_log(), before)          # kayıt yazılamazsa başlık da geri alınır
        self.assertEqual(self.run_cli("set-title", "1", "--title", "Yeni", "--reason", "r")[0], 0)
        titles, log, _ = self._titles_and_log()
        self.assertEqual((titles, log), (["Yeni"], 1))


if __name__ == "__main__":
    unittest.main()
