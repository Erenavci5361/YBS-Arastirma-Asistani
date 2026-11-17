"""onay.json sözleşmesi — yalnız sentetik geçici koşu klasörleri; gerçek koşuya dokunulmaz."""
import json
import tempfile
import unittest
from pathlib import Path

from ybs_asistan.approval import ApprovalError, load_approval

PILOT = {"surum": 1, "kararlar": [
    {"aday_no": "A24", "durum": "kullanildi"},
    {"aday_no": "A63", "durum": "kullanildi_dusuk_guven"},
    {"aday_no": "A25", "durum": "kullanildi_yalniz_baglam"},
    {"aday_no": "A81", "durum": "cikarildi"}]}


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        ids = ["A01", "A24", "A25", "A63", "A81"]
        (self.run / "adaylar.json").write_text(json.dumps([{"aday_no": i} for i in ids]), encoding="utf-8")
        (self.run / "onay.md").write_text("A01'i de onaylıyorum.", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, data):
        text = data if isinstance(data, str) else json.dumps(data)
        (self.run / "onay.json").write_text(text, encoding="utf-8")

    def bad(self, data, fragment):
        self.put(data)
        with self.assertRaises(ApprovalError) as cm:
            load_approval(self.run)
        self.assertIn(fragment, str(cm.exception))

    def test_pilot_example_valid(self):
        self.put(PILOT)
        ap = load_approval(self.run)
        self.assertEqual(ap.approved, {"A24": "kullanildi", "A63": "kullanildi_dusuk_guven",
                                       "A25": "kullanildi_yalniz_baglam"})
        self.assertEqual(ap.excluded, ("A81",))
        self.assertFalse(ap.is_approved("A81"))

    def test_unlisted_not_approved_and_onay_md_ignored(self):
        self.put(PILOT)
        ap = load_approval(self.run)
        self.assertFalse(ap.is_approved("A01"))   # onay.md'de geçse de listede yok
        self.assertNotIn("A01", ap.decisions)

    def test_unknown_version(self):
        self.bad({**PILOT, "surum": 2}, "sürüm")
        self.bad({**PILOT, "surum": True}, "sürüm")
        self.bad({"kararlar": PILOT["kararlar"]}, "sürüm")

    def test_unknown_state(self):
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A24", "durum": "onaylandi"}]}, "bilinmeyen durum")

    def test_duplicate_id(self):
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A24", "durum": "kullanildi"},
                                           {"aday_no": "A24", "durum": "cikarildi"}]}, "Yinelenen")

    def test_id_not_in_candidates(self):
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A99", "durum": "kullanildi"}]}, "adaylar.json içinde yok")

    def test_broken_structure(self):
        self.bad("{bozuk", "okunamadı")
        self.bad([], "kökü nesne")
        self.bad({"surum": 1, "kararlar": []}, "boş olmayan")
        self.bad({"surum": 1, "kararlar": ["A24"]}, "nesne olmalı")
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A24"}]}, "alanlar")
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A24", "durum": "kullanildi", "rol": "x"}]}, "alanlar")
        self.bad({**PILOT, "not": "x"}, "bilinmeyen alan")
        self.bad({"surum": 1, "kararlar": [{"aday_no": "X1", "durum": "kullanildi"}]}, "geçersiz kaynak kimliği")
        self.bad({"surum": 1, "kararlar": [{"aday_no": "A81", "durum": "cikarildi"}]}, "dahil durumlu")

    def test_missing_files(self):
        with self.assertRaises(ApprovalError) as cm:
            load_approval(self.run)
        self.assertIn("onay.json yok", str(cm.exception))
        self.put(PILOT)
        (self.run / "adaylar.json").unlink()
        with self.assertRaises(ApprovalError) as cm:
            load_approval(self.run)
        self.assertIn("adaylar.json yok", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
