"""Bütçe koruması ve çağrı defteri — geçici veritabanları, ağ yok, API anahtarı yok."""
import tempfile
import threading
import json
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from ybs_asistan import budget, db
from ybs_asistan.budget import BudgetError

MODEL = "deneme/model"


def cfg(run="0.25", day="0.50", month="5.00", allow=True, pricing=True, block=True):
    c = {"llm": {"provider": "openai_compatible", "allow_paid_calls": allow, "pricing": {}},
         "budget": {"max_cost_usd_per_run": run, "max_cost_usd_per_day": day, "max_cost_usd_per_month": month,
                    "block_on_unknown_cost": block}}
    if pricing:   # test fiyatı: girdi 1 USD/Mtok, çıktı 2 USD/Mtok (gerçek bir modelin fiyatı değildir)
        c["llm"]["pricing"][MODEL] = {"input_usd_per_mtok": "1.00", "output_usd_per_mtok": "2.00"}
    return c


def at(s: str):
    t = datetime.fromisoformat(s)
    return lambda: t


class LedgerBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "s.sqlite3"
        self.conn = db.connect(self.path)
        db.init_db(self.conn)
        tid = db.upsert_topic(self.conn, "t", "T")
        self.run = db.create_run(self.conn, tid, "2026-01-01", Path(self.tmp.name))
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def new_run(self, n: int) -> int:
        tid = db.upsert_topic(self.conn, f"t{n}", f"T{n}")
        r = db.create_run(self.conn, tid, f"2026-01-{n + 1:02d}", Path(self.tmp.name))
        self.conn.commit()
        return r

    def reserve(self, c=None, run=None, tin=100_000, tout=50_000, clock=budget.utc_now, conn=None):
        return budget.reserve(conn or self.conn, c or cfg(), run_id=self.run if run is None else run, provider="openai_compatible",
                              model=MODEL, input_tokens_max=tin, output_tokens_max=tout, clock=clock)

    def statuses(self):
        return [r[0] for r in self.conn.execute("SELECT status FROM llm_calls ORDER BY id")]


