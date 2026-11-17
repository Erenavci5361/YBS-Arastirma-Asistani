"""Sağlayıcı-taraflı bağlam politikası (ayrı, varsayılan kapalı) — sahte HTTP; ağ ve gerçek anahtar yok."""
import hashlib
import io
import json
import unittest
from urllib.error import HTTPError

from ybs_asistan import budget, tokencheck
from ybs_asistan.providers.base import ProviderError

try:
    import test_openrouter as base
except ImportError:  # python -m unittest tests.test_context_policy
    from tests import test_openrouter as base

MODEL, KEY = base.MODEL, base.KEY
SLUG = "fixture-provider/fp8"


def policy(**kw):
    p = {"politika": tokencheck.POLICY, "etkin": True, "model": MODEL, "endpoint": SLUG,
         "endpoint_baglam_siniri": 1000, "endpoint_max_cikti": 100,
         "endpoint_dogrulama": "2026-11-17, https://openrouter.ai/api/v1/models/fixture/text-model/endpoints",
         "sikistirma_kapatma_dogrulama": "2026-11-17, https://openrouter.ai/docs/features/message-transforms (not)",
         "baglam_hatasi_dogrulama": "2026-11-17, https://openrouter.ai/docs/api-reference/errors context_length_exceeded"}
    p.update(kw)
    return p


