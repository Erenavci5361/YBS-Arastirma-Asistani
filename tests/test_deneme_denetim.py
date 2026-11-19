"""docs/deneme_denetim.py — sahte HTTP, sahte anahtar, geçici kök; gerçek ağ/API/anahtar yok.

Sağlayıcı (OpenRouterProvider), bütçe rezervasyonu ve kalıcı istek kilidi GERÇEK koddur; yalnız HTTP katmanı
(urllib OpenerDirector.open) sahtedir.
"""
import hashlib
import importlib.util
import io
import json
import os
import socket
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("deneme_denetim", ROOT / "docs" / "deneme_denetim.py")
dd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dd)

from ybs_asistan.audit_export import export_audit  # noqa: E402  (dd yüklenince src yolda)

KEY = "sahte-anahtar-gercek-degil"
SENTEZ = ("## Bulgular\nA24'ün aktardığına göre (Imhoff ve White, 2011) kullanım kolaylığı öne çıkar "
          "[A24, s. 4].\n\n## Kanıt sınırları\nYalnız PDF s. 4–6.\n")


def audit_text(pid: str, verdict: str = "duzeltme") -> str:
    return ("## Bulgular tablosu\n| No | İddia (kısa) | Kaynak | Konum | Sonuç | Ciddiyet |\n"
            "|---|---|---|---|---|---|\n| 1 | Kullanım kolaylığı | A24 | s. 4 (PDF sırası) | kismen | onemli |\n"
            "## Şüpheli içerik\nYok.\n## Düzeltme listesi\n1. Atfı düzeltin.\n"
            f"Denetlenen paket: {pid}\nKarar: {verdict}\n")


class DenemeDenetimTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        pk = base / "paket"
        (pk / "metin").mkdir(parents=True)
        (pk / "metin" / "A24.txt").write_bytes(
            "# A24 | alıntı\n=== [PDF sayfa 4] ===\nImhoff\n=== [PDF sayfa 5] ===\nLennerholt\n"
            "=== [PDF sayfa 6] ===\nHalper\n".encode("utf-8"))
        (pk / "kaynaklar.json").write_text(json.dumps({
            "soru": "Hangi zorluklar aktarılıyor?",
            "kaynaklar": [{"aday_no": "A24", "durum": "kullanildi", "erisim_duzeyi": "tam_metin",
                           "metin": "metin/A24.txt", "baslik": "SSBIA", "yil": 2023,
                           "kapsam": {"tur": "alinti", "pdf_sayfalari": [4, 6]}}]}), encoding="utf-8")
        (base / "sentez.md").write_bytes(SENTEZ.encode("utf-8"))
        self.root = export_audit(pk, base / "sentez.md", base / "denetim_paketi").out_dir
        self.pid = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))["paket_kimligi"]
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"YBS_OPENROUTER_KEY": KEY}).start()
        patch.object(socket.socket, "connect", side_effect=AssertionError("ağ yasak")).start()
        self.sent, self.content, self.finish, self.usage_out = [], audit_text(self.pid), "stop", 900

    def fake_open(self, req, timeout):
        self.sent.append(req)
        return io.BytesIO(json.dumps({"id": "gen-1", "model": dd._pilot()[0]["roles"]["auditor"]["model"],
                                      "choices": [{"finish_reason": self.finish,
                                                   "message": {"role": "assistant", "content": self.content}}],
                                      "usage": {"prompt_tokens": 3000, "completion_tokens": self.usage_out,
                                                "cost": 0.00077}}).encode())

    def run_main(self, *args, confirm=None):
        out = []
        with patch("urllib.request.OpenerDirector.open", side_effect=self.fake_open):
            code = dd.main(["x", *args], confirm=lambda m: dd.ONAY if confirm is None else confirm,
                           echo=lambda s: out.append(str(s)))
        return code, "\n".join(out)

    def expected(self):
        *_, data, _b, _m, _c, _x = dd.request(self.root)
        return hashlib.sha256(data).hexdigest()

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))

    def ledger(self):
        c = sqlite3.connect(self.root / dd.DB_NAME)
        try:
            return [r[0] for r in c.execute("SELECT status FROM llm_calls ORDER BY id")]
        finally:
            c.close()

    def rapor(self, name="d1"):
        return json.loads((self.root / dd.OUT_PARENT / name / "rapor.json").read_text(encoding="utf-8"))

    # --- plan ---
    def test_plan_no_side_effects_and_body(self):
        before = self.files()
        with patch.dict(os.environ, {"YBS_OPENROUTER_KEY": ""}):
            code, text = self.run_main("plan", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertEqual(before, self.files())
        self.assertIn(f"Gövde SHA-256 (DATA_NOTICE dahil nihai istek): {self.expected()}", text)
        self.assertIn(f"Paket kimliği: {self.pid}", text)
        self.assertIn("max_tokens: 4000", text)
        self.assertEqual(self.sent, [])
        *_, data, body, _m, _c, _x = dd.request(self.root)
        self.assertEqual(body["messages"][1]["content"], (self.root / "kullanici.md").read_text(encoding="utf-8"))
        self.assertTrue(body["messages"][0]["content"].startswith((self.root / "sistem.md").read_text(encoding="utf-8")))
        self.assertNotIn(KEY, data.decode())

    def test_prompt_tamper_stops_plan_and_send(self):
        with (self.root / "kullanici.md").open("ab") as fh:
            fh.write(b" ")
        code, text = self.run_main("plan", str(self.root))
        self.assertEqual(code, 3)
        self.assertIn("kullanici.md bayt SHA-256 manifestle eşleşmiyor", text)
        code, text = self.run_main("gonder", str(self.root), "d1", "0" * 64)
        self.assertEqual(code, 3)
        self.assertFalse((self.root / dd.DB_NAME).exists())
        self.assertEqual(self.sent, [])

    # --- gonder ---
    def test_valid_duzeltme_report_completes(self):
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.ledger(), ["tamamlandi"])
        r = self.rapor()
        self.assertEqual(r["saglayici"]["durum"], "completed")
        self.assertTrue(r["rapor_dogrulamasi"]["gecti"])
        self.assertTrue(r["rapor_dogrulamasi"]["paket_kimligi_eslesmesi"])
        self.assertEqual(r["icerik_karari"], "duzeltme")
        self.assertEqual(r["denetim_durumu"], "tamamlandi")
        self.assertEqual(r["defter"][0]["actual_micro_usd"], 770)
        out = self.root / dd.OUT_PARENT / "d1"
        self.assertEqual((out / "denetim.md").read_text(encoding="utf-8"), self.content)
        self.assertNotIn(KEY, json.dumps(r))
        self.assertIn("İÇERİK KARARI: duzeltme", text)

    def test_wrong_package_id_kept_as_invalid_draft(self):
        self.content = audit_text("f" * 64)
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        out = self.root / dd.OUT_PARENT / "d1"
        self.assertFalse((out / "denetim.md").exists())
        self.assertEqual((out / ("denetim" + dd.INVALID_SUFFIX)).read_text(encoding="utf-8"), self.content)
        r = self.rapor()
        self.assertEqual(r["saglayici"]["durum"], "completed")          # çağrı başarılı ...
        self.assertFalse(r["rapor_dogrulamasi"]["gecti"])               # ... rapor geçersiz
        self.assertTrue(r["rapor_dogrulamasi"]["check_audit_report_ok"])
        self.assertFalse(r["rapor_dogrulamasi"]["paket_kimligi_eslesmesi"])
        self.assertIsNone(r["icerik_karari"])
        self.assertEqual(r["denetim_durumu"], "GECERSIZ_RAPOR_INCELEME_GEREKIR")
        self.assertEqual(self.ledger(), ["tamamlandi"])                 # maliyet kaydı ayrı

    def test_truncated_response_kept_as_draft(self):
        self.finish, self.content = "length", "KESIKDENETIM yarım kalan tablo"
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        out = self.root / dd.OUT_PARENT / "d1"
        self.assertFalse((out / "denetim.md").exists())
        body = (out / ("denetim" + dd.TRUNCATED_SUFFIX)).read_text(encoding="utf-8")
        self.assertTrue(body.startswith("<!-- KESİK — İNCELEME GEREKİR"))
        r = self.rapor()
        self.assertEqual(r["saglayici"]["durum"], "basarisiz")
        self.assertIsNone(r["rapor_dogrulamasi"])
        self.assertIsNone(r["icerik_karari"])
        self.assertEqual(r["denetim_durumu"], "KESIK_TASLAK_INCELEME_GEREKIR")
        self.assertEqual(self.ledger(), ["tamamlandi"])
        self.assertNotIn("KESIKDENETIM", text)

    def test_provider_rejection_kept_as_review_draft(self):
        self.usage_out = 9000                       # max_tokens 4000 aşılır (DeepSeek senaryosu)
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 1)
        out = self.root / dd.OUT_PARENT / "d1"
        self.assertFalse((out / "denetim.md").exists())
        draft = out / ("denetim" + dd.REJECTED_SUFFIX)
        self.assertTrue(draft.read_text(encoding="utf-8").startswith("<!-- SAĞLAYICI REDDİ"))
        r = self.rapor()
        self.assertEqual(r["saglayici"]["durum"], "basarisiz")
        self.assertEqual(r["denetim_durumu"], "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR")
        self.assertEqual(r["inceleme_taslagi"], draft.name)
        self.assertIsNone(r["rapor_dogrulamasi"])
        self.assertIsNone(r["icerik_karari"])
        self.assertEqual(r["sonuc_kaydi"][0]["dogrulama_hatalari"], ["cikti_token_ust_siniri_asildi"])
        self.assertEqual(r["sonuc_kaydi"][0]["inceleme_taslagi"], draft.name)
        self.assertNotIn("Bulgular tablosu", text)                 # taslak metni konsola basılmaz

    def test_wrong_body_hash_stops_before_db_and_key(self):
        with patch.dict(os.environ, {"YBS_OPENROUTER_KEY": ""}):
            code, text = self.run_main("gonder", str(self.root), "d1", "0" * 64)
        self.assertEqual(code, 3)
        self.assertIn("gövde hash'i beklenenle eşleşmiyor", text)
        self.assertFalse((self.root / dd.DB_NAME).exists())
        self.assertFalse((self.root / dd.OUT_PARENT).exists())
        self.assertEqual(self.sent, [])

    def test_no_confirmation_no_db(self):
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected(), confirm="evet")
        self.assertEqual(code, 2)
        self.assertFalse((self.root / dd.DB_NAME).exists())
        self.assertFalse((self.root / ".openrouter-requests").exists())
        self.assertEqual(self.sent, [])

    def test_same_request_blocked_and_output_not_overwritten(self):
        self.run_main("gonder", str(self.root), "d1", self.expected())
        first = (self.root / dd.OUT_PARENT / "d1" / "denetim.md").read_bytes()
        code, text = self.run_main("gonder", str(self.root), "d2", self.expected())
        self.assertEqual(code, 1)
        self.assertIn("daha önce işaretlendi", text)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.ledger(), ["tamamlandi"])
        self.assertEqual(self.rapor("d2")["denetim_durumu"], "cikti_yok")
        code, text = self.run_main("gonder", str(self.root), "d1", self.expected())
        self.assertEqual(code, 2)
        self.assertIn("üzerine yazılmaz", text)
        self.assertEqual((self.root / dd.OUT_PARENT / "d1" / "denetim.md").read_bytes(), first)
        self.assertEqual(len(self.sent), 1)


if __name__ == "__main__":
    unittest.main()
