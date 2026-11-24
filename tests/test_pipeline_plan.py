"""run-pipeline --plan — geçici YBS_HOME; her senaryoda plan yan etkisiz olmalı (dosya ağacı + DB baytları)."""
import copy
import dataclasses
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import sqlite3

from ybs_asistan import cli, pipeline_plan
from ybs_asistan.audit_export import export_audit
from ybs_asistan.config import load_settings
from ybs_asistan.pipeline_plan import build_plan

ROOT = Path(__file__).resolve().parents[1]
SENTEZ = "## Giriş ve kapsam\nK.\n\n## Bulgular\nBulgu (Deneme, 2024) [A01, s. 2].\n\n## Kanıt sınırları\n-\n\n## Kaynakça\nDeneme.\n"
TABLE = "## Bulgular tablosu\n| No | İddia | Kaynak | Konum | Sonuç | Ciddiyet |\n|---|---|---|---|---|---|\n"
GIZLI = "GIZLI-TAM-METIN-ICERIGI"


class _PlanBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        (self.home / "config" / "settings.toml").unlink(missing_ok=True)   # örnek ayar: provider=manual
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)
        self.cli("new-run", "--title", "Plan testi", "--date", "2026-11-15")
        self.work = next((self.home / "work").iterdir())
        (self.work / "adaylar.json").write_text(json.dumps([{"aday_no": "A01"}, {"aday_no": "A02"}]), encoding="utf-8")
        self.cli("advance", "1", "searched")
        (self.work / "eleme.md").write_text("x", encoding="utf-8")
        self.cli("advance", "1", "screened")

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

    def snapshot(self):
        return {str(p.relative_to(self.home)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.home.rglob("*") if p.is_file()}

    def plan(self, *extra):
        """CLI ile planı çalıştırır ve yan etkisizliği doğrular."""
        before = self.snapshot()
        code, out = self.cli("run-pipeline", self.work.name, "--plan", *extra)
        self.assertEqual(before, self.snapshot(), "plan modu dosya/DB değiştirdi")
        self.assertNotIn(GIZLI, out)
        return code, out

    # --- kurulum adımları
    def approve(self):
        (self.work / "onay.md").write_text("ok", encoding="utf-8")
        self.assertEqual(self.cli("approve", "1")[0], 0)
        (self.work / "onay.json").write_text(json.dumps({"surum": 1, "kararlar": [
            {"aday_no": "A01", "durum": "kullanildi"}, {"aday_no": "A02", "durum": "cikarildi"}]}), encoding="utf-8")

    def package(self):
        (self.work / "kaynaklar.json").write_text(json.dumps({"kaynaklar": [
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
             "yazarlar": ["Deneme, A."], "yil": 2024, "baslik": "S"},
            {"aday_no": "A02", "durum": "cikarildi"}]}), encoding="utf-8")
        (self.work / "metin").mkdir(exist_ok=True)
        (self.work / "metin" / "A01.txt").write_text(f"# A01 | tam_metin\n=== [PDF sayfa 2] ===\n{GIZLI}\n",
                                                     encoding="utf-8")
        self.assertEqual(self.cli("advance", "1", "fetched")[0], 0)
        self.assertEqual(self.cli("advance", "1", "extracted")[0], 0)

    def synth(self):
        (self.work / "sentez.md").write_text(SENTEZ, encoding="utf-8", newline="")
        self.assertEqual(self.cli("advance", "1", "synthesized")[0], 0)

    def bind(self):
        ap = export_audit(self.work, self.work / "sentez.md", self.home / "denetim_paketi")
        shutil.copyfile(self.home / "denetim_paketi" / "manifest.json", self.work / "denetim_manifest.json")
        return ap.manifest["paket_kimligi"]

    def report(self, pid):
        (self.work / "denetim.md").write_text(
            TABLE + "| 1 | x | A01 | PDF sayfa 2 | desteklendi | onemli |\n"
            f"Denetlenen paket: {pid}\nKarar: gecti\n", encoding="utf-8", newline="")


