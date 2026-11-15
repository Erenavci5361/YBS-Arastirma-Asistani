"""Ağsız sağlayıcı; gerçek bütçe işlevleri ve yalnız geçici dosyalar."""
import copy
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from ybs_asistan import budget, db
from ybs_asistan.providers.base import LLMProvider, ProviderError, Role, Task
from ybs_asistan.providers import get_provider


class DryRunTest(unittest.TestCase):
    def provider(self, **kwargs):
        from ybs_asistan.providers.dry_run import DryRunProvider
        return DryRunProvider(**kwargs)

    def task(self, p, name='output.md'):
        return Task(Role.SYNTHESIZER, 'simülasyon', '', 'Bu bir akademik istek değildir.', p.root / name)

    def rows(self, p):
        c = db.connect(p.database, read_only=True)
        try:
            return [dict(r) for r in c.execute('SELECT * FROM llm_calls ORDER BY id')]
        finally:
            c.close()

    def test_success_offline_and_cleanup(self):
        # Ağ veya anahtar erişimi eklenmesi bu uçtan uca testi bozar.
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch('os.getenv', side_effect=AssertionError('key lookup forbidden')):
            with self.provider() as p:
                self.assertIsInstance(p, LLMProvider)
                root = p.root
                result = p.run(self.task(p), p.root)
                self.assertEqual(result.status, 'completed')
                self.assertIn('SIMÜLASYON', result.output_path.read_text(encoding='utf-8'))
                row = self.rows(p)[0]
                self.assertEqual(row['provider'], 'dry_run')
                self.assertEqual(row['status'], 'tamamlandi')
                self.assertEqual(row['estimated_max_micro_usd'], 200_000)
                self.assertEqual(row['actual_micro_usd'], 60_000)
        self.assertFalse(root.exists())

    def test_limits_and_config_lock(self):
        limits = {'max_cost_usd_per_run': '0.01', 'max_cost_usd_per_day': '0.50',
                  'max_cost_usd_per_month': '5.00'}
        original = copy.deepcopy(limits)
        with self.provider(limits=limits) as p:
            with self.assertRaises(budget.BudgetError):
                p.run(self.task(p), p.root)
            self.assertFalse(self.task(p).output_path.exists())
            self.assertEqual(self.rows(p)[0]['status'], 'reddedildi')
        self.assertEqual(limits, original)
        with self.assertRaises(ProviderError):
            get_provider({'provider': 'openai_compatible', 'allow_paid_calls': False})

    def test_unknown_cost_blocks_next_call(self):
        with self.provider() as p:
            with patch.object(p, '_respond', return_value=('SIMÜLASYON', None, None)):
                result = p.run(self.task(p), p.root)
            self.assertEqual(result.status, 'maliyet_belirsiz')
            self.assertFalse(result.output_path.exists())
            with self.assertRaises(budget.BudgetError):
                p.run(self.task(p, 'next.md'), p.root)
            self.assertEqual([r['status'] for r in self.rows(p)], ['maliyet_belirsiz', 'reddedildi'])

    def test_call_error_retains_reservation(self):
        with self.provider() as p:
            with patch.object(p, '_respond', side_effect=ProviderError('simulated failure')):
                with self.assertRaises(ProviderError):
                    p.run(self.task(p), p.root)
            row = self.rows(p)[0]
            self.assertEqual(row['status'], 'basarisiz')
            self.assertEqual(row['estimated_max_micro_usd'], 200_000)
            self.assertIsNone(row['actual_micro_usd'])
            self.assertFalse(self.task(p).output_path.exists())

    def test_rejects_external_and_existing_output(self):
        with self.provider() as p, tempfile.TemporaryDirectory() as other:
            task = self.task(p)
            task.output_path = Path(other) / 'preserve.md'
            with self.assertRaises(ProviderError):
                p.run(task, p.root)
            task = self.task(p)
            task.output_path.write_text('preserve', encoding='utf-8')
            with self.assertRaises(FileExistsError):
                p.run(task, p.root)
            self.assertEqual(task.output_path.read_text(encoding='utf-8'), 'preserve')
            self.assertEqual(self.rows(p), [])

    def test_parallel_reservations_use_same_temporary_ledger(self):
        limits = {'max_cost_usd_per_run': '1', 'max_cost_usd_per_day': '0.50',
                  'max_cost_usd_per_month': '5'}
        with self.provider(limits=limits) as p:
            barrier = threading.Barrier(6)
            errors = []
            def worker(i):
                try:
                    barrier.wait(timeout=5)
                    p.run(self.task(p, f'{i}.md'), p.root)
                except budget.BudgetError:
                    pass
                except Exception as exc:
                    errors.append(repr(exc))
            # Tutulan 0.20 rezervasyonlar tamamlanmadan bütün kapıları sınar.
            release = threading.Event()
            original = p._respond
            def response(task):
                if not release.wait(5):
                    raise RuntimeError('test timeout')
                return original(task)
            with patch.object(p, '_respond', side_effect=response):
                threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
                for t in threads:
                    t.start()
                # İlk iki çağrı beklerken reddedilen diğer dört işçi biter.
                import time
                deadline = time.monotonic() + 4
                while time.monotonic() < deadline:
                    rows = self.rows(p)
                    if len(rows) == 6:
                        break
                    time.sleep(0.01)
                release.set()
                for t in threads:
                    t.join(timeout=6)
            self.assertEqual(errors, [])
            self.assertFalse(any(t.is_alive() for t in threads))
            states = [r['status'] for r in self.rows(p)]
            self.assertEqual(states.count('tamamlandi'), 2)
            self.assertEqual(states.count('reddedildi'), 4)


if __name__ == '__main__':
    unittest.main()
