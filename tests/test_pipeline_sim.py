"""SİMÜLASYON pipeline yürütücüsü — geçici, işaretli DB; sahte sağlayıcılar enjekte edilir; ağ engelli."""
import hashlib
import json
import re
import shutil
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ybs_asistan import db, fetch_extract
from ybs_asistan.config import load_settings
from ybs_asistan.pipeline_sim import SIM_META, SimulationRefused, run_simulation
from ybs_asistan.pipeline_plan import build_plan
from ybs_asistan.providers.base import LLMProvider, Result
from ybs_asistan.stages import Stage

ROOT = Path(__file__).resolve().parents[1]
SENTEZ = ("## Giriş ve kapsam\nK.\n\n## Bulgular\nBulgu (Deneme, 2024) [A01, s. 2].\n\n"
          "## Kanıt sınırları\n-\n\n## Kaynakça\nDeneme.\n")
TABLE = "## Bulgular tablosu\n| No | İddia | Kaynak | Konum | Sonuç | Ciddiyet |\n|---|---|---|---|---|---|\n"


class FakeProvider(LLMProvider):
    """Sahte sağlayıcı: ağ yok, anahtar yok; çağrıları sayar."""
    name = "sahte"

    def __init__(self, respond):
        super().__init__({})
        self.respond, self.calls = respond, []

    def run(self, task, packet_dir):
        self.calls.append(task.name)
        out = self.respond(task)
        if out is None:
            return Result("pending_manual", task.output_path, "belirsiz")
        task.output_path.write_text(out, encoding="utf-8", newline="")
        return Result("completed", task.output_path)


def auditor_reply(row="| 1 | x | A01 | PDF sayfa 2 | desteklendi | onemli |", verdict="gecti"):
    def respond(task):
        pid = re.search(r"Paket kimliği.*?: ([0-9a-f]{64})", task.user).group(1)
        return TABLE + row + f"\nDenetlenen paket: {pid}\nKarar: {verdict}\n"
    return respond