class PipelinePlanTest(_PlanBase):
    # --- senaryolar
    def test_waiting_for_human_approval(self):
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("İnsan onayı bekleniyor", out)
        self.assertIn("approve 1", out)

    def test_missing_source_package(self):
        self.approve()
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("onay.json geçerli", out)
        self.assertIn("kaynak paketi", out.lower())
        self.assertIn("fetch-extract", out)

    def test_missing_onay_json(self):
        self.approve()
        (self.work / "onay.json").unlink()
        code, out = self.plan()
        self.assertIn("onay.json", out)
        self.assertIn("onay.md'den türetilmez", out)

    def test_token_gate_blocks_real_model_step(self):
        self.approve()
        self.package()
        (self.work / "pilot_sentez_taslagi.md").write_text("manuel taslak", encoding="utf-8")
        base = load_settings(self.home)
        s = dataclasses.replace(base, raw=copy.deepcopy(base.raw))
        s.raw.setdefault("llm", {}).update(provider="openrouter", allow_paid_calls=True, max_tokens=512)
        s.raw["llm"].setdefault("roles", {}).setdefault("synthesizer", {})["model"] = "deneme/model"
        before = self.snapshot()
        p = build_plan(s, self.work)
        self.assertEqual(before, self.snapshot())
        self.assertIn("Token/bağlam ön kontrolü doğrulanamadı", p.engel)
        self.assertIn("synthesis-export", p.sonraki)
        self.assertTrue(any("motor başarısı sayılmaz" in n for n in p.notlar))
        code, out = self.plan()                                              # manuel sağlayıcıda engel yok
        self.assertEqual(code, 0)
        self.assertIn("synthesis-export", out)

    def test_missing_audit_manifest_reports_required_copy(self):
        self.approve(); self.package(); self.synth()
        code, out = self.plan()
        self.assertIn("denetim_manifest.json yok", out)
        self.assertIn("bu komut kopyalamaz", out)
        self.assertIn("köken: manuel", out)
        self.assertFalse((self.work / "denetim_manifest.json").exists())

    def test_prepared_but_not_audited(self):
        self.approve(); self.package(); self.synth(); self.bind()
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("denetlenmedi", out)
        self.assertNotIn("audited'", out)

    def test_stale_audit_for_changed_input_rejected(self):
        self.approve(); self.package(); self.synth()
        self.report(self.bind())
        (self.work / "metin" / "A01.txt").write_text(f"# A01 | tam_metin\n=== [PDF sayfa 2] ===\n{GIZLI} degisti\n",
                                                     encoding="utf-8")
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("metin A01", out)
        self.assertIn("eski karar kullanılamaz", out)

    def test_valid_completed(self):
        self.approve(); self.package(); self.synth()
        self.report(self.bind())
        code, out = self.plan()
        self.assertEqual(code, 0)
        self.assertIn("advance 1 audited", out)
        self.assertEqual(self.cli("advance", "1", "audited")[0], 0)
        self.assertIn("publish 1", self.plan()[1])
        self.assertEqual(self.cli("publish", "1")[0], 0)
        code, out = self.plan()
        self.assertEqual(code, 0)
        self.assertIn("ingest 1", out)
        self.assertEqual(self.cli("ingest", "1")[0], 0)
        code, out = self.plan()
        self.assertEqual(code, 0)
        self.assertIn("Tamamlandı", out)
        self.assertNotIn("Engel:", out)

    def test_plan_flag_required_and_no_db_created(self):
        self.assertEqual(self.cli("run-pipeline", self.work.name)[0], 2)
        db = next(self.home.rglob("*.sqlite3"))
        db.unlink()
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertFalse(db.exists())
        self.assertIn("DB", out)


class SqliteReadTest(_PlanBase):
    """Plan'ın SQLite okuması: güncel, tutarlı, yan etkisiz; kanıtlanamazsa 'güvenle okunamadı'."""

    def db(self) -> Path:
        return next(self.home.rglob("*.sqlite3"))

    def side_files(self):
        return sorted(p.name for p in self.db().parent.iterdir())

    def writer(self):
        w = sqlite3.connect(self.db())
        w.execute("PRAGMA wal_autocheckpoint=0")          # commit WAL'da kalsın
        return w

    def test_clean_db_read_creates_no_side_files(self):
        self.assertEqual(self.side_files(), [self.db().name])
        res = pipeline_plan.read_db_state(self.db())
        self.assertEqual(res.durum, "ok")
        self.assertEqual(self.side_files(), [self.db().name])
        self.assertIn("İnsan onayı bekleniyor", self.plan()[1])           # gerçekten onaysız koşu

    def test_open_writer_committed_wal_data_is_visible(self):
        w = self.writer()
        try:
            w.execute("UPDATE runs SET stage='approved' WHERE id=1")
            w.commit()
            wal = Path(f"{self.db()}-wal")
            self.assertGreater(wal.stat().st_size, 0)
            imm = sqlite3.connect(f"file:{self.db().as_posix()}?immutable=1", uri=True)
            self.assertEqual(imm.execute("SELECT stage FROM runs").fetchone()[0], "screened")  # immutable eski okur
            imm.close()
            names, db_h, wal_h = self.side_files(), sha(self.db()), sha(wal)
            code, out = self.cli("run-pipeline", self.work.name, "--plan")
            self.assertIn("DB aşaması: approved", out)
            self.assertNotIn("İnsan onayı bekleniyor", out)
            self.assertNotIn("güvenle okunamadı", out)
            self.assertEqual(names, self.side_files())                       # yeni yan dosya yok
            self.assertEqual((db_h, wal_h), (sha(self.db()), sha(wal)))      # DB/WAL değişmedi (-shm geçici)
        finally:
            w.close()

    def _partial(self, suffix):
        Path(f"{self.db()}{suffix}").write_bytes(b"")
        res = pipeline_plan.read_db_state(self.db())
        self.assertEqual(res.durum, "guvensiz")
        code, out = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("DB güvenle okunamadı", out)
        self.assertIn("onay yok sayılmadı", out)
        self.assertNotIn("İnsan onayı bekleniyor", out)
        self.assertNotIn("✓", out)
        Path(f"{self.db()}{suffix}").unlink()

    def test_partial_wal_only(self):
        self._partial("-wal")

    def test_partial_shm_only(self):
        self._partial("-shm")

    def test_hot_journal(self):
        self._partial("-journal")

    def test_concurrent_writer_during_immutable_read_rejected(self):
        orig = pipeline_plan._query

        def racing(conn):
            out = orig(conn)
            w = sqlite3.connect(self.db())                   # okuma sırasında yazıcı: commit + kapanışta checkpoint
            w.execute("UPDATE runs SET stage='approved' WHERE id=1")
            w.commit()
            w.close()
            return out

        pipeline_plan._query = racing
        try:
            res = pipeline_plan.read_db_state(self.db())
        finally:
            pipeline_plan._query = orig
        self.assertEqual(res.durum, "guvensiz")
        self.assertIn("eşzamanlı", res.neden)
        self.assertEqual(res.runs, [])

    def test_missing_db_is_not_unsafe_and_not_created(self):
        db = self.db()
        db.unlink()
        self.assertEqual(pipeline_plan.read_db_state(db).durum, "yok")
        self.assertFalse(db.exists())
        self.assertEqual(list(db.parent.iterdir()), [])


