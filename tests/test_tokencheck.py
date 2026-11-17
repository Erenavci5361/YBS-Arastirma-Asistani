"""Gönderim öncesi token/bağlam kontrolü — ağsız, sentetik sayıcı, geçici SQLite, sentetik anahtar."""
import copy
import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ybs_asistan import db, tokencheck
from ybs_asistan.providers.base import ProviderError, Role, Task
from ybs_asistan.providers.openrouter import OpenRouterProvider, chat_messages

MODEL = 'fixture/text-model'


def counter(entry, model, messages):
    """Sentetik: mesaj başına kelime + 4 (yalnız test)."""
    return sum(len(m['content'].split()) + 4 for m in messages), False, 'sentetik'


def cfg(context=200, max_tokens=50, pay=0, method='test_sentetik', tok_model=MODEL, tokenizer=True):
    llm = {'provider': 'openrouter', 'allow_paid_calls': True, 'api_key_env': 'YBS_TOKENCHECK_TEST_KEY',
           'timeout_seconds': 3, 'max_tokens': max_tokens, 'roles': {'synthesizer': {'model': MODEL}},
           'pricing': {MODEL: {'input_usd_per_mtok': '1', 'output_usd_per_mtok': '2', 'dogrulama': 'fixture',
                               'context_window_tokens': context, 'context_verification': 'fixture',
                               'text_only_pricing_verified': True}}}
    if tokenizer:
        llm['tokenizer'] = {MODEL: {'model': tok_model, 'yontem': method, 'sohbet_sablonu': 'test',
                                    'sablon_dogrulama': 'fixture', 'saglayici_sablon_payi_token': pay}}
    return {'llm': llm, 'budget': {'max_cost_usd_per_run': '0.25', 'max_cost_usd_per_day': '0.50',
                                   'max_cost_usd_per_month': '5', 'block_on_unknown_cost': True}}


class PreflightTest(unittest.TestCase):
    def setUp(self):
        p = patch.dict(tokencheck.COUNTERS, {'test_sentetik': counter})
        p.start()
        self.addCleanup(p.stop)
        self.msgs = [{'role': 'system', 'content': 'a b c'}, {'role': 'user', 'content': 'd e'}]   # 3+4 + 2+4 = 13

    def check(self, c, **kw):
        return tokencheck.preflight(c['llm'], MODEL, self.msgs, max_tokens=c['llm']['max_tokens'],
                                    context=c['llm']['pricing'][MODEL]['context_window_tokens'], **kw)

    def test_fits_and_exact_boundary(self):
        r = self.check(cfg(context=63, max_tokens=50))          # 13 + 0 + 50 = 63
        self.assertTrue(r.ok, r.gerekce)
        self.assertEqual((r.girdi_token, r.cikis_payi_token, r.toplam, r.baglam_siniri), (13, 50, 63, 63))
        self.assertTrue(self.check(cfg(context=70, max_tokens=50, pay=7)).ok)   # 13 + 7 + 50 = 70

    def test_exceeds_including_template_margin_and_output(self):
        self.assertFalse(self.check(cfg(context=62, max_tokens=50)).ok)
        r = self.check(cfg(context=70, max_tokens=50, pay=8))
        self.assertFalse(r.ok)
        self.assertIn('aşılıyor', r.gerekce)

    def test_missing_or_mismatched_tokenizer_fails_closed(self):
        cases = {
            'tanım yok': cfg(tokenizer=False),
            'model uyumsuz': cfg(tok_model='other/model'),
            'yöntem kayıtlı değil': cfg(method='karakter_bolu_4'),
        }
        for name, c in cases.items():
            with self.subTest(name):
                r = self.check(c)
                self.assertFalse(r.ok)
                self.assertIsNone(r.girdi_token)
        bad = cfg()
        del bad['llm']['tokenizer'][MODEL]['saglayici_sablon_payi_token']
        self.assertFalse(self.check(bad).ok)
        bad = cfg()
        bad['llm']['tokenizer'][MODEL]['sablon_dogrulama'] = ''
        self.assertFalse(self.check(bad).ok)

    def test_counter_failures_and_invalid_results_fail_closed(self):
        def raises(*a):
            raise tokencheck.TokenCheckError('tokenizer dosyası yok')
        for name, fn in (('hata', raises), ('sıfır', lambda *a: (0, False, 'x')),
                         ('float', lambda *a: (12.5, False, 'x')), ('beklenmedik', lambda *a: 1 / 0)):
            with self.subTest(name), patch.dict(tokencheck.COUNTERS, {'test_sentetik': fn}):
                self.assertFalse(self.check(cfg(context=10_000)).ok)

    def test_no_production_counter_registered(self):
        with patch.dict(tokencheck.COUNTERS, {}, clear=True):
            self.assertFalse(self.check(cfg(context=10_000)).ok)


