"""Konu dönemleri kalıcı veri katmanı — geçici klasörde, ağ yok."""
import hashlib
import json
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path

from ybs_panel.planstore import PlanStore, StoreError, validate_topic

ROOT = Path(__file__).resolve().parents[1]
AREAS = ["İş zekâsı ve analitik", "Sürdürülebilirlik ve bilgi sistemleri", "Endüstri 5.0 — yapay zekâ ve YBS perspektifi"]
FORM = {"baslik": "Yeşil bilgi sistemleri ve çevresel performans", "arastirma_sorusu": "Yeşil BS uygulamaları çevresel performansı nasıl etkiler?",
        "alan": "Sürdürülebilirlik ve bilgi sistemleri", "anahtar_tr": "yeşil bilgi sistemleri, çevresel performans",
        "anahtar_en": "green IS\nenvironmental performance", "dahil": "Hakemli ampirik çalışmalar", "haric": "Salt mühendislik çalışmaları\nBlog",
        "ybs_katkisi": ""}


class PlanStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plans = Path(self.tmp.name) / "plans"
        self.plans.mkdir()
        shutil.copy(ROOT / "plans" / "plan_15gun.toml", self.plans / "plan_15gun.toml")
        self.src_hash = hashlib.sha256((self.plans / "plan_15gun.toml").read_bytes()).hexdigest()
        self.toml = tomllib.loads((self.plans / "plan_15gun.toml").read_text(encoding="utf-8"))
        self.ps = PlanStore(self.plans)
        self.ps.ensure_initial()

    def tearDown(self):
        self.tmp.cleanup()

    def d01(self):
        return PlanStore(self.plans).get("D01")       # her seferinde diskten yeniden oku (yeniden başlatma benzeri)

    def test_initial_period_preserves_ids_and_content(self):
        d = self.d01()
        src = sorted(self.toml["konu"], key=lambda k: k["sira"])
        self.assertEqual([k["id"] for k in d["konular"]], [k["id"] for k in src])
        for a, b in zip(d["konular"], src):
            for f in ("baslik", "arastirma_sorusu", "alan", "anahtar_tr", "anahtar_en", "dahil", "haric", "ybs_katkisi"):
                self.assertEqual(a[f], b[f], (a["id"], f))
            self.assertEqual(a["durum"], "bekliyor")
        self.assertIsNone(self.ps.ensure_initial())    # ikinci çağrı dokunmaz
        self.assertEqual(hashlib.sha256((self.plans / "plan_15gun.toml").read_bytes()).hexdigest(), self.src_hash)

    def test_add_persists_and_gets_independent_id(self):
        rev = self.d01()["revizyon"]
        k = self.ps.add_topic("D01", FORM, AREAS, rev)
        reloaded = self.d01()
        self.assertEqual(reloaded["konular"][-1]["id"], k["id"])
        self.assertEqual(reloaded["konular"][-1]["anahtar_en"], ["green IS", "environmental performance"])
        self.assertNotRegex(k["id"], r"^K\d\d")         # kimlik sıra numarasından bağımsız
        self.assertEqual(len(reloaded["konular"]), 16)
        self.assertEqual(list(self.plans.joinpath("donemler").glob("*.tmp")), [])   # atomik yazma artık bırakmaz

    def test_reorder_keeps_ids(self):
        before = [k["id"] for k in self.d01()["konular"]]
        self.ps.move_topic("D01", before[2], "yukari", self.d01()["revizyon"])
        after = [k["id"] for k in self.d01()["konular"]]
        self.assertEqual(sorted(after), sorted(before))
        self.assertEqual(after[1], before[2])
        self.assertEqual(after[2], before[1])
        with self.assertRaises(StoreError):
            self.ps.move_topic("D01", after[0], "yukari", self.d01()["revizyon"])   # en üstte

    def test_edit_records_history_and_only_unstarted(self):
        d = self.d01()
        tid = d["konular"][0]["id"]
        old = d["konular"][0]["baslik"]
        form = {**{f: d["konular"][0][f] for f in ("baslik", "arastirma_sorusu", "alan", "anahtar_tr", "anahtar_en", "dahil", "haric", "ybs_katkisi")},
                "baslik": "Yeni başlık denemesi"}
        self.ps.update_topic("D01", tid, form, AREAS, d["revizyon"])
        k = self.d01()["konular"][0]
        self.assertEqual(k["id"], tid)
        self.assertEqual(k["gecmis"][0]["onceki"]["baslik"], old)
        # başlamış konu düzenlenemez
        p = self.plans / "donemler" / "D01.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["konular"][1]["durum"] = "basladi"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(StoreError):
            self.ps.update_topic("D01", data["konular"][1]["id"], form, AREAS, data["revizyon"])
        with self.assertRaises(StoreError):
            self.ps.move_topic("D01", data["konular"][2]["id"], "yukari", data["revizyon"])

    def test_stale_revision_rejected(self):
        rev = self.d01()["revizyon"]
        self.ps.add_topic("D01", FORM, AREAS, rev)
        with self.assertRaises(StoreError) as cm:
            self.ps.add_topic("D01", FORM, AREAS, rev)          # eski revizyon
        self.assertIn("değişti", str(cm.exception))

    def test_validation_messages(self):
        with self.assertRaises(StoreError) as cm:
            validate_topic({**FORM, "baslik": "x", "arastirma_sorusu": "Soru yok", "alan": "Uydurma alan", "dahil": ""}, AREAS)
        self.assertEqual(set(cm.exception.fields), {"baslik", "arastirma_sorusu", "alan", "dahil"})
        with self.assertRaises(StoreError):
            validate_topic({**FORM, "arastirma_sorusu": "Birinci soru mu? İkinci soru mu?"}, AREAS)

    def test_next_period_threshold_and_approval(self):
        st = self.ps.next_period_status()
        self.assertFalse(st["gerekli"])
        p = self.plans / "donemler" / "D01.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        for k in data["konular"][:12]:
            k["durum"] = "tamamlandi"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        st = self.ps.next_period_status()
        self.assertTrue(st["gerekli"])
        self.assertEqual(st["kalan"], 3)
        d2 = self.ps.create_period("Dönem 2")
        self.assertEqual((d2["id"], d2["durum"]), ("D02", "taslak"))
        self.assertTrue(self.ps.next_period_status()["gerekli"])      # taslak yetmez; onay gerekir
        with self.assertRaises(StoreError):
            self.ps.approve("D02", d2["revizyon"], True)               # konusuz dönem onaylanamaz
        self.ps.add_topic("D02", FORM, AREAS, d2["revizyon"])
        with self.assertRaises(StoreError):
            self.ps.approve("D02", self.ps.get("D02")["revizyon"], False)   # onay kutusu şart
        self.ps.approve("D02", self.ps.get("D02")["revizyon"], True)
        self.assertFalse(self.ps.next_period_status()["gerekli"])
        self.assertEqual(self.d01()["konular"][0]["durum"], "tamamlandi")   # eski dönem korunur

    def test_bad_period_id_rejected(self):
        for bad in ("../x", "D1", "D01/../../a", ""):
            with self.assertRaises(StoreError):
                self.ps.get(bad)


class PublishVersionTest(unittest.TestCase):
    def test_next_report_dir_never_overwrites(self):
        from ybs_asistan.cli import next_report_dir
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "2026-11-15" / "konu"
            self.assertEqual(next_report_dir(base), base)
            base.mkdir(parents=True)
            (base / "rapor.md").write_text("v1", encoding="utf-8")
            self.assertEqual(next_report_dir(base), base / "surum-2")
            (base / "surum-2").mkdir()
            (base / "surum-2" / "rapor.md").write_text("v2", encoding="utf-8")
            self.assertEqual(next_report_dir(base), base / "surum-3")


if __name__ == "__main__":
    unittest.main()