class PipelineSimTest(unittest.TestCase):
    def setUp(self):
        self._net = mock.patch.object(socket, "socket", side_effect=AssertionError("ağ yasak"))
        self._net.start()
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        (self.home / "config" / "settings.toml").unlink(missing_ok=True)
        self.s = load_settings(self.home)
        self.run = self.home / "work" / "2026-01-01_sim"
        (self.run / "metin").mkdir(parents=True)
        (self.run / "adaylar.json").write_text(json.dumps([{"aday_no": "A01"}, {"aday_no": "A02"}]), encoding="utf-8")
        (self.run / "onay.json").write_text(json.dumps({"surum": 1, "kararlar": [
            {"aday_no": "A01", "durum": "kullanildi"}, {"aday_no": "A02", "durum": "cikarildi"}]}), encoding="utf-8")
        (self.run / "kaynaklar.json").write_text(json.dumps({"kaynaklar": [
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
             "yazarlar": ["Deneme, A."], "yil": 2024, "baslik": "S"}, {"aday_no": "A02", "durum": "cikarildi"}]}),
            encoding="utf-8")
        (self.run / "metin" / "A01.txt").write_text("# A01 | tam_metin\n=== [PDF sayfa 2] ===\nbulgu\n", encoding="utf-8")
        self.sim = self.home / "simulasyon"
        self.synth = FakeProvider(lambda t: SENTEZ)
        self.aud = FakeProvider(auditor_reply())

    def tearDown(self):
        self.tmp.cleanup()
        self._net.stop()

    def make_db(self, upto=Stage.EXTRACTED, mark=True):
        conn = db.connect(self.s.paths.state_db)
        db.init_db(conn)
        if mark:
            conn.execute("INSERT INTO meta(key, value) VALUES (?, '1')", (SIM_META,))
        rid = db.create_run(conn, db.upsert_topic(conn, "sim", "Sim"), "2026-01-01", self.run)
        for st in Stage:
            db.complete_stage(conn, rid, st, "test kurulumu")
            if st is upto:
                break
        conn.commit()
        conn.close()

    def go(self, **kw):
        return run_simulation(self.s, self.run, self.sim, synthesizer=self.synth, auditor=self.aud, **kw)

    def stage(self):
        conn = db.connect(self.s.paths.state_db, read_only=True)
        try:
            return conn.execute("SELECT stage FROM runs").fetchone()[0]
        finally:
            conn.close()

    # 1
    def test_success_chain_one_call_each(self):
        self.make_db()
        r = self.go()
        self.assertEqual(r.durum, "tamamlandi", r.neden)
        self.assertEqual((self.synth.calls, self.aud.calls), (["sentez"], ["denetim"]))
        self.assertTrue((self.run / "denetim_manifest.json").is_file())            # otomatik bağlandı
        rapor = (r.rapor_dizini / "rapor.md").read_text(encoding="utf-8")
        self.assertTrue(rapor.startswith("<!-- SİMÜLASYON"))
        self.assertTrue(json.loads((r.rapor_dizini / "SIMULASYON.json").read_text(encoding="utf-8"))["simulasyon"])
        self.assertFalse((self.home / "reports").exists())
        self.assertEqual(self.stage(), "audited")
        self.assertIn("publish", build_plan(self.s, self.run).sonraki)              # plan zinciri tanıyor

    # 2
    def test_rerun_no_extra_calls(self):
        self.make_db()
        self.go()
        r = self.go()
        self.assertEqual(r.durum, "tamamlandi", r.neden)
        self.assertEqual((len(self.synth.calls), len(self.aud.calls)), (1, 1))
        self.assertIn("önceden tamamlanmış", " ".join(r.adimlar))

    # 3
    def test_missing_approval_no_calls(self):
        self.make_db(upto=Stage.SCREENED)
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("onay", r.neden.lower())
        self.assertEqual((self.synth.calls, self.aud.calls), ([], []))
        self.assertEqual(self.stage(), "screened")                                  # otomatik onay yok

    # 4
    def test_citation_error_no_auditor_call(self):
        self.make_db()
        self.synth.respond = lambda t: SENTEZ.replace("[A01, s. 2]", "[A99, s. 2]")
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("atıf", r.neden)
        self.assertEqual(self.aud.calls, [])
        self.assertFalse((self.run / "sentez.md").exists())
        self.assertEqual(self.go().durum, "durdu")                                  # tekrar çağrı yok
        self.assertEqual(len(self.synth.calls), 1)

    # 5
    def test_critical_finding_no_report(self):
        self.make_db()
        self.aud.respond = auditor_reply("| 1 | x | A01 | s. 2 | desteklendi | kritik |")
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("rapor üretilmedi", r.neden)
        self.assertFalse((self.sim / "rapor_SIMULASYON").exists())
        self.assertEqual(self.stage(), "synthesized")
        self.aud.respond = auditor_reply(verdict="duzeltme",
                                         row="| 1 | x | A01 | s. 2 | dogrulanamadi | onemli |")
        self.assertEqual(self.go().durum, "durdu")                                  # yeni denetim çağrısı yok
        self.assertEqual(len(self.aud.calls), 1)

    # 6
    def test_changed_inputs_invalidate_old_completion(self):
        self.make_db()
        self.assertEqual(self.go().durum, "tamamlandi")
        (self.run / "metin" / "A01.txt").write_text("# A01 | tam_metin\n=== [PDF sayfa 2] ===\ndegisti\n",
                                                    encoding="utf-8")
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("Girdiler değişti", r.neden)
        self.assertEqual((len(self.synth.calls), len(self.aud.calls)), (1, 1))
        self.assertIn("Eski karar kullanılamaz", build_plan(self.s, self.run).engel)

    def test_changed_sentez_after_completion_rejected(self):
        self.make_db()
        self.go()
        (self.run / "sentez.md").write_text(SENTEZ + "\nek", encoding="utf-8")
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("değişmiş", r.neden)

    # 7
    def test_uncertain_result_blocks_retry(self):
        self.make_db()
        self.synth.respond = lambda t: None                                         # tamamlanmadı
        r = self.go()
        self.assertIn("belirsiz", r.neden)
        self.synth.respond = lambda t: SENTEZ
        r = self.go()
        self.assertEqual(r.durum, "durdu")
        self.assertIn("otomatik tekrar", r.neden)
        self.assertEqual(len(self.synth.calls), 1)
        self.assertEqual(self.aud.calls, [])

    def test_interrupted_call_is_uncertain(self):
        self.make_db()

        def crash(task):
            raise KeyboardInterrupt
        self.synth.respond = crash
        with self.assertRaises(KeyboardInterrupt):
            self.go()
        self.synth.respond = lambda t: SENTEZ
        self.assertIn("gonderiliyor", self.go().neden)
        self.assertEqual(len(self.synth.calls), 1)

    def test_refuses_unmarked_or_live_paths(self):
        self.make_db(mark=False)
        with self.assertRaises(SimulationRefused):
            self.go()
        self.assertEqual(self.synth.calls, [])
        with self.assertRaises(SimulationRefused):
            run_simulation(self.s, self.run, self.home / "reports" / "x", synthesizer=self.synth, auditor=self.aud)

    def test_no_cli_entry(self):
        from ybs_asistan import cli
        self.assertFalse(any("sim" in k for k in cli.COMMANDS))