class ContextPolicyTest(unittest.TestCase):
    setUp = base.OpenRouterTest.setUp
    provider, rows, fake_http = base.OpenRouterTest.provider, base.OpenRouterTest.rows, base.OpenRouterTest.fake_http

    def use_policy(self, **kw):
        self.cfg["llm"].pop("tokenizer")                       # kesin sayım tanımı yok
        self.cfg["llm"]["baglam_politikasi"] = {MODEL: policy(**kw)}

    def body(self):
        return json.loads(self.sent[-1][0].data)

    def test_policy_request_body(self):
        self.use_policy()
        with self.fake_http():
            self.assertEqual(self.provider().run(self.task, self.root).status, "completed")
        b = self.body()
        self.assertEqual(b["plugins"], [{"id": "context-compression", "enabled": False}])
        self.assertNotIn("transforms", b)
        self.assertEqual(b["provider"]["only"], [SLUG])
        self.assertFalse(b["provider"]["allow_fallbacks"])
        self.assertTrue(b["provider"]["require_parameters"])
        self.assertEqual(b["provider"]["max_price"], {"prompt": 1, "completion": 2, "request": 0})
        self.assertNotIn(KEY, self.sent[-1][0].data.decode())
        self.assertEqual(self.rows()[0]["estimated_max_micro_usd"], 1100)   # tam bağlam (1000×1 + 50×2)

    def test_exact_policy_unchanged_and_separate(self):
        with self.fake_http():
            self.provider().run(self.task, self.root)
        b = self.body()
        self.assertEqual((b["transforms"], b["plugins"]), ([], []))
        self.assertNotIn("only", b["provider"])
        chk = tokencheck.gate(self.cfg["llm"], MODEL, [{"role": "user", "content": "x"}], max_tokens=50, context=1000)
        self.assertIsNone(chk.politika)
        self.assertIsNotNone(chk.girdi_token)

    def test_policy_claims_no_local_count(self):
        self.use_policy()
        chk = tokencheck.gate(self.cfg["llm"], MODEL, [{"role": "user", "content": "x"}], max_tokens=50, context=1000)
        self.assertTrue(chk.ok)
        self.assertEqual(chk.politika, tokencheck.POLICY)
        self.assertIsNone(chk.girdi_token)
        self.assertIsNone(chk.toplam)
        self.assertIn("yerel token sayımı YAPILMADI", chk.gerekce)

    def test_token_block_remains_without_valid_policy(self):
        cases = {
            "politika yok": {},
            "başka model": {"model": "other/model"},
            "etkin değil": {"etkin": False},
            "temel slug": {"endpoint": "fixture-provider"},
            "belgesiz sıkıştırma": {"sikistirma_kapatma_dogrulama": "doğrulandı"},
            "tarihsiz hata belgesi": {"baglam_hatasi_dogrulama": "https://openrouter.ai/docs/api-reference/errors"},
            "bağlam uyuşmazlığı": {"endpoint_baglam_siniri": 2000},
            "çıktı sınırı": {"endpoint_max_cikti": 10},
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.cfg = base.configuration()
                self.cfg["llm"].pop("tokenizer")
                if name != "politika yok":
                    self.cfg["llm"]["baglam_politikasi"] = {MODEL: policy(**kw)}
                with self.fake_http():
                    with self.assertRaises(ProviderError) as cm:
                        self.provider().run(self.task, self.root)
                self.assertIn("Token/bağlam ön kontrolü geçmedi", str(cm.exception))
                self.assertEqual((self.sent, self.rows()), ([], []))

    def test_both_policies_defined_rejected(self):
        self.cfg["llm"]["baglam_politikasi"] = {MODEL: policy()}       # tokenizer de var
        pol, why = tokencheck.provider_side_policy(self.cfg["llm"], MODEL)
        self.assertIsNone(pol)
        self.assertIn("hem kesin sayım hem", why)

    def test_context_error_is_failure_not_zero_cost_no_retry(self):
        self.use_policy()
        err = HTTPError("https://openrouter.ai", 400, KEY, {}, io.BytesIO(b'{"error":"context_length_exceeded"}'))
        self.addCleanup(err.close)
        with self.fake_http(error=err):
            with self.assertRaises(ProviderError) as cm:
                self.provider().run(self.task, self.root)
            self.assertIn("kırpılmadı", str(cm.exception))
            self.assertNotIn(KEY, str(cm.exception))
            self.task.user = "farklı istek"
            with self.assertRaises(budget.BudgetError):                # belirsiz maliyet alarmı
                self.provider().run(self.task, self.root)
        self.assertEqual(len(self.sent), 1)
        row = self.rows()[0]
        self.assertEqual((row["status"], row["actual_micro_usd"]), ("maliyet_belirsiz", None))
        self.assertFalse(self.task.output_path.exists())

    def test_timeout_and_missing_cost_follow_existing_rules(self):
        self.use_policy()
        with self.fake_http(error=TimeoutError(KEY)):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.rows()[0]["status"], "maliyet_belirsiz")
        self.setUp()
        self.use_policy()
        with self.fake_http(raw=base.response(usage={"prompt_tokens": 20, "completion_tokens": 10})):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual((self.rows()[0]["status"], self.rows()[0]["actual_micro_usd"]), ("maliyet_belirsiz", None))

    def test_wrong_model_in_response_not_published(self):
        self.use_policy()
        with self.fake_http(raw=base.response(model="other/model")):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.rows()[0]["status"], "tamamlandi")             # bilinen maliyet korunur
        self.assertFalse(self.task.output_path.exists())

    def test_repeat_lock_covers_full_body(self):
        self.use_policy()
        with self.fake_http():
            self.provider().run(self.task, self.root)
            data = self.sent[-1][0].data
            marker = self.root / ".openrouter-requests" / (hashlib.sha256(data).hexdigest() + ".request")
            self.assertTrue(marker.is_file())                               # kilit = tam gövde hash'i
            self.task.output_path.unlink()
            with self.assertRaises(ProviderError) as cm:
                self.provider().run(self.task, self.root)
            self.assertIn("daha önce işaretlendi", str(cm.exception))
            self.assertEqual(len(self.sent), 1)
            self.cfg["llm"]["baglam_politikasi"][MODEL]["endpoint"] = "fixture-provider/bf16"
            self.provider().run(self.task, self.root)                     # gövde farklı -> farklı kilit
        self.assertEqual(len(self.sent), 2)
        self.assertNotEqual(self.sent[0][0].data, self.sent[1][0].data)


RAW_SUCCESS = ('{"id": "gen-test-123", "model": "fixture/text-model", "choices": [{"finish_reason": "stop", '
               '"message": {"role": "assistant", "content": "Sahte yanıt"}}], '
               '"usage": {"prompt_tokens": 85, "completion_tokens": 4, "total_tokens": 89, '
               '"cost": 0.00000985}}').encode()


