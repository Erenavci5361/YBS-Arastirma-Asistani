"""ingest (arşivci) — geçici YBS_HOME; ağ/API/gerçek koşu yok."""
import io
import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan import cli
from ybs_asistan.ingest import SECTION, update_index

from test_audit_gate import GOOD, bind, write_package

ROOT = Path(__file__).resolve().parents[1]
ENTRY = Path("wiki") / "raporlar" / "2026-11-15_ingest-testi.md"


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)
        self.cli("new-run", "--title", "Ingest testi", "--date", "2026-11-15")
        self.work = next((self.home / "work").iterdir())
        for stage, name in (("searched", "adaylar.json"), ("screened", "eleme.md")):
            (self.work / name).write_text("[]", encoding="utf-8")
            self.cli("advance", "1", stage)
        (self.work / "onay.md").write_text("ok", encoding="utf-8")
        self.cli("approve", "1")
        write_package(self.work)
        (self.work / "sentez.md").write_text("# Deneme raporu [taslak]\n\n" + (self.work / "sentez.md").read_text(
            encoding="utf-8"), encoding="utf-8", newline="")
        for st in ("fetched", "extracted", "synthesized"):
            self.assertEqual(self.cli("advance", "1", st)[0], 0)
        pid = bind(self.work, self.home / "denetim_paketi")
        (self.work / "denetim.md").write_text(
            GOOD.replace("Karar:", f"Denetlenen paket: {pid}\nKarar:", 1), encoding="utf-8", newline="")
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    def cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(argv))
        return code, buf.getvalue()

    def db(self, sql, *args):
        c = sqlite3.connect(next(self.home.rglob("*.sqlite3")))
        try:
            return c.execute(sql, args).fetchall()
        finally:
            c.close()

    def stage(self):
        return self.db("SELECT stage, status FROM runs WHERE id=1")[0]

    def wiki_files(self):
        w = self.home / "wiki"
        return sorted(str(p.relative_to(self.home)) for p in w.rglob("*")) if w.exists() else []

    def index_lines(self):
        return [ln for ln in (self.home / "wiki" / "index.md").read_text(encoding="utf-8").splitlines()
                if "](raporlar/2026-11-15_ingest-testi.md)" in ln]

    def test_rejected_before_publish_without_changes(self):
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 1)
        self.assertIn("published", out)
        self.assertEqual(self.wiki_files(), [])
        self.assertEqual(self.stage()[0], "audited")

    def test_ingest_writes_entry_index_and_advances(self):
        self.assertEqual(self.cli("publish", "1")[0], 0)
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stage(), ("wiki_ingested", "done"))
        entry = self.home / ENTRY
        self.assertTrue(entry.is_file())
        text = entry.read_text(encoding="utf-8")
        self.assertIn("# Deneme raporu [taslak]", text)
        self.assertIn("karar: gecti", text)
        self.assertEqual(len(self.index_lines()), 1)
        self.assertIn("\\[taslak\\]", self.index_lines()[0])     # bağlantı metni kaçışlı
        report = next((self.home / "reports").rglob("rapor.md"))
        link = text.split("[rapor.md](", 1)[1].split(")", 1)[0]
        self.assertEqual((entry.parent / link).resolve(), report.resolve())
        self.assertEqual((entry.parent / link).read_bytes(), (self.work / "sentez.md").read_bytes())

    def test_second_run_is_idempotent(self):
        self.cli("publish", "1")
        self.assertEqual(self.cli("ingest", "1")[0], 0)
        entry, index = self.home / ENTRY, self.home / "wiki" / "index.md"
        before = (entry.read_bytes(), index.read_bytes(), self.wiki_files())
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("değişmedi", out)
        self.assertIn("zaten 'wiki_ingested'", out)
        self.assertEqual(before, (entry.read_bytes(), index.read_bytes(), self.wiki_files()))
        self.assertEqual(len(self.index_lines()), 1)
        self.assertEqual(len(self.db("SELECT 1 FROM stage_log WHERE stage='wiki_ingested' AND event='completed'")), 1)

    def test_existing_index_content_preserved(self):
        w = self.home / "wiki"
        w.mkdir()
        (w / "index.md").write_text("# Wiki dizini\n\n- `kavramlar/` — kavram sayfaları\n", encoding="utf-8")
        self.cli("publish", "1")
        self.assertEqual(self.cli("ingest", "1")[0], 0)
        idx = (w / "index.md").read_text(encoding="utf-8")
        self.assertIn("- `kavramlar/` — kavram sayfaları", idx)
        self.assertEqual(idx.count(SECTION), 1)

    def test_tampered_published_report_rejected(self):
        self.cli("publish", "1")
        report = next((self.home / "reports").rglob("rapor.md"))
        report.write_text("değişti", encoding="utf-8")
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 1)
        self.assertIn("rapor.md", out)
        self.assertEqual(self.wiki_files(), [])
        self.assertEqual(self.stage()[0], "published")

    def test_changed_inputs_after_publish_rejected(self):
        self.cli("publish", "1")
        (self.work / "metin" / "A01.txt").write_text("değişti", encoding="utf-8")
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 1)
        self.assertIn("Denetim bağı", out)
        self.assertEqual(self.wiki_files(), [])
        self.assertEqual(self.stage()[0], "published")

    def test_advance_points_to_ingest(self):
        code, out = self.cli("advance", "1", "wiki_ingested")
        self.assertEqual(code, 2)
        self.assertIn("'ingest'", out)


class UpdateIndexTest(unittest.TestCase):
    def test_no_duplicates_and_sorted(self):
        t = update_index("# Wiki dizini\n", "raporlar/b.md", "- [B](raporlar/b.md) — x")
        t = update_index(t, "raporlar/a.md", "- [A](raporlar/a.md) — x")
        t = update_index(t, "raporlar/b.md", "- [B2](raporlar/b.md) — y")
        items = [ln for ln in t.splitlines() if ln.startswith("- [")]
        self.assertEqual(items, ["- [A](raporlar/a.md) — x", "- [B2](raporlar/b.md) — y"])
        self.assertEqual(t.count(SECTION), 1)
        self.assertEqual(update_index(t, "raporlar/b.md", "- [B2](raporlar/b.md) — y"), t)


if __name__ == "__main__":
    unittest.main()