class ProviderRejectionTest(unittest.TestCase):
    """Reddedilen istekte HTTP, bütçe rezervasyonu, istek kilidi ve anahtar okuma olmaz."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.conn = db.connect(self.root / 't.sqlite3')
        self.addCleanup(self.conn.close)
        db.init_db(self.conn)
        self.rid = db.create_run(self.conn, db.upsert_topic(self.conn, 't', 'T'), '2000-01-01', self.root)
        self.conn.commit()
        self.addCleanup(patch.stopall)
        patch.dict(tokencheck.COUNTERS, {'test_sentetik': counter}).start()
        patch.object(socket.socket, 'connect', side_effect=AssertionError('AĞ YASAK')).start()
        self.opener = patch('ybs_asistan.providers.openrouter.request.build_opener',
                            side_effect=AssertionError('HTTP YASAK')).start()
        self.task = Task(Role.SYNTHESIZER, 'sentez', 'kurallar', 'veri metni burada', self.root / 'o.md')

    def run_with(self, c):
        env = patch.dict(os.environ, {'YBS_TOKENCHECK_TEST_KEY': 'sentetik'})
        reads = []
        real_get = os.environ.get
        def spy(k, d=None):
            if k == 'YBS_TOKENCHECK_TEST_KEY':
                reads.append(k)
            return real_get(k, d)
        with env, patch.object(os.environ, 'get', side_effect=spy), self.assertRaises(ProviderError) as cm:
            OpenRouterProvider(c['llm'], conn=self.conn, budget_cfg=c, run_id=self.rid).run(self.task, self.root)
        return str(cm.exception), reads

    def assert_nothing_happened(self, reads):
        self.opener.assert_not_called()
        self.assertEqual(reads, [])                                                 # anahtar okunmadı
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM llm_calls').fetchone()[0], 0)   # rezervasyon yok
        self.assertFalse((self.root / '.openrouter-requests').exists())            # kilit yok
        self.assertFalse(self.task.output_path.exists())

    def test_over_limit_request_rejected_before_key_budget_and_lock(self):
        msg, reads = self.run_with(cfg(context=60, max_tokens=50))
        self.assertIn('Token/bağlam ön kontrolü', msg)
        self.assert_nothing_happened(reads)

    def test_unverifiable_request_rejected_even_if_small(self):
        for c in (cfg(tokenizer=False, context=100_000), cfg(tok_model='x/y', context=100_000)):
            with self.subTest(c['llm'].get('tokenizer')):
                msg, reads = self.run_with(c)
                self.assertIn('doğrulanamadı' if 'tokenizer' not in c['llm'] else 'eşleşmiyor', msg)
                self.assert_nothing_happened(reads)

    def test_counted_messages_are_exactly_the_sent_messages(self):
        seen = []
        def spy(entry, model, messages):
            seen.append(copy.deepcopy(messages))
            return counter(entry, model, messages)
        with patch.dict(tokencheck.COUNTERS, {'test_sentetik': spy}):
            p = OpenRouterProvider(cfg()['llm'], conn=self.conn, budget_cfg=cfg(), run_id=self.rid)
            data = p._prepare(self.task, self.root)[-1]
        import json
        self.assertEqual(seen, [json.loads(data)['messages']])
        self.assertEqual(seen[0], chat_messages(self.task))


if __name__ == '__main__':
    unittest.main()
