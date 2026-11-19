"""docs/deneme_kapsamli_sentez.py — sahte HTTP, sahte anahtar, geçici kök; gerçek ağ/API yok."""
import hashlib
import importlib.util
import io
import json
import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("deneme_kapsamli", ROOT / "docs" / "deneme_kapsamli_sentez.py")
dk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dk)

KEY = "sahte-anahtar-gercek-degil"
BICIM = ("Türkçe 200–300 kelime. Soruyu doğrudan yanıtla; kısa paragraflar kullan. Genel beş bölümlü rapor "
         "oluşturma. Yalnız verilen sayfalara dayan ve konum atıflarını koru.")
GOOD = ("## Giriş ve kapsam\nSınırlı alıntı.\n\n## Bulgular\nA24'ün aktardığına göre (Imhoff ve White, 2011) "
        "kullanım kolaylığı öne çıkar [A24, s. 4].\n\n## Kanıt sınırları\nYalnız PDF s. 4–6.\n\n## Kaynakça\nPasslick.\n")


class DenemeKapsamliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "kok"
        (self.root / "paket" / "metin").mkdir(parents=True)
        (self.root / "paket" / "metin" / "A24.txt").write_bytes(
            "# A24 | alıntı\n=== [PDF sayfa 4] ===\nImhoff\n=== [PDF sayfa 5] ===\nLennerholt\n"
            "=== [PDF sayfa 6] ===\nHalper\n".encode("utf-8"))
        (self.root / "paket" / "kaynaklar.json").write_text(json.dumps({
            "soru": "Hangi zorluklar aktarılıyor?", "yanit_bicimi": BICIM,
            "kaynaklar": [{"aday_no": "A24", "durum": "kullanildi", "erisim_duzeyi": "tam_metin",
                           "metin": "metin/A24.txt", "baslik": "SSBIA", "yil": 2023,
                           "kapsam": {"tur": "alinti", "pdf_sayfalari": [4, 6]}}]}), encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"YBS_OPENROUTER_KEY": KEY}).start()
        patch.object(socket.socket, "connect", side_effect=AssertionError("ağ yasak")).start()
        self.sent, self.content, self.error, self.finish = [], GOOD, None, "stop"
        self.cout = 400

    def fake_open(self, req, timeout):
        self.sent.append(req)
        if self.error:
            raise self.error
        return io.BytesIO(json.dumps({"id": "gen-1", "model": dk.MODEL, "choices": [{"finish_reason": self.finish,
                          "message": {"role": "assistant", "content": self.content}}],
                          "usage": {"prompt_tokens": 3000, "completion_tokens": self.cout, "cost": 0.00049}}).encode())

    def run_main(self, *args, confirm=None):
        out = []
        with patch("urllib.request.OpenerDirector.open", side_effect=self.fake_open):
            code = dk.main(["x", *args], confirm=lambda m: dk.ONAY if confirm is None else confirm,
                           echo=lambda s: out.append(str(s)))
        return code, "\n".join(out)

    def expected(self):
        _, data = dk.request(self.root)
        return hashlib.sha256(data).hexdigest()

    def ledger(self):
        import sqlite3
        c = sqlite3.connect(self.root / "deneme.sqlite3")
        try:
            return [r[0] for r in c.execute("SELECT status FROM llm_calls ORDER BY id")]
        finally:
            c.close()

    def test_plan_has_no_side_effects(self):
        before = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        with patch.dict(os.environ, {"YBS_OPENROUTER_KEY": ""}):
            code, text = self.run_main("plan", str(self.root))
        self.assertEqual(code, 0)
        self.assertEqual(before, sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*")))
        self.assertIn(f"Gövde SHA-256: {self.expected()}", text)
        self.assertIn(f"rezervasyon (mikro-USD): {dk.reservation()}", text)
        self.assertIn(f"gonder \"{self.root}\" <yeni_cikti_adi> {self.expected()}", text)
        self.assertEqual(self.sent, [])

    def test_body_contains_scope_and_policy(self):
        _, data = dk.request(self.root)
        body = json.loads(data)
        self.assertEqual(body["max_tokens"], 1200)
        self.assertEqual(body["provider"]["only"], ["deepinfra/fp8"])
        user = body["messages"][1]["content"]
        self.assertIn("Araştırma sorusu: Hangi zorluklar aktarılıyor?", user)
        self.assertIn("PDF sayfa 4-6", user)
        self.assertIn("YANIT BİÇİMİ", user)
        self.assertIn(BICIM, user)
        self.assertNotIn(KEY, data.decode())

    def test_success_records_cost_result_and_citation(self):
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.ledger(), ["tamamlandi"])
        rap = json.loads((self.root / "sentez_calismalari" / "d1" / "rapor.json").read_text(encoding="utf-8"))
        self.assertEqual(rap["defter"][0]["actual_micro_usd"], 490)
        self.assertEqual(rap["sonuc_kaydi"][0]["ham_usage_cost"], "0.00049")
        self.assertEqual(rap["sonuc_kaydi"][0]["endpoint"]["istek_kisiti"], ["deepinfra/fp8"])
        self.assertTrue(rap["atif_denetimi"]["gecti"])
        self.assertNotIn(KEY, json.dumps(rap))

    def test_same_request_other_name_blocked_by_existing_lock(self):
        self.run_main("gonder", str(self.root), "d1", self.expected())
        code, text = self.run_main("gonder", str(self.root), "d2", self.expected())
        self.assertEqual(code, 1)
        self.assertIn("daha önce işaretlendi", text)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.ledger(), ["tamamlandi"])
        markers = list((self.root / ".openrouter-requests").iterdir())
        self.assertEqual([m.name for m in markers], [self.expected() + ".request"])

    def test_wrong_hash_stops_before_db_and_key(self):
        with patch.dict(os.environ, {"YBS_OPENROUTER_KEY": ""}):
            code, text = self.run_main("gonder", str(self.root), "d1", "0" * 64)
        self.assertEqual(code, 3)
        self.assertFalse((self.root / "deneme.sqlite3").exists())
        self.assertEqual(self.sent, [])

    def test_citation_out_of_scope_is_draft_cost_kept(self):
        self.content = GOOD.replace("[A24, s. 4]", "[A24, s. 9]")
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        rap = json.loads((self.root / "sentez_calismalari" / "d1" / "rapor.json").read_text(encoding="utf-8"))
        self.assertEqual(rap["cikti_durumu"], "INCELEME_GEREKEN_TASLAK")
        self.assertEqual(rap["defter"][0]["status"], "tamamlandi")

    def test_timeout_uncertain_then_blocked(self):
        self.error = TimeoutError()
        self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(self.ledger(), ["maliyet_belirsiz"])
        self.error = None
        (self.root / ".openrouter-requests").rename(self.root / "kilit_test_disi")   # kilit dışı yolu da sına
        code, text = self.run_main("gonder", str(self.root), "d2", self.expected())
        self.assertEqual(len(self.sent), 1)                                          # bütçe blokajı
        self.assertIn("basarisiz", text)

    def test_wrong_confirmation_no_db(self):
        code, _ = self.run_main("gonder", str(self.root), "d1", self.expected(), confirm="evet")
        self.assertEqual(code, 2)
        self.assertFalse((self.root / "deneme.sqlite3").exists())
        self.assertEqual(self.sent, [])

    def test_provider_rejection_kept_as_review_draft(self):
        self.cout, self.content = 5000, "REDMETNI max_tokens aşımı"        # max_tokens 1200 aşılır
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        out = self.root / "sentez_calismalari" / "d1"
        self.assertFalse((out / "sentez.md").exists())
        self.assertTrue((out / ("sentez" + dk.REJECTED_SUFFIX)).is_file())
        rap = json.loads((out / "rapor.json").read_text(encoding="utf-8"))
        self.assertEqual(rap["cikti_durumu"], "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR")
        self.assertEqual(rap["saglayici_red_taslagi"], "sentez" + dk.REJECTED_SUFFIX)
        self.assertIsNone(rap["kesik_taslak"])
        self.assertIsNone(rap["atif_denetimi"])
        self.assertEqual(rap["sonuc_kaydi"][0]["dogrulama_hatalari"], ["cikti_token_ust_siniri_asildi"])
        self.assertNotIn("REDMETNI", text)

    def test_length_keeps_marked_draft_not_synthesis(self):
        self.finish, self.content = "length", "KESIKMETIN-ICERIGI yarım kalan cümle"
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        out = self.root / "sentez_calismalari" / "d1"
        self.assertFalse((out / "sentez.md").exists())                              # sentez kabul edilmez
        draft = out / "sentez.KESIK_INCELEME_GEREKIR.md"
        body = draft.read_text(encoding="utf-8")
        self.assertTrue(body.startswith("<!-- KESİK — İNCELEME GEREKİR"))
        self.assertIn("KESIKMETIN-ICERIGI", body)
        rap = json.loads((out / "rapor.json").read_text(encoding="utf-8"))
        self.assertEqual(rap["cikti_durumu"], "KESIK_TASLAK_INCELEME_GEREKIR")
        self.assertIsNone(rap["atif_denetimi"])
        self.assertEqual(rap["defter"][0]["status"], "tamamlandi")                  # maliyet kaydı ayrı
        self.assertEqual(rap["sonuc_kaydi"][0]["finish_reason"], "length")
        self.assertNotIn("KESIKMETIN", json.dumps(rap, ensure_ascii=False))          # metin rapor/meta'da yok
        self.assertNotIn("KESIKMETIN", text)                                          # konsolda yok
        import sqlite3
        c = sqlite3.connect(self.root / "deneme.sqlite3")
        self.assertNotIn("KESIKMETIN", " ".join(c.iterdump()))
        c.close()
        code, text = self.run_main("gonder", str(self.root), "d2", self.expected())   # kilit: tekrar yok
        self.assertIn("daha önce işaretlendi", text)
        self.assertEqual(len(self.sent), 1)


if __name__ == "__main__":
    unittest.main()