try:
    from test_fetch_extract import make_pdf
except ImportError:  # python -m unittest tests.test_pipeline_sim
    from tests.test_fetch_extract import make_pdf


class FetchExtractChainTest(unittest.TestCase):
    """Onaylı yerel kaynaklar -> fetch-extract -> sentez -> atıf -> denetim -> SİMÜLASYON raporu."""
    make_db, go, stage = PipelineSimTest.make_db, PipelineSimTest.go, PipelineSimTest.stage

    def setUp(self):
        PipelineSimTest.setUp(self)
        (self.run / "kaynaklar.json").unlink()                          # hazır paket yok
        shutil.rmtree(self.run / "metin")
        self.raw = self.s.paths.raw / "2026-01-01"
        self.raw.mkdir(parents=True)
        self.pdfs = {"A01": make_pdf(["Sentetik Kaynak A01 - Deneme - Birinci sayfa", "Ikinci sayfa bulgu"]),
                     "A02": make_pdf(["Sentetik Kaynak A02 - Deneme - Onaysiz"])}   # ilk sayfa künyeyi taşır
        sk = {}
        for sid, body in self.pdfs.items():
            f = self.raw / f"{sid}.pdf"
            f.write_bytes(body)
            sk[sid] = {"pdf_kimlik": {"raw_path": str(f), "raw_sha256": sha(body)}}
        self.put_sk(sk)
        (self.run / "adaylar.json").write_text(json.dumps([
            {"aday_no": s, "title": f"Sentetik Kaynak {s}", "authors": ["Deneme, A."], "year": 2024, "abstract": "ozet"}
            for s in ("A01", "A02")]), encoding="utf-8")
        self.extract_calls = 0
        orig = fetch_extract.build_package

        def counted(*a, **k):
            self.extract_calls += 1
            return orig(*a, **k)
        self._fx = mock.patch.object(fetch_extract, "build_package", side_effect=counted)
        self._fx.start()

    def tearDown(self):
        self._fx.stop()
        PipelineSimTest.tearDown(self)

    def put_sk(self, sk):
        (self.run / "sayfa_kontrol.json").write_text(json.dumps({"sayfalar": sk}), encoding="utf-8")

    def get_sk(self):
        return json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))["sayfalar"]

    def state(self):
        return json.loads((self.run / "simulasyon_durum.json").read_text(encoding="utf-8"))

    def counts(self):
        return self.extract_calls, len(self.synth.calls), len(self.aud.calls)

    def package_dirs(self):
        return [p.name for p in self.sim.iterdir() if "paket_" in p.name] if self.sim.exists() else []

    def test_full_chain_from_pdfs(self):
        self.make_db(upto=Stage.APPROVED)
        r = self.go()
        self.assertEqual(r.durum, "tamamlandi", r.neden)
        self.assertEqual(self.counts(), (1, 1, 1))
        rec = self.state()["paket"]
        pkg = Path(rec["yol"])
        self.assertTrue(pkg.is_relative_to(self.sim.resolve()))
        self.assertIn("metin/A01.txt", rec["dosyalar"])
        self.assertEqual(rec["ham"]["A01"], sha(self.pdfs["A01"]))
        self.assertFalse((pkg / "metin" / "A02.txt").exists())          # onaysız kaynak işlenmedi
        self.assertFalse((self.run / "kaynaklar.json").exists())         # koşuya paket kopyalanmadı
        self.assertEqual(self.stage(), "audited")
        self.assertTrue((r.rapor_dizini / "rapor.md").read_text(encoding="utf-8").startswith("<!-- SİMÜLASYON"))
        self.assertFalse((self.home / "reports").exists())

    def test_rerun_reuses_package_no_extra_calls(self):
        self.make_db(upto=Stage.APPROVED)
        self.go()
        r = self.go()
        self.assertEqual(r.durum, "tamamlandi", r.neden)
        self.assertEqual(self.counts(), (1, 1, 1))
        self.assertIn("önceden üretilmiş", " ".join(r.adimlar))

    def test_without_approval_nothing_extracted(self):
        self.make_db(upto=Stage.SCREENED)
        self.assertIn("Onay doğrulanmadı", self.go().neden)
        self.assertEqual(self.counts(), (0, 0, 0))
        self.assertEqual(self.package_dirs(), [])

    def test_invalid_onay_json_nothing_extracted(self):
        self.make_db(upto=Stage.APPROVED)
        (self.run / "onay.json").write_text("{bozuk", encoding="utf-8")
        self.assertIn("Onay doğrulanmadı", self.go().neden)
        self.assertEqual(self.counts(), (0, 0, 0))

    def test_hash_mismatch_no_model_call(self):
        self.make_db(upto=Stage.APPROVED)
        (self.raw / "A01.pdf").write_bytes(make_pdf(["Degismis"]))
        r = self.go()
        self.assertIn("SHA-256 uyuşmuyor", r.neden)
        self.assertEqual(self.counts(), (1, 0, 0))
        self.assertEqual(self.package_dirs(), [])
        self.assertEqual(self.stage(), "approved")

    def test_ambiguous_pdf_requires_explicit_pick(self):
        self.make_db(upto=Stage.APPROVED)
        alt = make_pdf(["Sentetik Kaynak A01 - Deneme - Alternatif surum"])
        (self.raw / "A01_alt.pdf").write_bytes(alt)
        sk = self.get_sk()
        sk["A01"]["alternatif_konumlar"] = [{"pdf_kimlik": {"raw_path": str(self.raw / "A01_alt.pdf"),
                                                           "raw_sha256": sha(alt)}}]
        self.put_sk(sk)
        r = self.go()
        self.assertIn("birden çok farklı yerel PDF", r.neden)
        self.assertEqual(self.counts(), (1, 0, 0))
        self.assertEqual(self.package_dirs(), [])
        r = self.go(pdf_secim={"A01": sha(alt)})
        self.assertEqual(r.durum, "tamamlandi", r.neden)
        self.assertEqual(self.state()["paket"]["ham"]["A01"], sha(alt))

    def test_empty_extraction_no_model_call(self):
        self.make_db(upto=Stage.APPROVED)
        empty = make_pdf(["", ""])
        (self.raw / "A01.pdf").write_bytes(empty)
        sk = self.get_sk()
        sk["A01"]["pdf_kimlik"]["raw_sha256"] = sha(empty)
        self.put_sk(sk)
        r = self.go()
        self.assertIn("boş çıkarım", r.neden)
        self.assertEqual(self.counts(), (1, 0, 0))
        self.assertEqual(self.package_dirs(), [])

    def test_changes_after_completion_invalidate(self):
        self.make_db(upto=Stage.APPROVED)
        self.assertEqual(self.go().durum, "tamamlandi")
        pdf = self.raw / "A01.pdf"
        saved = pdf.read_bytes()
        pdf.write_bytes(make_pdf(["Ham degisti"]))                           # ham kaynak
        self.assertIn("SHA-256", self.go().neden)
        pdf.write_bytes(saved)
        txt = Path(self.state()["paket"]["yol"]) / "metin" / "A01.txt"
        old = txt.read_bytes()
        txt.write_bytes(old + b"ek")                                         # paket
        self.assertIn("paketi değişmiş", self.go().neden)
        txt.write_bytes(old)
        (self.run / "onay.json").write_text(json.dumps({"surum": 1, "kararlar": [
            {"aday_no": "A01", "durum": "kullanildi_dusuk_guven"}]}), encoding="utf-8")   # onay
        self.assertIn("onay.json", self.go().neden)
        self.assertEqual(self.counts(), (1, 1, 1))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


if __name__ == "__main__":
    unittest.main()
