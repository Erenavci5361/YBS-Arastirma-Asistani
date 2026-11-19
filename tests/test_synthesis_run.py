"""synthesis-run: geçici YBS_HOME + geçici v3 DB + sentetik anahtar + sahte HTTP. Gerçek ağ/anahtar yok."""
import io
import json
import os
import shutil
import socket
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ybs_asistan import db, tokencheck
from ybs_asistan.config import load_settings
from ybs_asistan.providers import openrouter as orm
from ybs_asistan.synthesis import export_packet
from ybs_asistan.synthesis_run import ONAY, execute

ROOT = Path(__file__).resolve().parents[1]
ENV = "YBS_SENTETIK_SENTEZ_ANAHTARI"
MODEL = "test/sentez-model"            # sentetik model; gerçek fiyat değildir

GOOD = """## Giriş ve kapsam
Kapsam.

## Bulgular
Birinci bulgu (Deneme, 2024, s. 3) [A01, s. 3].

Özetten bulgu [A02, özet].

## Kanıt sınırları
Sınırlı.

## Kaynakça
Deneme, A. (2024).
"""


def synthetic_counter(entry, model, messages):
    """Yalnız test: mesaj başına kelime + 4. Gerçek tokenizer değildir."""
    return sum(len(m["content"].split()) + 4 for m in messages), False, "sentetik test sayıcısı"


