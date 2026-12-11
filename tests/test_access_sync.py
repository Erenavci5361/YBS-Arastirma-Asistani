"""sources.synthesis_access_level: kaynaklar.json'daki son erişim düzeyinin SQLite'a eşitlenmesi (ağsız)."""
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan import cli, db

ROOT = Path(__file__).resolve().parents[1]


def cand(no, level):
    return {"aday_no": no, "title": f"Makale {no}", "access_level": level, "found_via": []}


def write_pkg(work: Path, entries) -> Path:
    path = work / "kaynaklar.json"
    path.write_text(json.dumps({"kaynaklar": entries}, ensure_ascii=False), encoding="utf-8")
    return path


class SyncFunctionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        self.conn = db.connect(self.work / "t.sqlite3")
        db.init_db(self.conn)
        tid = db.upsert_topic(self.conn, "t", "T")
        self.rid = db.create_run(self.conn, tid, "2026-12-11", self.work)
        # keşif/assess anındaki erişilebilirlik
        db.sync_candidates(self.conn, self.rid, [cand("A44", "tam_metin"), cand("A01", "yalnizca_ozet"),
                                                 cand("A07", "tam_metin"), cand("A99", "tam_metin")])

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def levels(self, col="synthesis_access_level"):
        return {r["candidate_code"]: r[col] for r in
                self.conn.execute(f"SELECT candidate_code, {col} FROM sources WHERE run_id=?", (self.rid,))}

    def test_package_level_written_access_level_kept(self):
        path = write_pkg(self.work, [
            {"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"},
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"},
            {"aday_no": "A07", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"},
            {"aday_no": "A99", "durum": "haric"}])
        res = db.sync_synthesis_access(self.conn, self.rid, path)
        self.assertEqual(self.levels(), {"A44": "yalnizca_ozet", "A01": "tam_metin", "A07": "tam_metin",
                                         "A99": None})
        self.assertEqual(self.levels("access_level"), {"A44": "tam_metin", "A01": "yalnizca_ozet",
                                                       "A07": "tam_metin", "A99": "tam_metin"})
        self.assertEqual(len(res.changed), 3)
        again = db.sync_synthesis_access(self.conn, self.rid, path)      # idempotent
        self.assertEqual((again.changed, again.unchanged), ([], 4))

    def test_rediscovery_does_not_clear_synthesis_level(self):
        path = write_pkg(self.work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        db.sync_synthesis_access(self.conn, self.rid, path)
        db.sync_candidates(self.conn, self.rid, [cand("A44", "tam_metin")])
        self.assertEqual(self.levels()["A44"], "yalnizca_ozet")

    def test_removed_from_package_becomes_null(self):
        write_pkg(self.work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"}])
        db.sync_synthesis_access(self.conn, self.rid, self.work / "kaynaklar.json")
        path = write_pkg(self.work, [{"aday_no": "A44", "durum": "haric"}])
        res = db.sync_synthesis_access(self.conn, self.rid, path)
        self.assertIsNone(self.levels()["A44"])
        self.assertEqual(res.changed, [("A44", "tam_metin", None)])

    def test_invalid_level_writes_nothing(self):
        path = write_pkg(self.work, [
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"},
            {"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "tamamı"}])
        with self.assertRaises(ValueError):
            db.sync_synthesis_access(self.conn, self.rid, path)
        self.assertEqual(set(self.levels().values()), {None})

    def test_unknown_candidate_reported_not_inserted(self):
        path = write_pkg(self.work, [{"aday_no": "A500", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"}])
        res = db.sync_synthesis_access(self.conn, self.rid, path)
        self.assertEqual(res.unknown, ["A500"])
        self.assertIsNone(self.conn.execute("SELECT 1 FROM sources WHERE candidate_code='A500'").fetchone())

    def test_non_package_raises_format_error(self):
        (self.work / "kaynaklar.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(db.PackageFormatError):
            db.sync_synthesis_access(self.conn, self.rid, self.work / "kaynaklar.json")
        with self.assertRaises(db.PackageFormatError):
            db.sync_synthesis_access(self.conn, self.rid, self.work / "yok.json")

    def test_rules_match_synthesis_packet(self):
        bad = [
            [{"aday_no": "A01", "durum": "kullanildi"}],                                  # dahil, düzey yok
            [{"aday_no": "A01", "durum": "belki", "erisim_duzeyi": "tam_metin"}],        # bilinmeyen durum
            [{"aday_no": "A01", "durum": "haric"},                                       # yinelenen kimlik
             {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"}],
            [{"aday_no": "X1", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"}],    # geçersiz kimlik
        ]
        for entries in bad:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                db.sync_synthesis_access(self.conn, self.rid, write_pkg(self.work, entries))
        self.assertEqual(set(self.levels().values()), {None})
        with self.assertRaises(db.PackageFormatError):                                    # boş paket
            db.sync_synthesis_access(self.conn, self.rid, write_pkg(self.work, []))

    def test_excluded_entry_with_level_is_null(self):
        path = write_pkg(self.work, [{"aday_no": "A44", "durum": "cikarildi", "erisim_duzeyi": "tam_metin"},
                                     {"aday_no": "A01", "durum": "kullanildi_dusuk_guven",
                                      "erisim_duzeyi": "yalnizca_ozet"}])
        db.sync_synthesis_access(self.conn, self.rid, path)
        self.assertEqual((self.levels()["A44"], self.levels()["A01"]), (None, "yalnizca_ozet"))

    def bind_audit(self, pkt: Path, level: str):
        """Gerçek audit-export ile pkt paketini koşunun denetim.md'sine bağlar."""
        from ybs_asistan.audit_export import export_audit
        write_pkg(pkt, [{"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": level, "metin": "metin/A01.txt"}])
        (pkt / "metin").mkdir(exist_ok=True)
        (pkt / "metin" / "A01.txt").write_text("# A01\n=== [PDF sayfa 1] ===\nx\n", encoding="utf-8")
        (self.work / "sentez.md").write_text("## Bulgular\nB [A01, s. 1].\n", encoding="utf-8")
        out = self.work.parent / f"{self.work.name}_denetim"
        ap = export_audit(pkt, self.work / "sentez.md", out)
        shutil.copyfile(out / "manifest.json", self.work / "denetim_manifest.json")
        (self.work / "denetim.md").write_text(f"Denetlenen paket: {ap.manifest['paket_kimligi']}\nKarar: gecti\n",
                                             encoding="utf-8")
        return pkt / "kaynaklar.json"

    def test_package_path_uses_bound_audit_manifest_and_checks_hash(self):
        write_pkg(self.work, [{"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        self.assertEqual(db.synthesis_package_path(self.work)[:2], (self.work / "kaynaklar.json", None))
        pkt = self.work / "paket"
        pkt.mkdir()
        audited = self.bind_audit(pkt, "tam_metin")   # kökten farklı
        path, exp, _ = db.synthesis_package_path(self.work)
        self.assertEqual(path.resolve(), audited.resolve())
        db.sync_synthesis_access(self.conn, self.rid, path, expected_sha256=exp)
        self.assertEqual(self.levels()["A01"], "tam_metin")
        write_pkg(pkt, [{"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])  # paket değişti
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            db.sync_synthesis_access(self.conn, self.rid, path, expected_sha256=exp)
        with self.assertRaisesRegex(ValueError, "bağlı değil"):                           # bağ da bozuldu
            db.synthesis_package_path(self.work)
        self.assertEqual(self.levels()["A01"], "tam_metin")

    def test_manifest_not_bound_to_this_run_is_rejected(self):
        pkt = self.work / "paket"
        pkt.mkdir()
        self.bind_audit(pkt, "tam_metin")
        (self.work / "denetim.md").write_text("Denetlenen paket: " + "0" * 64 + "\nKarar: gecti\n",
                                              encoding="utf-8")                           # başka koşunun raporu
        with self.assertRaises(ValueError):
            db.synthesis_package_path(self.work)
        (self.work / "denetim.md").unlink()
        with self.assertRaisesRegex(ValueError, "denetim.md"):
            db.synthesis_package_path(self.work)
        (self.work / "denetim_manifest.json").write_text("{bozuk", encoding="utf-8")
        with self.assertRaises(ValueError):
            db.synthesis_package_path(self.work)

    def test_binding_read_error_is_value_error(self):
        from unittest import mock
        pkt = self.work / "paket"
        pkt.mkdir()
        self.bind_audit(pkt, "tam_metin")
        real = Path.read_bytes
        def guarded(path):
            if path.name == "A01.txt":
                raise PermissionError("izin")
            return real(path)
        with mock.patch.object(Path, "read_bytes", guarded):
            with self.assertRaises(ValueError):
                db.synthesis_package_path(self.work)

    def test_manifest_permission_error_does_not_fall_back(self):
        from unittest import mock
        (self.work / "denetim_manifest.json").write_text("{}", encoding="utf-8")
        with mock.patch.object(Path, "stat", side_effect=PermissionError("izin")):
            with self.assertRaises(ValueError):
                db.synthesis_package_path(self.work)

    def test_concurrent_migration_second_writer_is_noop(self):
        other = db.connect(self.work / "t.sqlite3")
        try:
            self.conn.commit()
            self.conn.execute("ALTER TABLE sources DROP COLUMN synthesis_access_level")
            self.conn.commit()
            self.assertTrue(db.ensure_synthesis_access_column(other))                     # ilk yazıcı
            other.commit()
            self.assertFalse(db.ensure_synthesis_access_column(self.conn))                # ikinci: çakışma yok
            self.conn.commit()
        finally:
            other.close()

    def test_non_string_durum_is_value_error(self):
        path = write_pkg(self.work, [{"aday_no": "A01", "durum": [], "erisim_duzeyi": "tam_metin"}])
        with self.assertRaises(ValueError):
            db.sync_synthesis_access(self.conn, self.rid, path)

    def test_dry_run_writes_nothing(self):
        path = write_pkg(self.work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        res = db.sync_synthesis_access(self.conn, self.rid, path, dry_run=True)
        self.assertEqual(res.changed, [("A44", None, "yalnizca_ozet")])
        self.assertIsNone(self.levels()["A44"])


class MigrationV4Test(unittest.TestCase):
    def test_v3_database_gets_nullable_column_without_data_change(self):
        with tempfile.TemporaryDirectory() as d:
            conn = db.connect(Path(d) / "eski.sqlite3")
            try:
                self._migrate(conn, d)
            finally:
                conn.close()

    def _migrate(self, conn, d):
        db.init_db(conn)
        conn.execute("ALTER TABLE sources DROP COLUMN synthesis_access_level")   # v3 sources tablosu
        conn.execute("UPDATE meta SET value='3' WHERE key='schema_version'")
        tid = db.upsert_topic(conn, "t", "T")
        rid = db.create_run(conn, tid, "2026-01-01", Path(d))
        db.sync_candidates(conn, rid, [cand("A01", "tam_metin")])
        conn.commit()
        self.assertNotIn("synthesis_access_level", {r[1] for r in conn.execute("PRAGMA table_info(sources)")})
        before = [tuple(r) for r in conn.execute("SELECT * FROM sources")]
        db.init_db(conn)
        conn.commit()
        self.assertEqual(conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0],
                         str(db.SCHEMA_VERSION))
        rows = [tuple(r) for r in conn.execute("SELECT * FROM sources")]
        self.assertEqual([r[:-1] for r in rows], before)
        self.assertEqual([r[-1] for r in rows], [None])
        db.init_db(conn)                                                     # ikinci kez zararsız
        with self.assertRaises(Exception):                                   # CHECK kısıtı geçerli
            conn.execute("UPDATE sources SET synthesis_access_level='bilinmez'")
        conn.close()


class CliTest(unittest.TestCase):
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

    def open_run(self):
        self.assertEqual(self.run_cli("new-run", "--title", "Erişim eşitleme", "--date", "2026-12-11")[0], 0)
        work = next((self.home / "work").iterdir())
        with db.session(self.home / "state" / "ybs.sqlite3") as c:
            db.sync_candidates(c, 1, [cand("A44", "tam_metin"), cand("A273", "tam_metin")])
        return work

    def levels(self):
        conn = db.connect(self.home / "state" / "ybs.sqlite3", read_only=True)
        try:
            return {r["candidate_code"]: (r["access_level"], r["synthesis_access_level"]) for r in
                    conn.execute("SELECT * FROM sources WHERE run_id=1")}
        finally:
            conn.close()

    def test_backfill_dry_run_then_write_idempotent(self):
        work = self.open_run()
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"},
                         {"aday_no": "A273", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        code, out = self.run_cli("sync-access", "--kuru")
        self.assertEqual(code, 0)
        self.assertIn("A44: sentez erişimi - -> yalnizca_ozet", out)
        self.assertEqual(self.levels()["A44"], ("tam_metin", None))
        code, out = self.run_cli("sync-access")
        self.assertEqual(code, 0)
        self.assertEqual(self.levels(), {"A44": ("tam_metin", "yalnizca_ozet"),
                                         "A273": ("tam_metin", "yalnizca_ozet")})
        code, out = self.run_cli("sync-access", "1")
        self.assertEqual(code, 0)
        self.assertIn("Toplam değişiklik: 0", out)

    def test_backfill_skips_run_without_package_and_flags_missing_run(self):
        self.open_run()
        code, out = self.run_cli("sync-access")
        self.assertEqual(code, 0)
        self.assertIn("atlandı", out)
        self.assertEqual(self.run_cli("sync-access", "9")[0], 1)

    def test_backfill_continues_after_unreadable_package(self):
        work = self.open_run()
        (work / "kaynaklar.json").mkdir()
        code, out = self.run_cli("sync-access")
        self.assertEqual(code, 1)
        self.assertIn("HATA", out)
        self.assertIn("Toplam değişiklik: 0", out)

    def test_dry_run_on_v3_db_keeps_schema_then_write_migrates(self):
        work = self.open_run()
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        dbp = self.home / "state" / "ybs.sqlite3"
        with db.session(dbp) as c:
            c.execute("ALTER TABLE sources DROP COLUMN synthesis_access_level")
            c.execute("UPDATE meta SET value='3' WHERE key='schema_version'")
        def schema():
            conn = db.connect(dbp, read_only=True)
            try:
                return ("synthesis_access_level" in {r[1] for r in conn.execute("PRAGMA table_info(sources)")},
                        conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0])
            finally:
                conn.close()
        code, out = self.run_cli("sync-access", "--kuru")
        self.assertEqual(code, 0)
        self.assertIn("A44: sentez erişimi - -> yalnizca_ozet", out)
        self.assertEqual(schema(), (False, "3"))
        self.assertEqual(self.run_cli("sync-access")[0], 0)
        self.assertEqual(schema(), (True, str(db.SCHEMA_VERSION)))
        with db.session(dbp) as c:                                                      # v2 sürümü: v4 sayılmaz
            c.execute("ALTER TABLE sources DROP COLUMN synthesis_access_level")
            c.execute("UPDATE meta SET value='2' WHERE key='schema_version'")
        self.assertEqual(self.run_cli("sync-access")[0], 0)
        self.assertEqual(schema(), (True, "2"))
        with db.session(dbp) as c:                                                      # sütun var, sürüm geride
            c.execute("UPDATE meta SET value='3' WHERE key='schema_version'")
        self.assertEqual(self.run_cli("sync-access")[0], 0)
        self.assertEqual(schema(), (True, str(db.SCHEMA_VERSION)))
        self.assertEqual(self.levels()["A44"], ("tam_metin", "yalnizca_ozet"))

    def test_backfill_invalid_package_writes_nothing(self):
        work = self.open_run()
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"},
                         {"aday_no": "A273", "durum": "kullanildi"}])
        code, out = self.run_cli("sync-access")
        self.assertEqual(code, 1)
        self.assertIn("HATA", out)
        self.assertEqual(self.levels()["A44"], ("tam_metin", None))

    def test_advance_out_of_order_does_not_persist_sync(self):
        work = self.open_run()
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        self.assertEqual(self.run_cli("advance", "1", "fetched")[0], 1)                  # onay yok: sıra hatası
        self.assertEqual(self.levels()["A44"], ("tam_metin", None))

    def test_advance_fetched_syncs_and_rejects_invalid_level(self):
        work = self.open_run()
        (work / "adaylar.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "searched")[0], 0)
        (work / "eleme.md").write_text("x", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "screened")[0], 0)
        (work / "onay.md").write_text("ok", encoding="utf-8")
        self.assertEqual(self.run_cli("approve", "1")[0], 0)
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "gecersiz"}])
        self.assertEqual(self.run_cli("advance", "1", "fetched")[0], 1)
        self.assertEqual(self.levels()["A44"], ("tam_metin", None))
        write_pkg(work, [{"aday_no": "A44", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet"}])
        self.assertEqual(self.run_cli("advance", "1", "fetched")[0], 0)
        self.assertEqual(self.levels()["A44"], ("tam_metin", "yalnizca_ozet"))
        write_pkg(work, [{"aday_no": "A44", "durum": "haric"},                     # extracted yeniden eşitler
                         {"aday_no": "A273", "durum": "kullanildi", "erisim_duzeyi": "tam_metin"}])
        (work / "metin").mkdir()
        (work / "metin" / "A273.txt").write_text("t", encoding="utf-8")
        self.assertEqual(self.run_cli("advance", "1", "extracted")[0], 0)
        self.assertEqual(self.levels(), {"A44": ("tam_metin", None), "A273": ("tam_metin", "tam_metin")})


if __name__ == "__main__":
    unittest.main()
