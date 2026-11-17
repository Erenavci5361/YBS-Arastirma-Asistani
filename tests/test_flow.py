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


if __name__ == "__main__":
    unittest.main()