class PaketSecimTest(_PlanBase):
    """--paket: açık kaynak paketi seçimi; onay/denetim bağlantısı seçilen pakete göre."""

    def ext_package(self, name="p1", durum="kullanildi", metin=True, owner=None):
        d = self.home / "work" / "paketler" / name
        (d / "metin").mkdir(parents=True)
        doc = {"kaynaklar": [
            {"aday_no": "A01", "durum": durum, "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
             "yazarlar": ["Deneme, A."], "yil": 2024, "baslik": "S"},
            {"aday_no": "A02", "durum": "cikarildi"}]}
        if owner is not None:
            doc["kosu_klasoru"] = str(owner)
        (d / "kaynaklar.json").write_text(json.dumps(doc), encoding="utf-8")
        if metin:
            (d / "metin" / "A01.txt").write_text(f"# A01 | yeni paket\n=== [PDF sayfa 2] ===\n{GIZLI}\n",
                                                 encoding="utf-8")
        return d

    def ready(self):
        self.approve()
        self.package()                       # koşu klasöründeki (eski) paket: aşama kanıtları için

    def test_default_path_shown(self):
        self.ready()
        code, out = self.plan()
        self.assertIn(f"Kaynak paketi: {self.work.resolve()} (varsayılan: koşu klasörü)", out)
        self.assertIn(f"Okunan kaynak paketi: {self.work.resolve()}", out)

    def test_explicit_package_selected(self):
        self.ready()
        d = self.ext_package(owner=self.work)
        code, out = self.plan("--paket", "paketler/p1")
        self.assertEqual(code, 0)
        self.assertIn(f"Kaynak paketi: {d.resolve()} (--paket ile seçildi)", out)
        self.assertIn(f"Okunan kaynak paketi: {d.resolve()} (kaynaklar.json sha256 {sha(d / 'kaynaklar.json')[:12]})", out)
        self.assertIn("synthesis-export paketler/p1", out)

    def test_approval_package_mismatch(self):
        self.ready()
        self.ext_package(durum="kullanildi_dusuk_guven")
        code, out = self.plan("--paket", "paketler/p1")
        self.assertEqual(code, 1)
        self.assertIn("onay.json ile uyuşmuyor", out)
        self.assertIn("A01", out)

    def test_selected_package_broken_or_missing(self):
        self.ready()
        self.ext_package(metin=False)
        code, out = self.plan("--paket", "paketler/p1")
        self.assertEqual(code, 1)
        self.assertIn("Kaynak paketi geçersiz/eksik", out)
        self.assertEqual(self.plan("--paket", "paketler/yok")[0], 2)          # work/ altında yok
        p = build_plan(load_settings(self.home), self.work, self.home / "work" / "yok")
        self.assertIn("dizini yok", p.engel)

    def test_package_of_other_run_rejected(self):
        self.ready()
        self.ext_package(owner=self.home / "work" / "baska-kosu")
        code, out = self.plan("--paket", "paketler/p1")
        self.assertEqual(code, 1)
        self.assertIn("başka bir koşu", out)

    def test_old_package_audit_not_valid_for_selected_package(self):
        self.ready(); self.synth()
        self.report(self.bind())                     # denetim eski (koşu klasörü) paketine bağlı
        self.assertIn("advance 1 audited", self.plan()[1])
        self.ext_package(owner=self.work)
        code, out = self.plan("--paket", "paketler/p1")
        self.assertEqual(code, 1)
        self.assertIn("başka bir kaynak paketine ait", out)
        self.assertIn("eski denetim/karar kullanılamaz", out)
        self.assertNotIn("advance 1 audited", out)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    unittest.main()