class GateTest(LedgerBase):
    def test_estimate_uses_decimal_and_rounds_up(self):
        # 100k × 1 + 50k × 2 = 0,2 USD = 200 000 mikro-USD
        self.assertEqual(budget.estimate_micro(Decimal("1"), Decimal("2"), 100_000, 50_000), 200_000)
        self.assertEqual(budget.estimate_micro(Decimal("0.15"), Decimal("0.6"), 1, 1), 1)   # 0,00000075 -> yukarı 1
        self.assertEqual(budget.to_micro(budget.usd(0.1) + budget.usd(0.2)), 300_000)       # float hatası yok

    def test_zero_budget_rejected(self):
        for kw in ({"run": "0"}, {"day": "0"}, {"month": "0"}, {"run": 0.0}):
            with self.assertRaises(BudgetError):
                self.reserve(cfg(**kw))
        self.assertEqual(set(self.statuses()), {"reddedildi"})

    def test_paid_calls_disabled_missing_price_or_run(self):
        with self.assertRaisesRegex(BudgetError, "allow_paid_calls"):
            self.reserve(cfg(allow=False))
        with self.assertRaisesRegex(BudgetError, "fiyat bilgisi yok"):
            self.reserve(cfg(pricing=False))
        c = cfg()
        c["llm"]["pricing"][MODEL] = {"input_usd_per_mtok": "0", "output_usd_per_mtok": "0"}
        with self.assertRaisesRegex(BudgetError, "ucretsiz"):
            self.reserve(c)
        with self.assertRaisesRegex(BudgetError, "run_id"):
            budget.reserve(self.conn, cfg(), run_id=None, provider="p", model=MODEL, input_tokens_max=1, output_tokens_max=1)
        self.assertEqual(budget.summary(self.conn, cfg())["gun"]["toplam_dusulen"], 0)   # redler bütçeden düşmez

    def test_successful_reservation_and_completion(self):
        r = self.reserve()
        self.assertEqual(r.estimated_max_micro_usd, 200_000)
        self.assertEqual(budget.summary(self.conn, cfg())["gun"]["acik_ve_tutulan"], 200_000)   # açık rezervasyon tutulur
        self.assertEqual(budget.complete(self.conn, r.call_id, prompt_tokens=40_000, completion_tokens=10_000), "tamamlandi")
        row = self.conn.execute("SELECT * FROM llm_calls WHERE id=?", (r.call_id,)).fetchone()
        self.assertEqual((row["actual_micro_usd"], row["cost_source"]), (60_000, "fiyat_hesabi"))
        sm = budget.summary(self.conn, cfg())
        self.assertEqual((sm["gun"]["harcanan"], sm["gun"]["acik_ve_tutulan"], sm["gun"]["kalan"]), (60_000, 0, 440_000))
        with self.assertRaises(BudgetError):
            budget.complete(self.conn, r.call_id, prompt_tokens=1, completion_tokens=1)    # iki kez sonuçlandırılamaz
        r2 = self.reserve(run=self.new_run(1))
        budget.complete(self.conn, r2.call_id, prompt_tokens=None, completion_tokens=None, reported_cost_usd="0.012345")
        self.assertEqual(self.conn.execute("SELECT actual_micro_usd, cost_source FROM llm_calls WHERE id=?",
                                           (r2.call_id,)).fetchone()[:], (12_345, "saglayici"))

    def test_limit_exceeded_counts_open_reservations(self):
        self.reserve()                                          # 0,20 açık
        with self.assertRaisesRegex(BudgetError, "araştırma"):
            self.reserve()                                      # 0,40 > koşu limiti 0,25
        self.reserve(run=self.new_run(1))                       # gün: 0,40
        with self.assertRaisesRegex(BudgetError, "günlük"):
            self.reserve(run=self.new_run(2))                   # gün: 0,60 > 0,50
        with self.assertRaisesRegex(BudgetError, "aylık"):
            self.reserve(cfg(day="100", month="0.45"), run=self.new_run(3))
        self.assertEqual(self.statuses().count("rezerve"), 2)

    def test_failed_call_keeps_cost(self):
        r = self.reserve()
        budget.fail(self.conn, r.call_id, reason="HTTP 500")
        sm = budget.summary(self.conn, cfg())
        self.assertEqual(sm["gun"]["acik_ve_tutulan"], 200_000)   # sıfırlanmadı: tahmini üst sınır düşülür
        self.assertEqual(sm["dikkat"][0]["status"], "basarisiz")
        r2 = self.reserve(run=self.new_run(1))
        budget.fail(self.conn, r2.call_id, reason="zaman aşımı", reported_cost_usd="0.05")
        sm = budget.summary(self.conn, cfg())["gun"]
        # Kesin maliyetli başarısız çağrı harcanan; bilinmeyen tahmini üst sınırla tutulur; toplam çift sayılmaz.
        self.assertEqual((sm["harcanan"], sm["acik_ve_tutulan"], sm["toplam_dusulen"]), (50_000, 200_000, 250_000))

    def test_summary_classifies_known_failed_cost_as_spent(self):
        r = self.reserve()
        budget.fail(self.conn, r.call_id, reason="uzlaştırıldı", reported_cost_usd="0.0000042",
                    prompt_tokens=76, completion_tokens=4)
        sm = budget.summary(self.conn, cfg())
        self.assertEqual((sm["gun"]["harcanan"], sm["gun"]["acik_ve_tutulan"], sm["gun"]["toplam_dusulen"],
                          sm["gun"]["kalan"]), (5, 0, 5, 500_000 - 5))
        self.assertEqual(sm["ay"]["toplam_dusulen"], 5)
        r2 = self.reserve(run=self.new_run(1))                   # açık rezervasyon: tahmini üst sınır tutulur
        sm = budget.summary(self.conn, cfg())["gun"]
        self.assertEqual((sm["harcanan"], sm["acik_ve_tutulan"], sm["toplam_dusulen"]), (5, 200_000, 200_005))
        budget.fail(self.conn, r2.call_id, reason="timeout", cost_uncertain=True)
        sm = budget.summary(self.conn, cfg())
        self.assertEqual((sm["gun"]["harcanan"], sm["gun"]["acik_ve_tutulan"], sm["gun"]["toplam_dusulen"]),
                         (5, 200_000, 200_005))
        used = self.conn.execute(f"SELECT SUM({budget.CHARGE_SQL}) FROM llm_calls").fetchone()[0]
        self.assertEqual(used, sm["gun"]["toplam_dusulen"])      # rezervasyon kapısıyla aynı toplam
        with self.assertRaisesRegex(BudgetError, "Kalıcı"):
            self.reserve(run=self.new_run(2))

    def test_unknown_cost_blocks_new_calls(self):
        r = self.reserve()
        self.assertEqual(budget.complete(self.conn, r.call_id, prompt_tokens=None, completion_tokens=None), "maliyet_belirsiz")
        self.assertEqual(budget.summary(self.conn, cfg())["gun"]["acik_ve_tutulan"], 200_000)
        with self.assertRaisesRegex(BudgetError, "Maliyeti belirsiz"):
            self.reserve(run=self.new_run(1))
        self.reserve(cfg(block=False), run=self.new_run(2))      # yalnız açıkça kapatılırsa geçer (bütçe yine sayar)

    def test_utc_day_and_month_boundaries(self):
        c = cfg(run="1", day="0.25", month="0.45")
        self.reserve(c, clock=at("2026-01-31T23:59:59+00:00"))
        with self.assertRaisesRegex(BudgetError, "günlük"):
            self.reserve(c, run=self.new_run(1), clock=at("2026-01-31T23:59:59+00:00"))
        # İstanbul 01.02 01:30 = UTC 31.01 22:30 -> hâlâ 31 Ocak
        with self.assertRaisesRegex(BudgetError, "günlük"):
            self.reserve(c, run=self.new_run(2), clock=at("2026-02-01T01:30:00+03:00"))
        # UTC yeni gün ve yeni ay: gün ve ay sayaçları sıfırdan başlar
        self.reserve(c, run=self.new_run(3), clock=at("2026-02-01T00:00:01+00:00"))
        rows = self.conn.execute("SELECT period_day, period_month FROM llm_calls WHERE status='rezerve' ORDER BY id").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("2026-01-31", "2026-01"), ("2026-02-01", "2026-02")])
        sm = budget.summary(self.conn, c, clock=at("2026-02-01T12:00:00+00:00"))
        self.assertEqual((sm["gun"]["toplam_dusulen"], sm["ay"]["toplam_dusulen"]), (200_000, 200_000))


