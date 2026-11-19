"""Sahte HTTP, sentetik anahtar ve geçici SQLite; dış ağ kesinlikle yok."""
import copy
import io
import json
import os
import socket
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from ybs_asistan import budget, db, tokencheck
from ybs_asistan.providers import get_provider
from ybs_asistan.providers.base import ProviderError, Role, Task

KEY = 'synthetic-secret-not-a-real-key'
MODEL = 'fixture/text-model'


def synthetic_counter(entry, model, messages):
    """Testlere özgü deterministik sayıcı: mesaj başına kelime + 4. Gerçek tokenizer değildir."""
    return sum(len(m['content'].split()) + 4 for m in messages), False, 'sentetik test sayıcısı'


def configuration():
    return {
        'llm': {'provider': 'openrouter', 'allow_paid_calls': True,
                'api_key_env': 'YBS_TEST_ONLY_KEY',
                'timeout_seconds': 3, 'max_tokens': 50,
                'roles': {'synthesizer': {'model': MODEL}, 'auditor': {'model': MODEL}},
                'pricing': {MODEL: {'input_usd_per_mtok': '1', 'output_usd_per_mtok': '2',
                                    'dogrulama': 'fixture only; not real pricing',
                                    'context_window_tokens': 1000,
                                    'context_verification': 'fixture only',
                                    'text_only_pricing_verified': True}},
                # Yalnız testte kayıtlı sentetik sayıcı (gerçek tokenizer değildir).
                'tokenizer': {MODEL: {'model': MODEL, 'yontem': 'test_sentetik', 'sohbet_sablonu': 'test',
                                      'sablon_dogrulama': 'fixture only',
                                      'saglayici_sablon_payi_token': 0}}},
        'budget': {'max_cost_usd_per_run': '0.25', 'max_cost_usd_per_day': '0.50',
                   'max_cost_usd_per_month': '5', 'block_on_unknown_cost': True},
    }


def response(**overrides):
    value = {'model': MODEL, 'choices': [{'finish_reason': 'stop',
              'message': {'role': 'assistant', 'content': 'Sahte yanıt'}}],
             'usage': {'prompt_tokens': 20, 'completion_tokens': 10, 'cost': 0.00004}}
    value.update(overrides)
    return json.dumps(value).encode('utf-8')


class OpenRouterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.conn = db.connect(self.root / 'test.sqlite3')
        self.addCleanup(self.conn.close)
        db.init_db(self.conn)
        tid = db.upsert_topic(self.conn, 'test', 'Test')
        self.rid = db.create_run(self.conn, tid, '2000-01-01', self.root)
        self.conn.commit()
        self.cfg = configuration()
        self.task = Task(Role.SYNTHESIZER, 'sentez', 'Sabit kurallar', 'Veri', self.root / 'output.md')
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {'YBS_TEST_ONLY_KEY': KEY}).start()
        patch.dict(tokencheck.COUNTERS, {'test_sentetik': synthetic_counter}).start()
        # Her testte HTTP sahtesi unutulursa gerçek bağlantı yerine hata olur.
        self.network = patch.object(socket.socket, 'connect', side_effect=AssertionError('REAL NETWORK FORBIDDEN')).start()
        # DNS de ağa çıkmasın; gerçek transport testinde yerel sahte adres dönsün.
        patch.object(socket, 'getaddrinfo', return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 443))]).start()

    def provider(self, cfg=None):
        from ybs_asistan.providers.openrouter import OpenRouterProvider
        c = cfg or self.cfg
        return OpenRouterProvider(c['llm'], conn=self.conn, budget_cfg=c, run_id=self.rid)

    def rows(self):
        return [dict(r) for r in self.conn.execute('SELECT * FROM llm_calls ORDER BY id')]

    def fake_http(self, raw=None, error=None):
        def send(request, timeout):
            # Gerçek defterde rezervasyon HTTP'den ÖNCE görünmeli.
            self.assertEqual(self.rows()[-1]['status'], 'rezerve')
            self.sent.append((request, timeout))
            if error:
                raise error
            return io.BytesIO(response() if raw is None else raw)
        self.sent = []
        return patch('urllib.request.OpenerDirector.open', side_effect=send)

    def test_success_reserves_before_http_and_reconciles_reported_cost(self):
        original = copy.deepcopy(self.cfg)
        with self.fake_http():
            result = self.provider().run(self.task, self.root)
        self.assertEqual(result.status, 'completed')
        self.assertEqual(result.output_path.read_text(encoding='utf-8'), 'Sahte yanıt')
        self.assertEqual(self.cfg, original)
        row = self.rows()[0]
        self.assertEqual((row['status'], row['actual_micro_usd'], row['cost_source']),
                         ('tamamlandi', 40, 'saglayici'))
        self.assertEqual(row['estimated_max_micro_usd'], 1100)
        request, timeout = self.sent[0]
        body = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://openrouter.ai/api/v1/chat/completions')
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(timeout, 3)
        self.assertEqual(body['max_tokens'], 50)
        self.assertEqual(body['model'], MODEL)
        self.assertFalse(body['stream'])
        self.assertFalse(body['provider']['allow_fallbacks'])
        self.assertTrue(body['provider']['require_parameters'])
        self.assertEqual(body['provider']['max_price'], {'prompt': 1, 'completion': 2, 'request': 0})
        self.assertEqual(body['messages'][0]['role'], 'system')
        self.assertNotIn(KEY, request.data.decode())
        self.network.assert_not_called()

    def test_http_errors_keep_reservation_and_do_not_retry(self):
        for code in (401, 429, 500):
            with self.subTest(code=code):
                # Bağımsız hata vakaları; yalnız geçici test defterini sıfırla.
                self.conn.execute('DELETE FROM llm_calls')
                self.conn.execute("DELETE FROM meta WHERE key LIKE 'llm_safety_block:%'")
                self.conn.commit()
                self.task.user = f'case {code}'
                error = HTTPError('https://openrouter.ai', code, KEY, {}, io.BytesIO(KEY.encode()))
                self.addCleanup(error.close)
                with self.fake_http(error=error):
                    with self.assertRaises(ProviderError) as caught:
                        self.provider().run(self.task, self.root)
                self.assertNotIn(KEY, str(caught.exception))
                row = self.rows()[-1]
                self.assertEqual(row['status'], 'maliyet_belirsiz')
                self.assertIsNone(row['actual_micro_usd'])
                self.assertEqual(row['estimated_max_micro_usd'], 1100)
                self.assertEqual(len(self.sent), 1)
                self.task.user = f'new request after {code}'
                with self.fake_http():
                    with self.assertRaisesRegex(budget.BudgetError, 'insan incelemesi'):
                        self.provider().run(self.task, self.root)
                    self.assertEqual(self.sent, [])

    def test_timeout_and_repeat_are_blocked_across_instances(self):
        with self.fake_http(error=TimeoutError(KEY)):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0]['status'], 'maliyet_belirsiz')
        self.assertFalse(self.task.output_path.exists())

    def test_invalid_json_is_unknown_and_blocks_new_request(self):
        with self.fake_http(raw=b'not json'):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
            self.task.user = 'different request'
            with self.assertRaises(budget.BudgetError):
                self.provider().run(self.task, self.root)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.rows()[0]['status'], 'maliyet_belirsiz')

    def test_missing_usage_is_unknown_never_zero(self):
        with self.fake_http(raw=response(usage=None)):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        row = self.rows()[0]
        self.assertEqual(row['status'], 'maliyet_belirsiz')
        self.assertIsNone(row['actual_micro_usd'])
        self.assertFalse(self.task.output_path.exists())

    def test_tokens_without_cost_do_not_invent_actual_cost(self):
        with self.fake_http(raw=response(usage={'prompt_tokens': 20, 'completion_tokens': 10})):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        row = self.rows()[0]
        self.assertEqual(row['status'], 'maliyet_belirsiz')
        self.assertEqual((row['prompt_tokens'], row['completion_tokens']), (20, 10))
        self.assertIsNone(row['actual_micro_usd'])

    def test_budget_denial_prevents_http(self):
        self.cfg['budget']['max_cost_usd_per_run'] = '0.0001'
        with self.fake_http():
            with self.assertRaises(budget.BudgetError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.sent, [])
        self.assertEqual(self.rows()[0]['status'], 'reddedildi')

    def test_missing_or_unverified_pricing_or_context_prevents_http(self):
        for key in ('input_usd_per_mtok', 'dogrulama', 'context_window_tokens',
                    'context_verification', 'text_only_pricing_verified'):
            with self.subTest(key=key):
                cfg = configuration()
                del cfg['llm']['pricing'][MODEL][key]
                with self.fake_http():
                    with self.assertRaises((budget.BudgetError, ProviderError)):
                        self.provider(cfg).run(self.task, self.root)
                self.assertEqual(self.sent, [])

    def test_paid_lock_and_missing_budget_context_fail_before_key_lookup(self):
        from ybs_asistan.providers.openrouter import OpenRouterProvider
        with patch('os.environ.get', side_effect=AssertionError('key lookup forbidden')):
            with self.assertRaises(ProviderError):
                get_provider({'provider': 'openrouter', 'allow_paid_calls': False})
            with self.assertRaises(ProviderError):
                OpenRouterProvider(self.cfg['llm']).run(self.task, self.root)
            disabled = configuration()
            disabled['llm']['allow_paid_calls'] = False
            with self.assertRaises(ProviderError):
                self.provider(disabled).run(self.task, self.root)

    def test_factory_does_not_read_key_or_write_db_on_construction(self):
        with patch('os.environ.get', side_effect=AssertionError('key lookup forbidden')):
            p = get_provider(self.cfg['llm'], conn=self.conn, budget_cfg=self.cfg, run_id=self.rid)
        self.assertEqual(p.name, 'openrouter')
        self.assertEqual(self.rows(), [])

    def test_secrets_are_redacted_from_output_ledger_and_errors(self):
        raw = response(choices=[{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': KEY}}])
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream), self.fake_http(raw=raw):
            self.provider().run(self.task, self.root)
        self.assertNotIn(KEY, stream.getvalue())
        self.assertNotIn(KEY, self.task.output_path.read_text(encoding='utf-8'))
        self.assertNotIn(KEY, '\n'.join(self.conn.iterdump()))
        for path in self.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(KEY.encode(), path.read_bytes())

    def test_real_network_is_blocked_and_reservation_survives(self):
        # Gerçek urllib yolu kullanılır; socket kapısında durur, paket gönderilmez.
        with self.assertRaises(ProviderError):
            self.provider().run(self.task, self.root)
        self.network.assert_called()
        self.assertEqual(self.rows()[0]['status'], 'maliyet_belirsiz')
        self.assertIsNone(self.rows()[0]['actual_micro_usd'])

    def test_redirect_cannot_forward_key_or_repeat_post(self):
        from ybs_asistan.providers.openrouter import NoRedirect
        from urllib.request import Request
        headers = Message()
        headers['Location'] = 'https://example.invalid'
        with self.assertRaises(HTTPError) as caught:
            NoRedirect().http_error_302(Request('https://openrouter.ai/api/v1/chat/completions'),
                                       io.BytesIO(), 302, 'redirect', headers)
        caught.exception.close()
        self.network.assert_not_called()

    def test_existing_output_and_external_paths_are_preserved(self):
        self.task.output_path.write_text('preserve', encoding='utf-8')
        with self.fake_http():
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.task.output_path.read_text(encoding='utf-8'), 'preserve')
        self.assertEqual(self.sent, [])
        self.assertEqual(self.rows(), [])

    def test_invalid_usage_and_truncated_responses_do_not_publish(self):
        fixtures = [response(usage={'cost': -1}), response(usage={'cost': 'NaN'}),
                    response(usage={'prompt_tokens': True, 'completion_tokens': -1}),
                    response(choices=[{'finish_reason': 'length', 'message': {'content': 'partial'}}]),
                    response(error={'message': KEY})]
        for i, raw in enumerate(fixtures):
            with self.subTest(i=i):
                # Her belirsiz maliyet kendi geçici defterinde sınanmalı.
                self.conn.execute('DELETE FROM llm_calls')
                self.conn.execute("DELETE FROM meta WHERE key LIKE 'llm_safety_block:%'")
                self.conn.commit()
                self.task.user = str(i)
                with self.fake_http(raw=raw):
                    with self.assertRaises(ProviderError):
                        self.provider().run(self.task, self.root)
                self.assertFalse(self.task.output_path.exists())
                self.assertNotIn(KEY, '\n'.join(self.conn.iterdump()))

    def test_invalid_limits_and_missing_key_fail_without_http(self):
        for field, value in (('max_tokens', 0), ('max_tokens', True), ('max_tokens', 1000),
                             ('timeout_seconds', 0), ('timeout_seconds', float('inf')),
                             ('timeout_seconds', True)):
            cfg = configuration()
            cfg['llm'][field] = value
            with self.subTest(field=field, value=value), self.fake_http():
                with self.assertRaises(ProviderError):
                    self.provider(cfg).run(self.task, self.root)
                self.assertEqual(self.sent, [])
        with patch.dict(os.environ, {'YBS_TEST_ONLY_KEY': ''}), self.fake_http():
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
            self.assertEqual(self.sent, [])
        self.assertEqual(self.rows(), [])

    def test_invalid_token_values_with_known_cost_do_not_publish(self):
        raw = response(usage={'cost': 0.00004, 'prompt_tokens': True, 'completion_tokens': -1})
        with self.fake_http(raw=raw):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertFalse(self.task.output_path.exists())
        self.assertEqual(self.rows()[0]['actual_micro_usd'], 40)

    def test_unexpected_model_does_not_publish_but_keeps_known_cost(self):
        with self.fake_http(raw=response(model='fixture/other-model')):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertFalse(self.task.output_path.exists())
        self.assertEqual(self.rows()[0]['actual_micro_usd'], 40)

    def test_usage_cost_is_not_replaced_by_upstream_cost(self):
        raw = response(usage={'cost': 0.00004, 'cost_details': {'upstream_inference_cost': 0}})
        with self.fake_http(raw=raw):
            self.provider().run(self.task, self.root)
        self.assertEqual(self.rows()[0]['actual_micro_usd'], 40)

    def test_parallel_identical_requests_have_only_one_send(self):
        from ybs_asistan.providers.openrouter import OpenRouterProvider
        barrier = threading.Barrier(2)
        sent, outcomes = [], []
        def send(request, timeout):
            sent.append(request.data)
            return io.BytesIO(response())
        def worker():
            conn = db.connect(self.root / 'test.sqlite3')
            try:
                p = OpenRouterProvider(self.cfg['llm'], conn=conn, budget_cfg=self.cfg, run_id=self.rid)
                barrier.wait(timeout=5)
                p.run(self.task, self.root)
                outcomes.append('completed')
            except ProviderError:
                outcomes.append('blocked')
            except Exception as exc:
                outcomes.append(type(exc).__name__)
            finally:
                conn.close()
        with patch('urllib.request.OpenerDirector.open', side_effect=send):
            threads = [threading.Thread(target=worker) for _ in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=6)
        self.assertFalse(any(t.is_alive() for t in threads))
        self.assertCountEqual(outcomes, ['completed', 'blocked'])
        self.assertEqual(len(sent), 1)
        self.assertEqual(len(self.rows()), 1)

    def test_timeout_blocks_different_request_even_with_optional_guard_disabled(self):
        self.cfg['budget']['block_on_unknown_cost'] = False
        with self.fake_http(error=TimeoutError(KEY)):
            with self.assertRaisesRegex(ProviderError, 'insan incelemesi'):
                self.provider().run(self.task, self.root)
        self.task.user = 'another paid task'
        with self.fake_http():
            with self.assertRaisesRegex(budget.BudgetError, 'insan incelemesi'):
                self.provider().run(self.task, self.root)
            self.assertEqual(self.sent, [])
        self.assertEqual(self.rows()[0]['estimated_max_micro_usd'], 1100)
        self.assertIsNone(self.rows()[0]['actual_micro_usd'])

    def test_connection_lost_while_reading_is_unknown_and_blocks_next_call(self):
        class BrokenResponse(io.BytesIO):
            def read(self, *args):
                raise ConnectionResetError(KEY)
        with patch('urllib.request.OpenerDirector.open', return_value=BrokenResponse()):
            with self.assertRaisesRegex(ProviderError, 'insan incelemesi'):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.rows()[0]['status'], 'maliyet_belirsiz')
        self.assertIsNone(self.rows()[0]['actual_micro_usd'])
        self.task.user = 'different input'
        with self.fake_http():
            with self.assertRaises(budget.BudgetError):
                self.provider().run(self.task, self.root)
            self.assertEqual(self.sent, [])
        self.assertNotIn(KEY, '\n'.join(self.conn.iterdump()))

    def test_cost_overrun_is_recorded_and_blocks_subsequent_http(self):
        with self.fake_http(raw=response(usage={'prompt_tokens': 20, 'completion_tokens': 10,
                                               'cost': 0.001101})):
            with self.assertRaisesRegex(ProviderError, 'insan incelemesi'):
                self.provider().run(self.task, self.root)
        row = self.rows()[0]
        self.assertEqual(row['actual_micro_usd'], 1101)
        self.assertEqual(row['status'], 'tamamlandi')
        self.assertFalse(self.task.output_path.exists())
        self.task.user = 'different task after overrun'
        with self.fake_http():
            with self.assertRaisesRegex(budget.BudgetError, 'insan incelemesi'):
                self.provider().run(self.task, self.root)
            self.assertEqual(self.sent, [])

    # --- Sağlayıcı reddinde inceleme taslağı (metin kaybolmaz; çıktı sayılmaz) ---
    REJECTED = 'output.SAGLAYICI_RED_INCELEME_GEREKIR.md'
    TRUNCATED = 'output.KESIK_INCELEME_GEREKIR.md'

    def result_record(self):
        from ybs_asistan.providers.openrouter import RESULT_PREFIX
        call_id = self.rows()[-1]['id']
        row = self.conn.execute('SELECT value FROM meta WHERE key=?', (f'{RESULT_PREFIX}{call_id}',)).fetchone()
        return json.loads(row[0])

    def test_output_token_overrun_keeps_rejected_draft_without_new_alarm(self):
        raw = response(usage={'prompt_tokens': 20, 'completion_tokens': 500, 'cost': 0.00004})
        with self.fake_http(raw=raw):
            with self.assertRaisesRegex(ProviderError, 'içerik/üst sınır.*İnceleme taslağı: ' + self.REJECTED):
                self.provider().run(self.task, self.root)
        self.assertFalse(self.task.output_path.exists())
        body = (self.root / self.REJECTED).read_text(encoding='utf-8')
        self.assertTrue(body.startswith('<!-- SAĞLAYICI REDDİ — İNCELEME GEREKİR'))
        self.assertIn('cikti_token_ust_siniri_asildi', body)
        self.assertTrue(body.endswith('Sahte yanıt'))
        rec = self.result_record()
        self.assertEqual(rec['dogrulama_hatalari'], ['cikti_token_ust_siniri_asildi'])
        self.assertEqual(rec['inceleme_taslagi'], self.REJECTED)
        self.assertIsNone(rec['reasoning_tokens'])
        self.assertEqual(self.rows()[0]['actual_micro_usd'], 40)
        self.task.user = 'farklı istek: token aşımı kalıcı alarm koymaz'
        with self.fake_http():
            self.provider().run(self.task, self.root)
        self.assertEqual(len(self.sent), 1)

    def test_reasoning_tokens_recorded_but_reasoning_text_never_stored(self):
        raw = response(choices=[{'finish_reason': 'stop', 'message': {
                           'role': 'assistant', 'content': 'Görünür metin', 'reasoning': 'GIZLI-DUSUNCE-METNI'}}],
                       usage={'prompt_tokens': 20, 'completion_tokens': 900, 'cost': 0.00004,
                              'completion_tokens_details': {'reasoning_tokens': 880}})
        with self.fake_http(raw=raw):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.result_record()['reasoning_tokens'], 880)
        self.assertIn('Görünür metin', (self.root / self.REJECTED).read_text(encoding='utf-8'))
        for path in self.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(b'GIZLI-DUSUNCE-METNI', path.read_bytes())
        self.assertNotIn('GIZLI-DUSUNCE-METNI', '\n'.join(self.conn.iterdump()))

    def test_invalid_reasoning_tokens_value_is_not_recorded(self):
        raw = response(usage={'prompt_tokens': 20, 'completion_tokens': 10, 'cost': 0.00004,
                              'completion_tokens_details': {'reasoning_tokens': -3}})
        with self.fake_http(raw=raw):
            self.provider().run(self.task, self.root)
        rec = self.result_record()
        self.assertIsNone(rec['reasoning_tokens'])
        self.assertEqual(rec['dogrulama_hatalari'], [])
        self.assertIsNone(rec['inceleme_taslagi'])

    def test_valid_length_uses_truncated_draft(self):
        raw = response(choices=[{'finish_reason': 'length', 'message': {'role': 'assistant', 'content': 'yarım'}}])
        with self.fake_http(raw=raw):
            with self.assertRaisesRegex(ProviderError, 'Kesik taslak: ' + self.TRUNCATED):
                self.provider().run(self.task, self.root)
        self.assertTrue((self.root / self.TRUNCATED).read_text(encoding='utf-8').startswith('<!-- KESİK'))
        self.assertFalse((self.root / self.REJECTED).exists())
        rec = self.result_record()
        self.assertEqual(rec['dogrulama_hatalari'], ['finish_reason_length'])
        self.assertEqual(rec['inceleme_taslagi'], self.TRUNCATED)

    def test_length_with_other_failure_uses_rejected_draft(self):
        raw = response(choices=[{'finish_reason': 'length', 'message': {'content': 'yarım, rol yok'}}])
        with self.fake_http(raw=raw):
            with self.assertRaisesRegex(ProviderError, 'içerik/üst sınır'):
                self.provider().run(self.task, self.root)
        self.assertFalse((self.root / self.TRUNCATED).exists())
        self.assertFalse(self.task.output_path.exists())
        self.assertIn('yarım, rol yok', (self.root / self.REJECTED).read_text(encoding='utf-8'))
        self.assertEqual(self.result_record()['dogrulama_hatalari'], ['rol_assistant_degil', 'finish_reason_length'])

    def test_cost_overrun_and_missing_cost_keep_draft_and_existing_alarms(self):
        with self.fake_http(raw=response(usage={'prompt_tokens': 20, 'completion_tokens': 10, 'cost': 0.001101})):
            with self.assertRaisesRegex(ProviderError, 'rezervasyonu aştı.*İnceleme taslağı'):
                self.provider().run(self.task, self.root)
        self.assertIn('maliyet_rezervasyonu_asti', self.result_record()['dogrulama_hatalari'])
        self.assertTrue((self.root / self.REJECTED).is_file())
        self.task.user = 'alarm sonrası yeni istek'
        with self.fake_http(), self.assertRaisesRegex(budget.BudgetError, 'insan incelemesi'):
            self.provider().run(self.task, self.root)
        self.assertEqual(self.sent, [])

    def test_missing_cost_keeps_draft_and_cost_stays_unknown(self):
        with self.fake_http(raw=response(usage={'prompt_tokens': 20, 'completion_tokens': 10})):
            with self.assertRaisesRegex(ProviderError, 'maliyet alanı eksik.*İnceleme taslağı'):
                self.provider().run(self.task, self.root)
        self.assertIsNone(self.rows()[0]['actual_micro_usd'])
        self.assertEqual(self.result_record()['dogrulama_hatalari'], ['maliyet_alani_eksik_veya_gecersiz'])
        self.assertTrue((self.root / self.REJECTED).is_file())

    def test_error_field_or_multiple_choices_write_no_draft(self):
        cases = [response(error={'message': 'sağlayıcı hatası'}),
                 response(choices=[{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'a'}},
                                   {'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'b'}}])]
        for i, raw in enumerate(cases):
            with self.subTest(i=i):
                self.task.user = f'istek {i}'
                with self.fake_http(raw=raw), self.assertRaises(ProviderError):
                    self.provider().run(self.task, self.root)
                self.assertIsNone(self.result_record()['inceleme_taslagi'])
                self.assertFalse((self.root / self.REJECTED).exists())

    def test_rejected_draft_redacts_key(self):
        raw = response(model='fixture/other-model',
                       choices=[{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'x ' + KEY}}])
        with self.fake_http(raw=raw), self.assertRaises(ProviderError):
            self.provider().run(self.task, self.root)
        body = (self.root / self.REJECTED).read_text(encoding='utf-8')
        self.assertIn('[GİZLİ ANAHTAR KALDIRILDI]', body)
        self.assertIn('model_uyusmazligi', body)
        for path in self.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(KEY.encode(), path.read_bytes())

    def test_existing_draft_not_overwritten_and_rejection_not_masked(self):
        (self.root / self.REJECTED).write_text('ONCEKI TASLAK', encoding='utf-8')
        raw = response(usage={'prompt_tokens': 20, 'completion_tokens': 500, 'cost': 0.00004})
        with self.fake_http(raw=raw):
            with self.assertRaisesRegex(ProviderError, 'içerik/üst sınır') as ctx:
                self.provider().run(self.task, self.root)
        self.assertNotIn('İnceleme taslağı', str(ctx.exception))
        self.assertEqual((self.root / self.REJECTED).read_text(encoding='utf-8'), 'ONCEKI TASLAK')
        self.assertIsNone(self.result_record()['inceleme_taslagi'])

    def test_draft_write_failure_does_not_mask_rejection(self):
        (self.root / 'blok').write_text('dosya, klasör değil', encoding='utf-8')
        self.task.output_path = self.root / 'blok' / 'output.md'
        raw = response(choices=[{'finish_reason': 'length', 'message': {'role': 'assistant', 'content': 'yarım'}}])
        with self.fake_http(raw=raw):
            with self.assertRaisesRegex(ProviderError, 'Kesik taslak: yazılamadı'):
                self.provider().run(self.task, self.root)
        self.assertIsNone(self.result_record()['inceleme_taslagi'])
        self.assertEqual(self.rows()[0]['status'], 'tamamlandi')


if __name__ == '__main__':
    unittest.main()
