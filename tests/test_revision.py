"""publish-revision — denetimli rapor revizyonu. Geçici YBS_HOME; ağ/API/gerçek koşu yok.

Senaryolar: ilk yayın korunur, revizyon surum-2 olur, yanlış paket / değişmiş girdi reddedilir,
tekrarlı çağrı mükerrer sürüm üretmez, kesintiden sonra yeniden deneme yayını bozmaz, arşivci ve panel
yeni sürümü gösterir.
"""
import io
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from ybs_asistan import cli
from ybs_asistan.audit_export import export_audit
from ybs_panel import archive

from test_audit_gate import GOOD, HEAD, bind, write_package

ROOT = Path(__file__).resolve().parents[1]
ENTRY = Path("wiki") / "raporlar" / "2026-11-15_revizyon-testi.md"
REV_SENTEZ_EK = "\nDüzeltme notu: yayın yılı dergi sayısının yılıdır.\n"


class RevisionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)
        self.cli("new-run", "--title", "Revizyon testi", "--date", "2026-11-15")
        self.work = next((self.home / "work").iterdir())
        for stage, name in (("searched", "adaylar.json"), ("screened", "eleme.md")):
            (self.work / name).write_text("[]", encoding="utf-8")
            self.cli("advance", "1", stage)
        (self.work / "onay.md").write_text("ok", encoding="utf-8")
        self.cli("approve", "1")
        write_package(self.work)
        (self.work / "sentez.md").write_text("# Revizyon raporu\n\n" + (self.work / "sentez.md").read_text(
            encoding="utf-8"), encoding="utf-8", newline="")
        for st in ("fetched", "extracted", "synthesized"):
            self.assertEqual(self.cli("advance", "1", st)[0], 0)
        pid = bind(self.work, self.home / "denetim_paketi")
        (self.work / "denetim.md").write_text(GOOD.replace("Karar:", f"Denetlenen paket: {pid}\nKarar:", 1),
                                              encoding="utf-8", newline="")
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        self.base = self.home / "reports" / "2026-11-15" / "revizyon-testi"

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    # ------------------------------------------------------------ yardımcılar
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

    def publish_first(self):
        self.assertEqual(self.cli("publish", "1")[0], 0)
        self.assertEqual(self.cli("ingest", "1")[0], 0)
        self.first = {p.name: p.read_bytes() for p in self.base.iterdir() if p.is_file()}

    def make_revision(self, name="duzeltme-1", *, kosu_klasoru=None, extra_source=False, verdict_text=None,
                      packet_name="paket_v2", audit_name="denetim_rev"):
        """Düzeltilmiş taslak + yeni kaynak paketi + audit-export + denetçi raporu. Döner: (taslak, denetim, pid)."""
        draft = self.work / name
        draft.mkdir()
        (draft / "sentez.md").write_text((self.work / "sentez.md").read_text(encoding="utf-8") + REV_SENTEZ_EK,
                                         encoding="utf-8", newline="")
        (draft / "kaynak_tablosu.md").write_text("| Kaynak | Yıl |\n|---|---|\n| A01 | 2025 |\n", encoding="utf-8")
        (draft / "surec_eki.md").write_text("Yayın yılı düzeltmesi.\n", encoding="utf-8")
        packet = self.home / packet_name
        packet.mkdir()
        shutil.copytree(self.work / "metin", packet / "metin")
        kj = json.loads((self.work / "kaynaklar.json").read_text(encoding="utf-8"))
        kj["kosu_klasoru"] = str(kosu_klasoru or self.work)
        kj["kaynaklar"][0]["yil"] = 2025
        if extra_source:                                           # onaylı kümede olmayan yeni kaynak
            (packet / "metin" / "A02.txt").write_text("# A02 | yalnizca_ozet\n=== [Özet] ===\nözet\n",
                                                                     encoding="utf-8")
            kj["kaynaklar"].append({"aday_no": "A02", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet",
                                    "metin": "metin/A02.txt", "yazarlar": ["Yeni, B."], "yil": 2025, "baslik": "Y"})
        (packet / "kaynaklar.json").write_text(json.dumps(kj), encoding="utf-8")
        out = self.home / audit_name
        ap = export_audit(packet, draft / "sentez.md", out, draft / "surec_eki.md")
        pid = ap.manifest["paket_kimligi"]
        text = verdict_text if verdict_text is not None else GOOD
        (out / "denetim.md").write_text(text.replace("Karar:", f"Denetlenen paket: {pid}\nKarar:", 1),
                                        encoding="utf-8", newline="")
        return draft, out, pid

    def revise(self, draft, audit):
        return self.cli("publish-revision", "1", "--taslak", str(draft), "--denetim", str(audit))

    def versions(self):
        return sorted(p.name for p in self.base.iterdir() if p.is_dir())

    def assert_first_intact(self):
        self.assertEqual({p.name: p.read_bytes() for p in self.base.iterdir() if p.is_file()}, self.first)

    def assert_nothing_recorded(self):
        self.assertEqual(self.db("SELECT COUNT(*) FROM audits WHERE run_id=1")[0][0], 1)
        self.assertEqual(self.db("SELECT COUNT(*) FROM stage_log WHERE event LIKE 'revision_%'")[0][0], 0)

    # ------------------------------------------------------------ senaryolar
    def test_first_publish_unchanged_and_revision_needs_published_run(self):
        draft, audit, _ = self.make_revision()
        code, out = self.revise(draft, audit)                      # koşu henüz yalnız 'audited'
        self.assertEqual(code, 1)
        self.assertIn("yayımlanmış koşu", out)
        self.assertFalse(self.base.exists())
        self.publish_first()
        self.assertEqual(sorted(self.first), ["denetim.md", "rapor.md"])
        self.assertEqual(self.versions(), [])
        self.assertEqual(self.db("SELECT stage, status FROM runs WHERE id=1")[0], ("wiki_ingested", "done"))

    def test_revision_published_as_surum_2_and_recorded(self):
        self.publish_first()
        stage_before = self.db("SELECT stage, status FROM runs WHERE id=1")[0]
        draft, audit, pid = self.make_revision()
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 0, out)
        self.assertIn("sürüm 2", out)
        self.assertEqual(self.versions(), ["surum-2"])
        self.assert_first_intact()
        v2 = self.base / "surum-2"
        self.assertEqual((v2 / "rapor.md").read_bytes(), (draft / "sentez.md").read_bytes())
        self.assertEqual((v2 / "denetim.md").read_bytes(), (audit / "denetim.md").read_bytes())
        self.assertEqual((v2 / "surec_eki.md").read_bytes(), (draft / "surec_eki.md").read_bytes())
        self.assertEqual((v2 / "kaynak_tablosu.md").read_bytes(), (draft / "kaynak_tablosu.md").read_bytes())
        self.assertEqual((v2 / "denetim_manifest.json").read_bytes(), (audit / "manifest.json").read_bytes())
        rec = json.loads((v2 / "yayin_kaydi.json").read_text(encoding="utf-8"))
        self.assertEqual((rec["paket_kimligi"], rec["surum"]), (pid, 2))
        # motor kaydı: yeni denetim turu + iki olay; koşu aşaması/durumu değişmedi, eski denetim duruyor
        audits = self.db("SELECT round, verdict, report_path FROM audits WHERE run_id=1 ORDER BY round")
        self.assertEqual([(r, v) for r, v, _ in audits], [(1, "gecti"), (2, "gecti")])
        self.assertEqual(Path(audits[1][2]).resolve(), (audit / "denetim.md").resolve())
        events = [e for (e,) in self.db("SELECT event FROM stage_log WHERE event LIKE 'revision_%' ORDER BY id")]
        self.assertEqual(events, ["revision_audited", "revision_published"])
        self.assertEqual(self.db("SELECT stage, status FROM runs WHERE id=1")[0], stage_before)
        self.assertEqual((self.work / "denetim.md").read_text(encoding="utf-8").count("Karar: gecti"), 1)

    def test_wrong_packages_rejected(self):
        self.publish_first()
        cases = {
            "başka koşu": dict(kosu_klasoru=self.home / "work" / "2026-11-14_baska-kosu"),
            "kaynak kümesi değişti": dict(extra_source=True),
            "karar duzeltme": dict(verdict_text=HEAD + "| 1 | x | A01 | s. 2 | kismen | onemli |\nKarar: duzeltme\n"),
        }
        for i, (label, kw) in enumerate(cases.items()):
            with self.subTest(label):
                draft, audit, _ = self.make_revision(f"duzeltme-{i}", packet_name=f"p{i}", audit_name=f"d{i}", **kw)
                code, out = self.revise(draft, audit)
                self.assertEqual(code, 1, out)
                self.assertIn("Revizyon yayımlanmadı", out)
        # başka paketin kimliğini taşıyan denetim raporu
        draft, audit, _ = self.make_revision("duzeltme-x", packet_name="px", audit_name="dx")
        _, audit_y, pid_y = self.make_revision("duzeltme-y", packet_name="py", audit_name="dy")
        (audit / "denetim.md").write_text(GOOD.replace("Karar:", f"Denetlenen paket: {'0' * 64}\nKarar:", 1),
                                          encoding="utf-8", newline="")
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 1)
        self.assertIn("paket kimliği", out)
        # denetim paketi başka bir taslak için
        code, out = self.revise(draft, audit_y)
        self.assertEqual(code, 1)
        self.assertIn("bu taslağın sentezi için hazırlanmamış", out)
        self.assertEqual(self.versions(), [])
        self.assert_first_intact()
        self.assert_nothing_recorded()

    def test_changed_inputs_rejected(self):
        self.publish_first()
        for i, target in enumerate(("sentez.md", "surec_eki.md")):
            with self.subTest(target):
                draft, audit, _ = self.make_revision(f"duzeltme-{i}", packet_name=f"p{i}", audit_name=f"d{i}")
                with open(draft / target, "a", encoding="utf-8") as fh:
                    fh.write("denetimden sonra eklendi\n")
                code, out = self.revise(draft, audit)
                self.assertEqual(code, 1)
                self.assertIn("değişmiş girdi", out)
        draft, audit, _ = self.make_revision("duzeltme-k", packet_name="pk", audit_name="dk")
        (self.home / "pk" / "metin" / "A01.txt").write_text("değişti", encoding="utf-8")
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 1)
        self.assertIn("metin A01", out)
        self.assertEqual(self.versions(), [])
        self.assert_first_intact()
        self.assert_nothing_recorded()

    def test_repeated_call_creates_no_duplicate(self):
        self.publish_first()
        draft, audit, _ = self.make_revision()
        self.assertEqual(self.revise(draft, audit)[0], 0)
        snap = {p.name: p.read_bytes() for p in (self.base / "surum-2").iterdir()}
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 0, out)
        self.assertIn("Değişmedi", out)
        self.assertEqual(self.versions(), ["surum-2"])
        self.assertEqual({p.name: p.read_bytes() for p in (self.base / "surum-2").iterdir()}, snap)
        self.assertEqual(self.db("SELECT COUNT(*) FROM audits WHERE run_id=1")[0][0], 2)
        self.assertEqual(self.db("SELECT COUNT(*) FROM stage_log WHERE event='revision_published'")[0][0], 1)
        # kayıtlı yayın elle bozulursa yeniden deneme onu onarmaz ve yeni sürüm açmaz
        (self.base / "surum-2" / "rapor.md").write_text("bozuldu", encoding="utf-8")
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 1)
        self.assertIn("eşleşmiyor", out)
        self.assertEqual(self.versions(), ["surum-2"])

    def test_interrupted_publish_retry_adopts_folder(self):
        self.publish_first()
        draft, audit, _ = self.make_revision()
        with mock.patch("ybs_asistan.db.log_stage", side_effect=RuntimeError("kesinti")):
            with self.assertRaises(RuntimeError):
                self.revise(draft, audit)
        self.assertEqual(self.versions(), ["surum-2"])            # dosyalar görünür, kayıt geri alındı
        self.assert_nothing_recorded()
        self.assertFalse(list((self.home / "reports").glob(".yayin-yarim-*")))
        code, out = self.revise(draft, audit)
        self.assertEqual(code, 0, out)
        self.assertIn("benimsendi", out)
        self.assertEqual(self.versions(), ["surum-2"])
        self.assert_first_intact()
        self.assertEqual(self.db("SELECT COUNT(*) FROM stage_log WHERE event='revision_published'")[0][0], 1)

    def test_write_failure_leaves_no_partial_version(self):
        self.publish_first()
        draft, audit, _ = self.make_revision()
        with mock.patch("ybs_asistan.revision.os.rename", side_effect=OSError("disk")):
            code, out = self.revise(draft, audit)
        self.assertEqual(code, 1)
        self.assertEqual(self.versions(), [])
        self.assertFalse(list((self.home / "reports").glob(".yayin-yarim-*")))
        self.assert_first_intact()
        self.assert_nothing_recorded()

    def test_ingest_links_wiki_to_new_version_and_panel_defaults_to_it(self):
        self.publish_first()
        draft, audit, pid = self.make_revision()
        self.assertEqual(self.revise(draft, audit)[0], 0)
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("revision_ingested", out)
        entry = self.home / ENTRY
        text = entry.read_text(encoding="utf-8")
        link = text.split("[rapor.md](", 1)[1].split(")", 1)[0]
        self.assertEqual((entry.parent / link).resolve(), (self.base / "surum-2" / "rapor.md").resolve())
        self.assertIn(f"`{pid}`", text)
        self.assertIn("Sürüm: 2", text)
        prev = text.split("[ilk yayın](", 1)[1].split(")", 1)[0]
        self.assertEqual((entry.parent / prev).resolve(), (self.base / "rapor.md").resolve())
        lines = [ln for ln in (self.home / "wiki" / "index.md").read_text(encoding="utf-8").splitlines()
                 if "raporlar/2026-11-15_revizyon-testi.md" in ln]
        self.assertEqual(len(lines), 1)
        self.assertIn("sürüm 2", lines[0])
        # idempotent
        before = (entry.read_bytes(), (self.home / "wiki" / "index.md").read_bytes())
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 0, out)
        self.assertEqual(before, (entry.read_bytes(), (self.home / "wiki" / "index.md").read_bytes()))
        self.assertEqual(self.db("SELECT COUNT(*) FROM stage_log WHERE event='revision_ingested'")[0][0], 1)
        self.assertEqual(self.db("SELECT stage, status FROM runs WHERE id=1")[0], ("wiki_ingested", "done"))
        # panel: varsayılan yeni sürüm, ilk yayın arşivde açılabilir
        groups = archive.entries(self.home / "work", self.home / "reports")
        g = next(x for x in groups if x["anahtar"] == "2026-11-15_revizyon-testi")
        self.assertEqual(g["guncel"]["yol"], "2026-11-15/revizyon-testi/surum-2/rapor.md")
        found = archive.find(self.home / "work", self.home / "reports", g["anahtar"], "yayın-1")
        self.assertIsNotNone(found)
        self.assertEqual(found[1]["yol"], "2026-11-15/revizyon-testi/rapor.md")

    def test_ingest_rejects_revision_with_changed_inputs(self):
        self.publish_first()
        draft, audit, _ = self.make_revision()
        self.assertEqual(self.revise(draft, audit)[0], 0)
        wiki_before = (self.home / ENTRY).read_bytes()
        with open(draft / "sentez.md", "a", encoding="utf-8") as fh:
            fh.write("sonradan\n")
        code, out = self.cli("ingest", "1")
        self.assertEqual(code, 1)
        self.assertIn("Revizyon denetim kapısı geçmedi", out)
        self.assertEqual((self.home / ENTRY).read_bytes(), wiki_before)


if __name__ == "__main__":
    unittest.main()