def settings_toml(allow=True, run_limit="0.25", tokenizer=True, context=1000):
    tok = f'''
[llm.tokenizer."{MODEL}"]
model = "{MODEL}"
yontem = "test_sentetik"
sohbet_sablonu = "test"
sablon_dogrulama = "sentetik test"
saglayici_sablon_payi_token = 0
''' if tokenizer else ""
    return tok + f'''
[llm]
provider = "openrouter"
allow_paid_calls = {"true" if allow else "false"}
api_key_env = "{ENV}"
timeout_seconds = 5
max_tokens = 64
[llm.roles.screener]
model = ""
[llm.roles.synthesizer]
model = "{MODEL}"
[llm.roles.auditor]
model = ""
[llm.pricing."{MODEL}"]
input_usd_per_mtok = "1.00"
output_usd_per_mtok = "2.00"
dogrulama = "sentetik test fiyatı"
context_window_tokens = {context}
context_verification = "sentetik test bağlamı"
text_only_pricing_verified = true
[budget]
max_cost_usd_per_run = "{run_limit}"
max_cost_usd_per_day = "0.50"
max_cost_usd_per_month = "5.00"
block_on_unknown_cost = true
'''


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class SynthesisRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / "config").mkdir()
        shutil.copy(ROOT / "config" / "research_profile.toml", self.home / "config")
        self.write_settings()
        self._env = mock.patch.dict(os.environ, {"YBS_HOME": str(self.home), ENV: "sentetik-anahtar-gercek-degil"})
        self._env.start()
        self._sock = mock.patch.object(socket, "socket", side_effect=AssertionError("ağ yasak"))
        self._sock.start()
        self._ctr = mock.patch.dict(tokencheck.COUNTERS, {"test_sentetik": synthetic_counter})
        self._ctr.start()
        self.http = []
        self.mode, self.content = "ok", GOOD
        self.finish, self.cout = "stop", 40
        self._op = mock.patch.object(orm.request, "build_opener", side_effect=lambda *h: self)
        self._op.start()
        self.run = self.home / "work" / "2026-01-01_sentetik"
        (self.run / "metin").mkdir(parents=True)
        entries = [{"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
                    "yazarlar": ["Deneme, A."], "yil": 2024, "baslik": "Sentetik"},
                   {"aday_no": "A02", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet",
                    "metin": "metin/A02.txt", "yazarlar": ["Deneme, B."], "yil": 2024, "baslik": "Sentetik 2"}]
        (self.run / "kaynaklar.json").write_text(json.dumps({"kaynaklar": entries}), encoding="utf-8")
        for sid in ("A01", "A02"):
            (self.run / "metin" / f"{sid}.txt").write_text(f"# {sid} | sentetik\nmetin {sid}", encoding="utf-8")
        (self.run / "sentez.md").write_text("MEVCUT SENTEZ", encoding="utf-8")
        conn = db.connect(self.home / "state" / "ybs.sqlite3")           # yalnız geçici DB
        db.init_db(conn)
        db.create_run(conn, db.upsert_topic(conn, "t", "T"), "2026-01-01", self.run)
        conn.commit()
        conn.close()
        _, _ = export_packet(self.run, self.home / "paket")
        self.manifest = self.home / "paket" / "manifest.json"

    def tearDown(self):
        for p in (self._op, self._ctr, self._sock, self._env):
            p.stop()
        self.tmp.cleanup()

    def write_settings(self, **kw):
        (self.home / "config" / "settings.toml").write_text(settings_toml(**kw), encoding="utf-8")

    # sahte opener
    def open(self, req, timeout):
        self.http.append(json.loads(req.data))
        if self.mode == "timeout":
            raise TimeoutError()
        return FakeResp(json.dumps({"model": MODEL, "choices": [{"finish_reason": self.finish, "message": {
            "role": "assistant", "content": self.content}}],
            "usage": {"prompt_tokens": 500, "completion_tokens": self.cout, "cost": 0.000321}}).encode())

    def go(self, real=True, name="c1", confirm=None):
        out = []
        asked = []
        def conf(msg):
            asked.append(msg)
            return ONAY if confirm is None else confirm
        code = execute(load_settings(), self.manifest, real=real, name=name, confirm=conf, echo=out.append)
        return code, "\n".join(out), asked

    def ledger(self):
        c = db.connect(self.home / "state" / "ybs.sqlite3", read_only=True)
        rows = [dict(r) for r in c.execute("SELECT status, actual_micro_usd FROM llm_calls ORDER BY id")]
        alarms = c.execute("SELECT COUNT(*) FROM meta WHERE key GLOB 'llm_safety_block:*'").fetchone()[0]
        c.close()
        return rows, alarms

    def out(self, name="c1"):
        return self.run / "sentez_calismalari" / name

    def test_plan_only_default(self):
        with mock.patch("ybs_asistan.synthesis_run.get_provider", side_effect=AssertionError("sağlayıcı yok")):
            code, text, asked = self.go(real=False)
        self.assertEqual(code, 0)
        self.assertIn("Çağrı planı", text)
        self.assertIn('"tahmini_ust_rezervasyon_mikro_usd": 1128', text)       # 1000*1 + 64*2
        self.assertFalse(self.out().exists())
        self.assertEqual((self.http, asked, self.ledger()), ([], [], ([], 0)))

    def test_plan_shows_token_check_and_real_mode_refuses_unverifiable_or_oversized(self):
        code, text, _ = self.go(real=False)
        self.assertIn('"yontem": "test_sentetik"', text)
        self.assertIn('"cikis_payi_token": 64', text)
        self.assertIn('"baglam_siniri": 1000', text)
        self.assertIn("Token/bağlam kontrolü: GEÇTİ", text)
        for name, kw in (("tokenizer yok", {"tokenizer": False}), ("sınır aşımı", {"context": 70})):
            with self.subTest(name):
                self.write_settings(**kw)
                with mock.patch("ybs_asistan.synthesis_run.db.connect", side_effect=AssertionError("DB yok")):
                    code, text, asked = self.go(name="t-" + str(len(name)))
                self.assertEqual(code, 2)
                self.assertIn("Token/bağlam kontrolü: GEÇMEDİ", text)
                self.assertIn("Gerçek gönderim kapalı", text)
                self.assertEqual((self.http, asked), ([], []))
                self.assertFalse((self.run / "sentez_calismalari").exists())
                self.assertFalse((self.run / ".openrouter-requests").exists())
        self.assertEqual(self.ledger(), ([], 0))

    def test_success_writes_new_dir_and_reports(self):
        code, text, _ = self.go()
        self.assertEqual(code, 0, text)
        self.assertEqual((self.out() / "sentez.md").read_text(encoding="utf-8"), GOOD)
        rap = json.loads((self.out() / "rapor.json").read_text(encoding="utf-8"))
        self.assertTrue(rap["saglayici"]["basarili"])
        self.assertTrue(rap["atif_denetimi"]["gecti"])
        self.assertEqual(rap["maliyet_defteri"][0]["actual_micro_usd"], 321)
        self.assertEqual(self.ledger(), ([{"status": "tamamlandi", "actual_micro_usd": 321}], 0))
        self.assertEqual(len(self.http), 1)
        self.assertFalse(self.http[0]["stream"])
        self.assertEqual((self.run / "sentez.md").read_text(encoding="utf-8"), "MEVCUT SENTEZ")
        for s in ("Sağlayıcı: BAŞARILI", "Maliyet: çağrı 1 tamamlandi", "GEÇTİ (yapısal)", "DOĞRULANMADI"):
            self.assertIn(s, text)

    def test_invalid_citation_keeps_draft_without_retry(self):
        self.content = GOOD.replace("[A01, s. 3]", "[A99, s. 3]")
        code, text, _ = self.go()
        self.assertEqual(code, 1)
        self.assertTrue((self.out() / "sentez.md").exists())
        rap = json.loads((self.out() / "rapor.json").read_text(encoding="utf-8"))
        self.assertEqual(rap["cikti_durumu"], "INCELEME_GEREKEN_TASLAK")
        self.assertTrue(rap["saglayici"]["basarili"])
        self.assertIn("A99", text)
        self.assertEqual(len(self.http), 1)

    def _draft_report(self, suffix, durum, marker):
        code, text, _ = self.go()
        self.assertEqual(code, 4)                                   # SAGLAYICI_BASARISIZ
        self.assertFalse((self.out() / "sentez.md").exists())
        self.assertTrue((self.out() / ("sentez" + suffix)).is_file())
        rap = json.loads((self.out() / "rapor.json").read_text(encoding="utf-8"))
        self.assertFalse(rap["saglayici"]["basarili"])
        self.assertIsNone(rap["atif_denetimi"])
        self.assertEqual(rap["cikti_durumu"], durum)
        self.assertEqual(rap["inceleme_taslagi"], "sentez" + suffix)
        self.assertIn("İnceleme taslağı (" + durum, text)
        self.assertNotIn(marker, text)                              # taslak metni konsola basılmaz
        self.assertEqual(len(self.http), 1)

    def test_truncated_response_reported_as_review_draft(self):
        self.finish, self.content = "length", "KESIKSENTEZMETNI yarım"
        self._draft_report(orm.TRUNCATED_SUFFIX, "KESIK_TASLAK_INCELEME_GEREKIR", "KESIKSENTEZMETNI")

    def test_provider_rejection_reported_as_review_draft(self):
        self.cout, self.content = 500, "REDSENTEZMETNI üst sınırı aşan"   # max_tokens 64 aşılır
        self._draft_report(orm.REJECTED_SUFFIX, "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR", "REDSENTEZMETNI")

    def test_timeout_reports_unknown_cost_and_blocks_next(self):
        self.mode = "timeout"
        code, text, _ = self.go()
        self.assertEqual(code, 4)
        self.assertIn("BİLİNMİYOR (sıfır sayılmaz)", text)
        self.assertFalse((self.out() / "sentez.md").exists())
        self.assertIsNone(json.loads((self.out() / "rapor.json").read_text(encoding="utf-8"))["atif_denetimi"])
        self.assertEqual(self.ledger(), ([{"status": "maliyet_belirsiz", "actual_micro_usd": None}], 1))
        self.mode = "ok"
        code, _, _ = self.go(name="c2")                                  # yeni dizinle de engelli
        self.assertEqual(code, 4)
        self.assertEqual(len(self.http), 1)

    def test_budget_rejection_no_http(self):
        self.write_settings(run_limit="0.000001")
        code, text, _ = self.go()
        self.assertEqual(code, 4)
        self.assertIn("bütçe kapısında reddedildi", text)
        self.assertEqual(self.http, [])
        self.assertEqual(self.ledger()[0][0]["status"], "reddedildi")

    def test_overwrite_protection(self):
        self.out().mkdir(parents=True)
        (self.out() / "sentez.md").write_text("ESKİ", encoding="utf-8")
        code, text, asked = self.go()
        self.assertEqual(code, 2)
        self.assertIn("üzerine yazılmaz", text)
        self.assertEqual((self.out() / "sentez.md").read_text(encoding="utf-8"), "ESKİ")
        self.assertEqual((self.http, asked), ([], []))

    def test_paid_calls_disabled_stops_before_confirmation(self):
        self.write_settings(allow=False)
        code, text, asked = self.go()
        self.assertEqual(code, 2)
        self.assertIn("allow_paid_calls", text)
        self.assertEqual((self.http, asked, self.ledger()), ([], [], ([], 0)))
        self.assertFalse(self.out().exists())

    def test_wrong_confirmation_and_changed_packet(self):
        code, _, _ = self.go(confirm="evet")
        self.assertEqual(code, 2)
        self.assertFalse(self.out().exists())
        (self.run / "metin" / "A01.txt").write_text("# A01 | x\nDEĞİŞTİ", encoding="utf-8")
        code, text, asked = self.go()
        self.assertEqual(code, 3)
        self.assertIn("PAKET DEĞİŞMİŞ", text)
        self.assertEqual((self.http, asked), ([], []))

    def test_plan_mode_no_key_db_lock_or_files(self):
        db_path = self.home / "state" / "ybs.sqlite3"
        before = sorted((p.name, p.read_bytes()) for p in db_path.parent.iterdir())
        with mock.patch.dict(os.environ, {ENV: ""}), \
                mock.patch("ybs_asistan.synthesis_run.db.connect", side_effect=AssertionError("DB yok")):
            code, _, asked = self.go(real=False)
        self.assertEqual(code, 0)
        self.assertEqual(before, sorted((p.name, p.read_bytes()) for p in db_path.parent.iterdir()))
        self.assertFalse((self.run / ".openrouter-requests").exists())
        self.assertFalse((self.run / "sentez_calismalari").exists())
        self.assertEqual((self.http, asked), ([], []))

    def test_same_request_not_resent(self):
        self.assertEqual(self.go()[0], 0)
        code, text, _ = self.go(name="c2")                               # aynı gövde, yeni dizin
        self.assertEqual(code, 4)
        self.assertIn("daha önce işaretlendi", text)
        self.assertEqual(len(self.http), 1)
        self.assertEqual(len(self.ledger()[0]), 1)

    def test_v2_db_not_migrated(self):
        conn = db.connect(self.home / "state" / "ybs.sqlite3")
        conn.execute("DROP TABLE llm_calls")
        conn.commit()
        conn.close()
        code, text, _ = self.go()
        self.assertEqual(code, 2)
        self.assertEqual(self.http, [])
        c = db.connect(self.home / "state" / "ybs.sqlite3", read_only=True)
        self.assertIsNone(c.execute("SELECT 1 FROM sqlite_master WHERE name='llm_calls'").fetchone())
        c.close()

    def test_windows_unsafe_output_names_rejected(self):
        for bad in ("CON", "nul", "aux.txt", "Com1", "lpt9.md", "c1.", "..", "a/b"):
            with self.subTest(bad):
                code, text, asked = self.go(name=bad)
                self.assertEqual(code, 2)
                self.assertIn("Geçersiz çıktı adı", text)
                self.assertEqual((self.http, asked), ([], []))
        self.assertFalse((self.run / "sentez_calismalari").exists())
        self.assertEqual(self.go(real=False, name="console.v1")[0], 0)     # ayrılmış ad öneki değil

    def test_unexpected_sqlite_error_before_call(self):
        with mock.patch("ybs_asistan.synthesis_run.get_provider",
                        side_effect=sqlite3.OperationalError("database is locked")):
            code, text, asked = self.go()
        self.assertEqual(code, 2)
        self.assertIn("Beklenmeyen veritabanı hatası (OperationalError)", text)
        self.assertEqual((self.http, asked), ([], []))
        self.assertFalse(self.out().exists())

    def test_unexpected_sqlite_error_during_call_keeps_report(self):
        orig = orm.OpenRouterProvider.run

        def boom(prov, task, out):
            orig(prov, task, out)
            raise sqlite3.OperationalError("disk I/O error")

        with mock.patch.object(orm.OpenRouterProvider, "run", boom):
            code, text, _ = self.go()
        self.assertEqual(code, 4)
        rap = json.loads((self.out() / "rapor.json").read_text(encoding="utf-8"))
        self.assertFalse(rap["saglayici"]["basarili"])
        self.assertIsNone(rap["atif_denetimi"])
        self.assertEqual(rap["maliyet_defteri"][0]["actual_micro_usd"], 321)   # maliyet kaydı korunur
        self.assertEqual(len(self.http), 1)


if __name__ == "__main__":
    unittest.main()
