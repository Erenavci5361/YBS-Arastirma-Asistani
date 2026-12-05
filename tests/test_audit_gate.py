"""advance(audited) ve publish denetim kapıları — geçici YBS_HOME; ağ/API/gerçek koşu yok."""
import io
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan import cli
from ybs_asistan.audit_export import export_audit

ROOT = Path(__file__).resolve().parents[1]
HEAD = "## Bulgular tablosu\n| No | İddia | Kaynak | Konum | Sonuç | Ciddiyet |\n|---|---|---|---|---|---|\n"
GOOD = HEAD + "| 1 | x | A01 | PDF sayfa 2 | desteklendi | onemli |\n| 2 | y | A02 | özet | kismen | kucuk |\nKarar: gecti\n"
CRITICAL = HEAD + "| 1 | x | A01 | s. 2 | desteklendi | kritik |\nKarar: gecti\n"
BAD = {
    "eksik_tablo": "Her şey iyi.\nKarar: gecti\n",
    "bos": "",
    "dogrulanamayan_onemli": HEAD + "| 1 | x | A01 | s. 2 | dogrulanamadi | onemli |\nKarar: gecti\n",
    "celiskili": HEAD + "| 1 | x | A01 | s. 2 | desteklendi | onemli |\nKarar: reddedildi\nKarar: gecti\n",
    "iki_karar": HEAD + "| 1 | x | A01 | s. 2 | desteklendi | onemli |\nKarar: gecti\nKarar: gecti\n",
    "karar_son_degil": HEAD + "Karar: gecti\n| 1 | x | A01 | s. 2 | desteklendi | onemli |\n",
    "yalniz_hazirlanmis": "# İstem paketi: denetim (auditor)\n\"denetim_durumu\": \"hazirlandi_denetlenmedi\"\n"
                          + HEAD + "| 1 | x | A01 | s. 2 | desteklendi | onemli |\nKarar: gecti\n",
    "reddedildi": HEAD + "| 1 | x | A01 | s. 2 | desteklendi | onemli |\nKarar: reddedildi\n",
}


SENTEZ = "## Giriş ve kapsam\nK.\n\n## Bulgular\nBulgu (Deneme, 2024) [A01, s. 2].\n\n## Kanıt sınırları\n-\n\n## Kaynakça\nDeneme.\n"


def write_package(work: Path):
    (work / "kaynaklar.json").write_text(json.dumps({"kaynaklar": [
        {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
         "yazarlar": ["Deneme, A."], "yil": 2024, "baslik": "S"}]}), encoding="utf-8")
    (work / "metin").mkdir(exist_ok=True)
    (work / "metin" / "A01.txt").write_text("# A01 | tam_metin\n=== [PDF sayfa 2] ===\nbulgu\n", encoding="utf-8")
    (work / "sentez.md").write_text(SENTEZ, encoding="utf-8", newline="")


def bind(work: Path, out: Path) -> str:
    """audit-export ile gerçek denetim paketi üretir ve manifesti koşuya bağlantı olarak kopyalar."""
    ap = export_audit(work, work / "sentez.md", out)
    shutil.copyfile(out / "manifest.json", work / "denetim_manifest.json")
    return ap.manifest["paket_kimligi"]


class AuditGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)
        self.cli("new-run", "--title", "Kapı testi", "--date", "2026-11-15")
        self.work = next((self.home / "work").iterdir())
        for stage, name in (("searched", "adaylar.json"), ("screened", "eleme.md")):
            (self.work / name).write_text("[]", encoding="utf-8")
            self.cli("advance", "1", stage)
        (self.work / "onay.md").write_text("ok", encoding="utf-8")
        self.cli("approve", "1")
        write_package(self.work)
        self.cli("advance", "1", "fetched")
        self.cli("advance", "1", "extracted")
        self.assertEqual(self.cli("advance", "1", "synthesized")[0], 0)
        self.pid = bind(self.work, self.home / "denetim_paketi")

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

    def audit(self, text, pid=None):
        if "Karar:" in text and "hazirlandi" not in text:
            text = text.replace("Karar:", f"Denetlenen paket: {pid or self.pid}\nKarar:", 1)
        (self.work / "denetim.md").write_text(text, encoding="utf-8", newline="")

    def state(self):
        db = next(self.home.rglob("*.sqlite3"))
        c = sqlite3.connect(db)
        try:
            snap = tuple(c.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall()
                         for t in ("runs", "audits", "stage_log"))
        finally:
            c.close()
        reports = sorted(str(p.relative_to(self.home)) for p in (self.home / "reports").rglob("*")) \
            if (self.home / "reports").exists() else []
        return snap, reports

    def test_valid_pass_accepted_and_published(self):
        self.audit(GOOD)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        self.assertEqual(self.cli("publish", "1")[0], 0)
        self.assertTrue(any((self.home / "reports").rglob("rapor.md")))

    def test_critical_pass_rejected_on_advance_without_state_change(self):
        self.audit(CRITICAL)
        before = self.state()
        code, out = self.cli("advance", "1", "audited")
        self.assertEqual(code, 1)
        self.assertIn("kritik", out)
        self.assertEqual(before, self.state())

    def test_critical_pass_rejected_on_publish_without_state_change(self):
        self.audit(GOOD)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        self.audit(CRITICAL)                               # denetimden sonra rapor değiştirilirse
        before = self.state()
        code, out = self.cli("publish", "1")
        self.assertEqual(code, 1)
        self.assertIn("yayın yapılmadı", out)
        self.assertEqual(before, self.state())
        self.assertFalse((self.home / "reports").exists() and any((self.home / "reports").rglob("rapor.md")))

    def test_bad_reports_rejected_without_state_change(self):
        for name, text in BAD.items():
            with self.subTest(name):
                self.audit(text)
                before = self.state()
                self.assertEqual(self.cli("advance", "1", "audited")[0], 1)
                self.assertEqual(before, self.state())
        (self.work / "denetim.md").unlink()
        before = self.state()
        self.assertEqual(self.cli("advance", "1", "audited")[0], 1)
        self.assertEqual(before, self.state())

    def test_bad_reports_rejected_on_publish(self):
        self.audit(GOOD)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        for name, text in BAD.items():
            with self.subTest(name):
                self.audit(text)
                before = self.state()
                self.assertEqual(self.cli("publish", "1")[0], 1)
                self.assertEqual(before, self.state())

    def test_revision_does_not_allow_publish(self):
        self.audit(HEAD + "| 1 | x | A01 | s. 2 | dogrulanamadi | onemli |\nKarar: duzeltme\n")
        self.assertEqual(self.cli("advance", "1", "audited")[0], 1)
        before = self.state()
        self.assertEqual(self.cli("publish", "1")[0], 1)
        self.assertEqual(before, self.state())


    # --- hash bağlantısı
    def test_binding_rejects_changed_inputs_on_advance(self):
        changes = {
            "sentez": lambda: (self.work / "sentez.md").write_text(SENTEZ + "\nek", encoding="utf-8", newline=""),
            "kaynaklar.json": lambda: (self.work / "kaynaklar.json").write_text(
                (self.work / "kaynaklar.json").read_text(encoding="utf-8") + " ", encoding="utf-8"),
            "metin A01": lambda: (self.work / "metin" / "A01.txt").write_text("# A01\ndegisti\n", encoding="utf-8"),
        }
        self.audit(GOOD)
        files = (self.work / "sentez.md", self.work / "kaynaklar.json", self.work / "metin" / "A01.txt")
        for name, change in changes.items():
            with self.subTest(name):
                saved = {p: p.read_bytes() for p in files}
                change()
                before = self.state()
                code, out = self.cli("advance", "1", "audited")
                self.assertEqual(code, 1)
                self.assertIn(name, out)
                self.assertEqual(before, self.state())
                for p, b in saved.items():
                    p.write_bytes(b)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)          # geri alınınca bağlantı geçerli

    def test_old_pass_unusable_after_change_on_publish(self):
        self.audit(GOOD)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        (self.work / "metin" / "A01.txt").write_text("# A01\ndegisti\n", encoding="utf-8")
        before = self.state()
        code, out = self.cli("publish", "1")
        self.assertEqual(code, 1)
        self.assertIn("metin A01", out)
        self.assertEqual(before, self.state())

    def test_missing_or_mismatched_binding(self):
        before = self.state()
        self.audit(GOOD, pid="0" * 64)                                        # başka paketin raporu
        self.assertIn("eşleşmiyor", self.cli("advance", "1", "audited")[1])
        (self.work / "denetim.md").write_text(GOOD, encoding="utf-8")         # kimlik satırı yok (eski rapor)
        self.assertIn("Denetlenen paket", self.cli("advance", "1", "audited")[1])
        self.audit(GOOD)
        (self.work / "denetim_manifest.json").unlink()                        # bağlantı yok
        self.assertIn("bulunamadı", self.cli("advance", "1", "audited")[1])
        (self.work / "denetim_manifest.json").write_text("{bozuk", encoding="utf-8")
        self.assertIn("bozuk", self.cli("advance", "1", "audited")[1])
        self.assertEqual(before, self.state())

    def test_new_manifest_for_changed_sentez_does_not_revive_old_report(self):
        self.audit(GOOD)                                                      # eski paket kimliğiyle gecti
        (self.work / "sentez.md").write_text(SENTEZ + "\nek", encoding="utf-8", newline="")
        (self.work / "denetim_manifest.json").unlink()
        bind(self.work, self.home / "denetim_paketi_2")                       # yeni girdiler için yeni manifest
        before = self.state()
        code, out = self.cli("advance", "1", "audited")
        self.assertEqual(code, 1)
        self.assertIn("eşleşmiyor", out)
        self.assertEqual(before, self.state())

    def test_process_attachment_change_breaks_binding(self):
        ek = self.home / "surec_dogrulama.md"
        ek.write_text("# Süreç eki\nA01 onay kaydı.\n", encoding="utf-8")
        (self.work / "denetim_manifest.json").unlink()
        ap = export_audit(self.work, self.work / "sentez.md", self.home / "denetim_paketi_ek", surec_eki=ek)
        shutil.copyfile(ap.out_dir / "manifest.json", self.work / "denetim_manifest.json")
        pid = ap.manifest["paket_kimligi"]
        self.assertNotEqual(pid, self.pid)
        self.audit(GOOD, pid=self.pid)                                        # eksiz paketin raporu kabul edilmez
        self.assertIn("eşleşmiyor", self.cli("advance", "1", "audited")[1])
        self.audit(GOOD, pid=pid)
        saved = ek.read_bytes()
        ek.write_text("# Süreç eki\nsonradan değişti\n", encoding="utf-8")
        before = self.state()
        code, out = self.cli("advance", "1", "audited")
        self.assertEqual(code, 1)
        self.assertIn("süreç eki", out)
        self.assertEqual(before, self.state())
        man = json.loads((self.work / "denetim_manifest.json").read_text(encoding="utf-8"))
        man["surec_eki_sha256"] = None                                        # bozuk ek alanı
        (self.work / "denetim_manifest.json").write_text(json.dumps(man), encoding="utf-8")
        self.assertIn("süreç eki alanları bozuk", self.cli("advance", "1", "audited")[1])
        shutil.copyfile(ap.out_dir / "manifest.json", self.work / "denetim_manifest.json")
        ek.write_bytes(saved)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)          # ek geri gelince bağ geçerli

    def test_binding_alone_is_not_semantic_pass(self):
        self.audit(CRITICAL)                                                  # bağlantı geçerli, rapor kritik
        self.assertEqual(self.cli("advance", "1", "audited")[0], 1)


if __name__ == "__main__":
    unittest.main()