class ConcurrencyTest(LedgerBase):
    def test_parallel_reservations_never_exceed_daily_limit(self):
        runs = [self.new_run(i) for i in range(1, 11)]
        ok, rejected, errors = [], [], []
        barrier = threading.Barrier(len(runs))

        def worker(run_id):
            conn = db.connect(self.path)
            try:
                barrier.wait()
                self.reserve(run=run_id, conn=conn)
                ok.append(run_id)
            except BudgetError:
                rejected.append(run_id)
            except Exception as exc:   # kilit zaman aşımı vb. testte görünür olsun
                errors.append(repr(exc))
            finally:
                conn.close()
        threads = [threading.Thread(target=worker, args=(r,)) for r in runs]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(ok), 2)                      # 2 × 0,20 = 0,40 ≤ 0,50; üçüncüsü 0,60 olurdu
        self.assertEqual(len(rejected), 8)
        total = budget.summary(self.conn, cfg())["gun"]["toplam_dusulen"]
        self.assertLessEqual(total, 500_000)


class PersistentSafetyTest(LedgerBase):
    def test_overrun_blocks_other_provider_after_real_process_restart(self):
        r = self.reserve()
        budget.complete(self.conn, r.call_id, prompt_tokens=40_000, completion_tokens=10_000,
                        reported_cost_usd='0.2000011')
        row = self.conn.execute('SELECT * FROM llm_calls WHERE id=?', (r.call_id,)).fetchone()
        self.assertEqual(row['actual_micro_usd'], 200002)
        self.assertEqual(row['status'], 'tamamlandi')
        alarms = budget.summary(self.conn, cfg())['guvenlik_blokajlari']
        self.assertEqual(len(alarms), 1)
        self.assertEqual(alarms[0]['tur'], 'rezervasyon_asimi')
        self.assertEqual(alarms[0]['bildirilen_maliyet_usd'], '0.2000011')
        # Yeni interpreter: modül belleği, bağlantı, gün/ay ve sağlayıcı değişir.
        script = (
            'import sys,json; from pathlib import Path; from datetime import datetime,timezone; '
            'from ybs_asistan import budget,db; c=db.connect(Path(sys.argv[1])); '
            'cfg=json.loads(sys.argv[2]); '
            '\ntry:\n budget.reserve(c,cfg,run_id=int(sys.argv[3]),provider="other-provider",'
            'model="deneme/model",input_tokens_max=1,output_tokens_max=1,'
            'clock=lambda: datetime(2030,1,1,tzinfo=timezone.utc))'
            '\nexcept budget.BudgetError as exc:\n print(str(exc)); sys.exit(0)'
            '\nelse:\n sys.exit(2)\nfinally:\n c.close()'
        )
        result = subprocess.run([sys.executable, '-c', script, str(self.path),
                                 json.dumps(cfg(run='100', day='100', month='100', block=False)),
                                 str(self.run)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('insan incelemesi', result.stdout)
        self.assertEqual(self.statuses(), ['tamamlandi', 'reddedildi'])

    def test_unknown_transport_cost_survives_connection_restart_and_disabled_flag(self):
        r = self.reserve()
        budget.fail(self.conn, r.call_id, reason='network outcome unknown', cost_uncertain=True)
        self.assertEqual(self.statuses(), ['maliyet_belirsiz'])
        self.assertEqual(budget.summary(self.conn, cfg())['gun']['acik_ve_tutulan'], 200000)
        conn = db.connect(self.path)
        try:
            with self.assertRaisesRegex(BudgetError, 'insan incelemesi'):
                self.reserve(cfg(block=False), conn=conn, tin=1, tout=1)
        finally:
            conn.close()

    def test_parallel_reservations_wait_for_alarm_transaction_and_all_block(self):
        r = self.reserve()
        finalizing, release = threading.Event(), threading.Event()
        settlement_errors = []
        def held_clock():
            finalizing.set()
            if not release.wait(timeout=5):
                raise RuntimeError('settlement test timeout')
            return budget.utc_now()
        def finalizer():
            conn = db.connect(self.path)
            try:
                budget.complete(conn, r.call_id, prompt_tokens=1, completion_tokens=1,
                                reported_cost_usd='0.200001', clock=held_clock)
            except Exception as exc:
                settlement_errors.append(repr(exc))
            finally:
                conn.close()
        finalizer_thread = threading.Thread(target=finalizer)
        finalizer_thread.start()
        self.assertTrue(finalizing.wait(timeout=5))
        barrier = threading.Barrier(9)
        outcomes = []
        def worker():
            conn = db.connect(self.path)
            try:
                barrier.wait(timeout=5)
                self.reserve(cfg(block=False), conn=conn, tin=1, tout=1)
                outcomes.append('reserved')
            except BudgetError:
                outcomes.append('blocked')
            except Exception as exc:
                outcomes.append(type(exc).__name__)
            finally:
                conn.close()
        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        barrier.wait(timeout=5)
        release.set()
        finalizer_thread.join(timeout=6)
        for thread in threads:
            thread.join(timeout=6)
        self.assertFalse(finalizer_thread.is_alive())
        self.assertEqual(settlement_errors, [])
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(outcomes, ['blocked'] * 8)
        self.assertEqual(self.statuses().count('rezerve'), 0)

    def test_success_of_previously_reserved_call_does_not_clear_safety_alarm(self):
        first = self.reserve()
        second = self.reserve(run=self.new_run(1))
        budget.fail(self.conn, first.call_id, reason='outcome unknown', cost_uncertain=True)
        budget.complete(self.conn, second.call_id, prompt_tokens=1, completion_tokens=1,
                        reported_cost_usd='0.000003')
        self.assertEqual(len(budget.summary(self.conn, cfg())['guvenlik_blokajlari']), 1)
        with self.assertRaisesRegex(BudgetError, 'insan incelemesi'):
            self.reserve(cfg(block=False), tin=1, tout=1)

    def test_failed_call_with_reported_overrun_also_creates_alarm(self):
        r = self.reserve()
        budget.fail(self.conn, r.call_id, reason='failed with known cost', reported_cost_usd='0.200001')
        row = self.conn.execute('SELECT * FROM llm_calls WHERE id=?', (r.call_id,)).fetchone()
        self.assertEqual((row['status'], row['actual_micro_usd']), ('basarisiz', 200001))
        self.assertEqual(budget.summary(self.conn, cfg())['guvenlik_blokajlari'][0]['tur'], 'rezervasyon_asimi')
        with self.assertRaisesRegex(BudgetError, 'insan incelemesi'):
            self.reserve(cfg(block=False), tin=1, tout=1)


class MigrationTest(unittest.TestCase):
    def test_v2_database_migrates_without_data_loss(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "eski.sqlite3"
            conn = db.connect(path)
            db.init_db(conn)
            conn.execute("DROP TABLE llm_calls")                                 # v2 veritabanını taklit et
            conn.execute("UPDATE meta SET value='2' WHERE key='schema_version'")
            tid = db.upsert_topic(conn, "t", "T")
            rid = db.create_run(conn, tid, "2026-01-01", Path(d))
            db.complete_stage(conn, rid, db.Stage.PLANNED)
            conn.commit()
            before = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("topics", "runs", "stage_log", "sources")}
            snapshot = [tuple(r) for r in conn.execute("SELECT * FROM runs")]
            db.init_db(conn)
            conn.commit()
            self.assertEqual(conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0], str(db.SCHEMA_VERSION))
            self.assertTrue(conn.execute("SELECT 1 FROM sqlite_master WHERE name='llm_calls'").fetchone())
            after = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in before}
            self.assertEqual(before, after)
            self.assertEqual(snapshot, [tuple(r) for r in conn.execute("SELECT * FROM runs")])
            db.init_db(conn)                                                     # ikinci kez çalıştırmak zararsız
            self.assertEqual(conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0], str(db.SCHEMA_VERSION))
            conn.close()


if __name__ == "__main__":
    unittest.main()