class ResultRecordTest(unittest.TestCase):
    setUp = base.OpenRouterTest.setUp
    provider, rows, fake_http = base.OpenRouterTest.provider, base.OpenRouterTest.rows, base.OpenRouterTest.fake_http
    use_policy = ContextPolicyTest.use_policy

    def records(self):
        return {k: json.loads(v) for k, v in self.conn.execute(
            "SELECT key, value FROM meta WHERE key GLOB 'llm_cagri_sonucu:*'")}

    def all_meta_text(self):
        return " ".join(v for (v,) in self.conn.execute("SELECT value FROM meta"))

    def test_success_fields_raw_cost_separate_from_ledger(self):
        self.use_policy()
        with self.fake_http(raw=RAW_SUCCESS):
            self.provider().run(self.task, self.root)
        rec = self.records()[f"llm_cagri_sonucu:{self.rows()[0]['id']}"]
        self.assertEqual(rec["ham_usage_cost"], "0.00000985")              # hassasiyet korunur
        self.assertEqual(self.rows()[0]["actual_micro_usd"], 10)            # defter: yukarı yuvarlanmış
        self.assertEqual((rec["yanit_model"], rec["finish_reason"]), (MODEL, "stop"))
        self.assertEqual((rec["prompt_tokens"], rec["completion_tokens"], rec["total_tokens"]), (85, 4, 89))
        self.assertEqual(rec["generation_id"], "gen-test-123")
        self.assertEqual(rec["endpoint"], {"istek_kisiti": [SLUG], "durum": "istekte kısıtlandı, yanıttan doğrulanmadı"})
        self.assertEqual(rec["istek_govdesi_sha256"], hashlib.sha256(self.sent[0][0].data).hexdigest())

    def test_no_sensitive_data_stored(self):
        self.use_policy()
        raw = RAW_SUCCESS.replace(b"gen-test-123", KEY.encode())               # anahtar içeren kimlik
        with self.fake_http(raw=raw):
            self.provider().run(self.task, self.root)
        text = self.all_meta_text()
        for secret in (KEY, "Authorization", "Bearer", "Sahte yanıt", "Sabit kurallar", '"messages"'):
            self.assertNotIn(secret, text)
        self.assertIsNone(next(iter(self.records().values()))["generation_id"])

    def test_exact_mode_endpoint_not_constrained(self):
        with self.fake_http(raw=RAW_SUCCESS):
            self.provider().run(self.task, self.root)
        rec = next(iter(self.records().values()))
        self.assertIsNone(rec["endpoint"]["istek_kisiti"])
        self.assertIn("yanıttan doğrulanmadı", rec["endpoint"]["durum"])

    def test_missing_cost_recorded_null_and_behavior_unchanged(self):
        self.use_policy()
        with self.fake_http(raw=base.response(usage={"prompt_tokens": 20, "completion_tokens": 10})):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        rec = next(iter(self.records().values()))
        self.assertIsNone(rec["ham_usage_cost"])                             # tahminle doldurulmaz
        self.assertEqual((self.rows()[0]["status"], self.rows()[0]["actual_micro_usd"]), ("maliyet_belirsiz", None))
        self.task.user = "farklı"
        with self.fake_http():
            with self.assertRaises(budget.BudgetError):                       # blokaj aynen
                self.provider().run(self.task, self.root)

    def test_http_error_and_timeout_store_no_result(self):
        self.use_policy()
        with self.fake_http(error=TimeoutError(KEY)):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        self.assertEqual(self.records(), {})
        self.assertEqual(self.rows()[0]["status"], "maliyet_belirsiz")
        self.assertTrue(any((self.root / ".openrouter-requests").iterdir()))   # kilit duruyor

    def test_content_failure_still_records_known_result(self):
        self.use_policy()
        with self.fake_http(raw=RAW_SUCCESS.replace(b'"stop"', b'"length"')):
            with self.assertRaises(ProviderError):
                self.provider().run(self.task, self.root)
        rec = next(iter(self.records().values()))
        self.assertEqual((rec["finish_reason"], rec["ham_usage_cost"]), ("length", "0.00000985"))
        self.assertFalse(self.task.output_path.exists())


if __name__ == "__main__":
    unittest.main()
