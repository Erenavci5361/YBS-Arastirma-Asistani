"""isci --plan (Faz 1): salt okunur iş kararı — geçici YBS_HOME; ağ/API yok, hiçbir dosya yazılmaz."""
import hashlib
import io
import json
import re
import os
import shutil
import sqlite3
import tempfile
import threading
import tomllib
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from ybs_asistan import cli, db, isci, konu_secimi as ks
from ybs_asistan.config import load_settings
from ybs_asistan.stages import Stage

ROOT = Path(__file__).resolve().parents[1]
TARIH = "2026-12-09"
KONU = {"id": "K12-veri-okuryazarligi", "baslik": "İş zekâsı kullanımında veri okuryazarlığı",
        "arastirma_sorusu": "Veri okuryazarlığı iş zekâsı kullanımıyla nasıl ilişkilidir?", "alan": "Test",
        "anahtar_tr": ["veri okuryazarlığı", "iş zekâsı"], "anahtar_en": ["data literacy", "business intelligence"],
        "dahil": ["hakemli ampirik çalışma"], "haric": [], "durum": "bekliyor"}


class IsciPlanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        prof = self.home / "config" / "research_profile.toml"
        prof.write_text(re.sub(r"(?m)^uretim_baslangic_gunu.*$", "", prof.read_text(encoding="utf-8")
                              .split("[konu_secimi]")[0]), encoding="utf-8")  # gerçek üretim başlangıç günü testlere girmez
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    # --- yardımcılar
    def plan_donemi(self, konular=(KONU,)):
        d = self.home / "plans" / "donemler"
        d.mkdir(parents=True, exist_ok=True)
        (d / "D01.json").write_text(json.dumps({"id": "D01", "durum": "taslak", "revizyon": 1,
                                                "konular": list(konular)}, ensure_ascii=False), encoding="utf-8")

    def belirle(self, **kw):
        argv = ["belirle", "--tarih", TARIH, "--konu-id", KONU["id"], "--gerekce", "test kararı"]
        for k, v in kw.items():
            argv += [f"--{k}", v]
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(ks.main(argv), 0, buf.getvalue())

    def ac(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", TARIH]), 0, buf.getvalue())
        return json.loads((self.home / "plans" / "konu_secimleri" / f"{TARIH}.json")
                          .read_text(encoding="utf-8"))["kosu"]["run_id"]

    def elle_kosu(self, baslik):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", baslik, "--date", TARIH]), 0, buf.getvalue())

    def sql(self, q, *a):
        c = sqlite3.connect(self.home / "state" / "ybs.sqlite3")
        try:
            c.execute(q, a)
            c.commit()
        finally:
            c.close()

    def agac(self):
        # SQLite, WAL kipindeki DB'yi mode=ro açarken kendi geçici yan dosyalarını (-shm/-wal) oluşturabilir;
        # bunlar veri değildir. Ana DB dosyasının SHA-256'sı ve diğer tüm dosyalar birebir karşılaştırılır.
        return {str(p.relative_to(self.home)): (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "d")
                for p in sorted(self.home.rglob("*")) if not p.name.endswith(("-shm", "-wal"))}

    def plan(self, tarih=TARIH, simdi=None):
        """Kararı al ve ağacın değişmediğini doğrula."""
        once = self.agac()
        sonuc = isci.planla(load_settings(), tarih, simdi)
        self.assertEqual(self.agac(), once, "isci --plan dosya ağacını değiştirdi")
        return sonuc

    # --- kararlar
    def test_bos_proje_uygun_konu_yok_ve_db_olusmaz(self):
        s = self.plan()
        self.assertEqual(s["karar"], "uygun_konu_yok")
        self.assertFalse(s["is_var"])
        self.assertFalse((self.home / "state").exists())

    def test_uygun_aday_secim_gerekli(self):
        self.plan_donemi()
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("secim_gerekli", True, False))
        self.assertEqual(s["onerilen_konu"]["konu_id"], KONU["id"])
        self.assertFalse((self.home / "plans" / "konu_secimleri").exists())

    def test_kullanici_kilidi_acilis_onayi_bekliyor(self):
        self.plan_donemi()
        self.belirle()
        ham = (self.home / "plans" / "konu_secimleri" / f"{TARIH}.json").read_bytes()
        s = self.plan()
        self.assertEqual(s["karar"], "acilis_onayi_bekliyor")
        self.assertTrue(s["is_var"] and s["insan_gerekli"])
        self.assertTrue(s["secim"]["kullanici_kilidi"])
        self.assertEqual(s["secim"]["sha256"], hashlib.sha256(ham).hexdigest())
        self.assertEqual(s["secim"]["baslik"], KONU["baslik"])

    def test_bagli_kosu_planned_kosu_suruyor(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        s = self.plan()
        self.assertEqual(s["karar"], "kosu_suruyor")
        self.assertEqual((s["kosu"]["run_id"], s["kosu"]["stage"]), (rid, "planned"))
        self.assertEqual(s["secim"]["bagli_kosu"], rid)

    def test_bagli_kosu_eleme_kapisinda_insan_incelemesinde(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("UPDATE runs SET stage=?, status='waiting_human' WHERE id=?", Stage.SCREENED.value, rid)
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("insan_incelemesinde", False, True))

    def test_bagli_kosu_failed(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("UPDATE runs SET status='failed' WHERE id=?", rid)
        self.assertEqual(self.plan()["karar"], "kosu_hatali")

    def test_elle_acilmis_kosu_devralinmaz(self):
        self.plan_donemi()
        self.elle_kosu("Elle açılmış başka bir konu")
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"]), ("elle_acilmis_kosu", False))
        self.assertEqual(len(s["diger_kosular"]), 1)

    def test_secim_ve_farkli_konulu_kosu_cakisma(self):
        self.plan_donemi()
        self.belirle()
        self.elle_kosu("Tamamen farklı bir konu")
        s = self.plan()
        self.assertEqual((s["karar"], s["insan_gerekli"]), ("cakisma", True))

    def test_bagli_kosu_db_de_yok_cakisma(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("DELETE FROM stage_log WHERE run_id=?", rid)
        self.sql("DELETE FROM runs WHERE id=?", rid)
        self.assertEqual(self.plan()["karar"], "cakisma")

    def test_bozuk_kayit_okuma_hatasi_is_yok_sayilmaz(self):
        self.plan_donemi()
        d = self.home / "plans" / "konu_secimleri"
        d.mkdir(parents=True)
        (d / f"{TARIH}.json").write_text("{bozuk", encoding="utf-8")
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("okuma_hatasi", False, True))

    def test_bozuk_plan_donemi_okuma_hatasi(self):
        self.plan_donemi()
        (self.home / "plans" / "donemler" / "D02.json").write_text("{bozuk", encoding="utf-8")
        s = self.plan()
        self.assertEqual((s["karar"], s["insan_gerekli"]), ("okuma_hatasi", True))

    def test_tarihi_uyusmayan_kayit_okuma_hatasi(self):
        self.plan_donemi()
        self.belirle()
        p = self.home / "plans" / "konu_secimleri" / f"{TARIH}.json"
        k = json.loads(p.read_text(encoding="utf-8"))
        k["tarih"] = "2026-12-10"
        p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    # --- Codex Faz 1 incelemesi regresyonları
    def test_eleme_oncesi_beklenmeyen_status_tutarsiz(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        for status in ("waiting_human", "garip"):
            self.sql("UPDATE runs SET status=? WHERE id=?", status, rid)
            s = self.plan()
            self.assertEqual((s["karar"], s["is_var"]), ("okuma_hatasi", False), status)

    def test_taninmayan_stage_okuma_hatasi(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("UPDATE runs SET stage='bilinmeyen' WHERE id=?", rid)
        self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    def test_wiki_ingested_done_tamamlandi(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("UPDATE runs SET stage=?, status='done' WHERE id=?", Stage.WIKI_INGESTED.value, rid)
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("tamamlandi", False, False))

    def test_bagli_kosu_yaninda_ayni_baslik_farkli_slug_cakisma(self):
        self.plan_donemi()
        self.belirle()
        self.ac()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", KONU["baslik"], "--slug", "baska-slug",
                                       "--date", TARIH]), 0, buf.getvalue())
        s = self.plan()
        self.assertEqual((s["karar"], len(s["diger_kosular"])), ("cakisma", 1))

    def test_set_title_sonrasi_sahte_cakisma_yok(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["set-title", str(rid), "--title", "Düzeltilmiş başlık",
                                       "--reason", "yazım düzeltmesi"]), 0, buf.getvalue())
        self.assertEqual(self.plan()["karar"], "kosu_suruyor")

    def _kayit_degistir(self, **alanlar):
        p = self.home / "plans" / "konu_secimleri" / f"{TARIH}.json"
        k = json.loads(p.read_text(encoding="utf-8"))
        for anahtar, deger in alanlar.items():
            if anahtar == "soru":
                k["secim"]["arastirma_sorusu"] = deger
            else:
                k[anahtar] = deger
        p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")

    def test_beklenmeyen_tipler_okuma_hatasi(self):
        self.plan_donemi()
        (self.home / "plans" / "konu_secimleri").mkdir(parents=True)
        for alanlar in ({"kosu": "x"}, {"kosu": {"run_id": "1"}}, {"soru": 42}):
            with self.subTest(alanlar=alanlar):
                for f in (self.home / "plans" / "konu_secimleri").glob(f"{TARIH}.*"):
                    f.unlink()          # her alt test temiz, geçerli kayıttan başlar
                self.belirle()
                self._kayit_degistir(**alanlar)
                self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    def test_plan_donemi_liste_okuma_hatasi(self):
        d = self.home / "plans" / "donemler"
        d.mkdir(parents=True)
        (d / "D01.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    def test_db_yazildi_bag_yazilmadi_acilis_yarim_kaldi(self):
        self.plan_donemi()
        self.belirle()
        buf = io.StringIO()
        with mock.patch.object(ks, "_yaz", side_effect=OSError("disk dolu")), redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", TARIH]), 1, buf.getvalue())
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("acilis_yarim_kaldi", False, True))

    # --- Codex Faz 1 ikinci tur regresyonları
    def _yarim_ac(self):
        buf = io.StringIO()
        with mock.patch.object(ks, "_yaz", side_effect=OSError("disk dolu")), redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", TARIH]), 1, buf.getvalue())

    def test_yarim_acilis_sonra_secim_degisti_cakisma(self):
        self.plan_donemi()
        self.belirle()
        self._yarim_ac()
        # belirle açık koşuda reddedilir; kaydın baytları başka yoldan değişmiş olsun (SHA farklı)
        self._kayit_degistir(soru="Değiştirilmiş araştırma sorusu?")
        self.assertEqual(self.plan()["karar"], "cakisma")

    def test_yarim_acilis_yaninda_ikinci_kosu_cakisma(self):
        self.plan_donemi()
        self.belirle()
        self._yarim_ac()
        self.elle_kosu("Tamamen farklı bir konu")
        self.assertEqual(self.plan()["karar"], "cakisma")

    def test_gecersiz_utf8_kosu_toml_json_uretir(self):
        self.plan_donemi()
        self.belirle()
        self._yarim_ac()
        [toml] = (self.home / "work").rglob("kosu.toml")
        toml.write_bytes(bytes([0xFF, 0xFE]) + b" bozuk")
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"]), ("cakisma", False))

    def test_failed_ve_taninmayan_stage_okuma_hatasi(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        self.sql("UPDATE runs SET stage='bilinmeyen', status='failed' WHERE id=?", rid)
        self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    def test_motorun_uretmedigi_ciftler_is_var_degil(self):
        self.plan_donemi()
        self.belirle()
        rid = self.ac()
        for stage, status in (("searched", "pending"), (None, "running"), ("planned", "pending")):
            with self.subTest(stage=stage, status=status):
                self.sql("UPDATE runs SET stage=?, status=? WHERE id=?", stage, status, rid)
                s = self.plan()
                self.assertEqual((s["karar"], s["is_var"]), ("okuma_hatasi", False))

    def test_bos_baslik_ve_bool_run_id_okuma_hatasi(self):
        self.plan_donemi()
        (self.home / "plans" / "konu_secimleri").mkdir(parents=True)
        for alanlar in ({"bos_baslik": True}, {"kosu": {"run_id": True, "work_dir": "work/x"}}):
            with self.subTest(alanlar=alanlar):
                for f in (self.home / "plans" / "konu_secimleri").glob(f"{TARIH}.*"):
                    f.unlink()
                self.belirle()
                p = self.home / "plans" / "konu_secimleri" / f"{TARIH}.json"
                k = json.loads(p.read_text(encoding="utf-8"))
                if "bos_baslik" in alanlar:
                    k["secim"]["baslik"] = "   "
                else:
                    k["kosu"] = alanlar["kosu"]
                p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
                self.assertEqual(self.plan()["karar"], "okuma_hatasi")

    # --- Codex Faz 1 üçüncü tur regresyonları
    def test_konu_satiri_eksik_kosu_gorunur(self):
        self.plan_donemi()
        self.belirle()
        self.elle_kosu("Elle açılmış konu")
        c = sqlite3.connect(self.home / "state" / "ybs.sqlite3")
        try:
            c.execute("PRAGMA foreign_keys=OFF")
            c.execute("DELETE FROM topics WHERE title=?", ("Elle açılmış konu",))
            c.commit()
        finally:
            c.close()
        s = self.plan()
        self.assertEqual((s["karar"], len(s["diger_kosular"])), ("cakisma", 1))

    def test_yolda_diyez_db_yazilmaz(self):
        hedef = Path(self.tmp.name) / "YBS#1"
        shutil.copytree(self.home / "config", hedef / "config")
        os.environ["YBS_HOME"] = str(hedef)
        self.home = hedef
        self.plan_donemi()
        self.elle_kosu("Elle açılmış konu")
        once = self.agac()
        kardes = sorted(p.name for p in Path(self.tmp.name).iterdir())
        s = isci.planla(load_settings(), TARIH)
        self.assertEqual(s["karar"], "elle_acilmis_kosu")
        self.assertEqual(self.agac(), once)
        self.assertEqual(sorted(p.name for p in Path(self.tmp.name).iterdir()), kardes)

    def test_yolda_diyez_baglam_db_okumasi_da_yazmaz(self):
        # DB var, hedef tarihte seçim/koşu yok -> planla, konu_secimi.baglam_kur/db_oku yolundan geçer
        hedef = Path(self.tmp.name) / "YBS#2"
        shutil.copytree(self.home / "config", hedef / "config")
        os.environ["YBS_HOME"] = str(hedef)
        self.home = hedef
        self.plan_donemi()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", "Başka gün", "--date", "2026-12-01"]), 0)
        once = self.agac()
        kardes = sorted(p.name for p in Path(self.tmp.name).iterdir())
        s = isci.planla(load_settings(), TARIH)
        self.assertEqual(s["karar"], "secim_gerekli")
        self.assertEqual(self.agac(), once)
        self.assertEqual(sorted(p.name for p in Path(self.tmp.name).iterdir()), kardes)

    def test_istanbul_gece_yarisi(self):
        # 20:59 UTC = 23:59 İstanbul (11 Ara) -> hedef 12 Ara; 21:00 UTC = 00:00 İstanbul (12 Ara) -> hedef 13 Ara
        s = load_settings()
        self.assertEqual(isci.planla(s, None, datetime(2026, 12, 11, 20, 59, tzinfo=timezone.utc))["hedef_tarih"],
                         "2026-12-12")
        self.assertEqual(isci.planla(s, None, datetime(2026, 12, 11, 21, 0, tzinfo=timezone.utc))["hedef_tarih"],
                         "2026-12-13")

    def test_gecersiz_tarih(self):
        self.assertEqual(self.plan("2026-13-40")["karar"], "okuma_hatasi")

    # --- CLI
    def test_cli_json_cikti_ve_kod(self):
        self.plan_donemi()
        buf = io.StringIO()
        with redirect_stdout(buf):
            kod = cli.main(["isci", "--plan", "--tarih", TARIH])
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(buf.getvalue())["karar"], "secim_gerekli")

    def test_cli_kipsiz_reddedilir(self):
        with self.assertRaises(SystemExit), redirect_stdout(io.StringIO()), \
                mock.patch("sys.stderr", io.StringIO()):
            cli.main(["isci"])


def _yalniz_kendi_testleri(cls):
    """Yardımcıları IsciPlanTest'ten alır; kalıtılan Faz 1 testleri bu sınıfta ikinci kez koşmaz."""
    for ad in [a for a in dir(cls) if a.startswith("test_")]:
        if ad not in vars(cls):
            setattr(cls, ad, None)
    return cls


@_yalniz_kendi_testleri
class IsciOnayTest(IsciPlanTest):
    """Faz 2: --sec ve --onayla (kullanıcı onayıyla koşu açılışı, işçi yetkisi)."""

    def kayit_p(self):
        return self.home / "plans" / "konu_secimleri" / f"{TARIH}.json"

    def kimlik(self):
        s = self.plan()
        return s["secim"]["revizyon"], s["secim"]["sha256"]

    def onayla(self, rev, sha):
        return isci.onayla(load_settings(), TARIH, rev, sha)

    def loglar(self):
        c = sqlite3.connect(self.home / "state" / "ybs.sqlite3")
        try:
            return c.execute("SELECT run_id FROM stage_log WHERE event='worker_authorized'").fetchall()
        finally:
            c.close()

    def runs(self):
        p = self.home / "state" / "ybs.sqlite3"
        if not p.exists():
            return []
        c = sqlite3.connect(p)
        try:
            return c.execute("SELECT id FROM runs WHERE run_date=?", (TARIH,)).fetchall()
        finally:
            c.close()

    def test_sec_kayit_olusturur_kosu_acmaz_ve_idempotent(self):
        self.plan_donemi()
        r = isci.sec(load_settings(), TARIH)
        self.assertEqual((r["sonuc"], r["plan"]["karar"]), ("secildi", "acilis_onayi_bekliyor"))
        self.assertEqual(self.runs(), [])
        once = self.kayit_p().read_bytes()
        r2 = isci.sec(load_settings(), TARIH)
        self.assertEqual(r2["sonuc"], "zaten_vardi")
        self.assertEqual(self.kayit_p().read_bytes(), once)

    def test_sec_uygun_konu_yoksa_hata_kayit_yok(self):
        r = isci.sec(load_settings(), TARIH)
        self.assertEqual((r["sonuc"], r["plan"]["karar"]), ("hata", "uygun_konu_yok"))
        self.assertFalse(self.kayit_p().exists())

    def test_onayla_kosu_acar_yetki_yazar(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        k = json.loads(self.kayit_p().read_text(encoding="utf-8"))
        self.assertEqual(k["kosu"]["run_id"], r["run_id"])
        self.assertEqual(k["kosu"]["isci_onayi"]["secim_sha256"], sha)
        self.assertEqual(k["kosu"]["isci_onayi"]["kapsam"], "eleme_kapisina_kadar")
        self.assertEqual(self.loglar(), [(r["run_id"],)])
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["isci_yetkisi"]), ("kosu_suruyor", True, True))

    def test_cift_tiklama_ayni_kosu_tek_log(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        r1, r2 = self.onayla(rev, sha), self.onayla(rev, sha)
        self.assertEqual((r1["sonuc"], r2["sonuc"]), ("acildi", "zaten_acik"))
        self.assertEqual(r1["run_id"], r2["run_id"])
        self.assertEqual(len(self.runs()), 1)
        self.assertEqual(len(self.loglar()), 1)

    def test_eszamanli_onay_tek_kosu(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        sonuclar, engel = [], threading.Barrier(4)

        def calis():
            engel.wait()
            sonuclar.append(self.onayla(rev, sha)["sonuc"])
        th = [threading.Thread(target=calis) for _ in range(4)]
        [x.start() for x in th]
        [x.join() for x in th]
        self.assertEqual(sorted(sonuclar), ["acildi", "zaten_acik", "zaten_acik", "zaten_acik"])
        self.assertEqual(len(self.runs()), 1)
        self.assertEqual(len(self.loglar()), 1)

    def test_eski_onay_reddedilir_hicbir_sey_yazilmaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        self.belirle(soru="Gösterildikten sonra değişen soru?")
        once = self.agac()
        for r in (self.onayla(rev, sha), self.onayla(rev + 1, sha), self.onayla(rev, "0" * 64)):
            self.assertEqual(r["sonuc"], "eski_onay", r)
        self.assertEqual(self.agac(), once)
        self.assertEqual(self.runs(), [])

    def test_elle_secimden_acilan_kosuya_yetki_verilmez(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        self.ac()                                  # new-run --secim (onaysız)
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["isci_yetkisi"]), ("kosu_suruyor", False, False))
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "zaten_acik_yetkisiz")
        self.assertEqual(self.loglar(), [])
        self.assertFalse(self.plan()["is_var"])

    def test_db_sonrasi_kesinti_ayni_onayla_tamamlanir(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        with mock.patch.object(ks, "_yaz", side_effect=OSError("disk dolu")):
            r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "hata")
        self.assertEqual(self.plan()["karar"], "acilis_yarim_kaldi")
        ilk = self.runs()
        r2 = self.onayla(rev, sha)
        self.assertEqual(r2["sonuc"], "acildi", r2)
        self.assertEqual(self.runs(), ilk)
        self.assertTrue(self.plan()["isci_yetkisi"])

    def test_elle_new_run_tarih_kilidini_bekler(self):
        self.plan_donemi()
        s = load_settings()
        buf = io.StringIO()
        with ks.tarih_kilidi(s, TARIH), mock.patch.object(ks, "KILIT_BEKLEME", 0.1), redirect_stdout(buf):
            kod = cli.main(["new-run", "--title", "Yarışan elle koşu", "--date", TARIH])
        self.assertEqual(kod, 1, buf.getvalue())
        self.assertIn("kilidi", buf.getvalue())
        self.assertEqual(self.runs(), [])

    def test_cli_onayla_json_ve_eksik_arguman(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["isci", "--onayla", "--revizyon", str(rev), "--sha256", sha]), 1)
        self.assertEqual(json.loads(buf.getvalue())["sonuc"], "hata")
        buf = io.StringIO()
        with redirect_stdout(buf):
            kod = cli.main(["isci", "--onayla", "--tarih", TARIH, "--revizyon", str(rev), "--sha256", sha])
        self.assertEqual((kod, json.loads(buf.getvalue())["sonuc"]), (0, "acildi"))

    # --- Codex Faz 2 incelemesi regresyonları
    def test_tomlsuz_elle_kosu_devralinmaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        self.elle_kosu(KONU["baslik"])                       # aynı başlık + aynı slug, elle
        [toml] = (self.home / "work").rglob("kosu.toml")
        toml.unlink()
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "cakisma", r)
        self.assertNotIn("kosu", json.loads(self.kayit_p().read_text(encoding="utf-8")))
        self.assertEqual(self.loglar(), [])
        self.assertFalse(toml.exists())

    def test_ayni_baslik_farkli_slug_sonrasi_eski_ekran_onayi_cakisma(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", KONU["baslik"], "--slug", "baska-slug",
                                       "--date", TARIH]), 0, buf.getvalue())
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "cakisma", r)
        self.assertEqual(len(self.runs()), 1)

    def test_sec_bozuk_plan_doneminde_secim_yazmaz(self):
        self.plan_donemi()
        (self.home / "plans" / "donemler" / "D02.json").write_text("{bozuk", encoding="utf-8")
        r = isci.sec(load_settings(), TARIH)
        self.assertEqual((r["sonuc"], r["plan"]["karar"]), ("hata", "okuma_hatasi"))
        self.assertFalse(self.kayit_p().exists())

    def _kilit(self, pid):
        k = self.home / "plans" / "konu_secimleri" / f".{TARIH}.lock"
        k.parent.mkdir(parents=True, exist_ok=True)
        k.write_text(f"{pid}\n", encoding="ascii")
        return k

    def test_olu_surecin_kilidi_devralinir(self):
        import subprocess
        import sys
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        olu = subprocess.Popen([sys.executable, "-c", "pass"])
        olu.wait()
        k = self._kilit(olu.pid)
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        self.assertFalse(k.exists())
        self.assertEqual([x.name for x in k.parent.iterdir() if ".bayat." in x.name], [])

    def test_canli_surecin_kilidi_korunur(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        k = self._kilit(os.getpid())
        with mock.patch.object(ks, "KILIT_BEKLEME", 0.1):
            r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "hata", r)
        self.assertTrue(k.exists())
        self.assertEqual(self.runs(), [])

    def test_yetki_logu_eszamanli_tek_satir(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        rid = self.onayla(rev, sha)["run_id"]
        self.sql("DELETE FROM stage_log WHERE event='worker_authorized'")
        engel = threading.Barrier(6)

        def yaz():
            engel.wait()
            isci._yetki_logu(load_settings(), rid, sha)
        th = [threading.Thread(target=yaz) for _ in range(6)]
        [x.start() for x in th]
        [x.join() for x in th]
        self.assertEqual(len(self.loglar()), 1)


    # --- Codex Faz 2 ikinci tur regresyonları
    def test_yarim_elle_secim_acilisi_onayla_yetki_almaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        buf = io.StringIO()
        with mock.patch.object(ks, "_yaz", side_effect=OSError("disk dolu")), redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", TARIH]), 1, buf.getvalue())
        [toml] = (self.home / "work").rglob("kosu.toml")
        self.assertIn('acilis = "elle"', toml.read_text(encoding="utf-8"))
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "zaten_acik_yetkisiz", r)
        self.assertNotIn("isci_onayi", json.loads(self.kayit_p().read_text(encoding="utf-8"))["kosu"])
        self.assertEqual(self.loglar(), [])
        self.assertFalse(self.plan()["is_var"])

    def test_isci_acilisi_toml_da_isaretli(self):
        self.plan_donemi()
        self.belirle()
        self.onayla(*self.kimlik())
        [toml] = (self.home / "work").rglob("kosu.toml")
        self.assertIn('acilis = "isci_onayi"', toml.read_text(encoding="utf-8"))

    def test_olu_kilit_eszamanli_devralma_tek_kosu(self):
        import subprocess
        import sys
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        olu = subprocess.Popen([sys.executable, "-c", "pass"])
        olu.wait()
        self._kilit(olu.pid)
        sonuclar, engel = [], threading.Barrier(5)

        def calis():
            engel.wait()
            sonuclar.append(self.onayla(rev, sha)["sonuc"])
        th = [threading.Thread(target=calis) for _ in range(5)]
        [x.start() for x in th]
        [x.join() for x in th]
        self.assertEqual(sorted(sonuclar), ["acildi"] + ["zaten_acik"] * 4)
        self.assertEqual(len(self.runs()), 1)
        self.assertEqual(len(self.loglar()), 1)

    def test_konu_satiri_eksik_kosu_varken_onayla_cakisma(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        self.elle_kosu("Elle açılmış konu")
        c = sqlite3.connect(self.home / "state" / "ybs.sqlite3")
        try:
            c.execute("PRAGMA foreign_keys=OFF")
            c.execute("DELETE FROM topics WHERE title=?", ("Elle açılmış konu",))
            c.commit()
        finally:
            c.close()
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "cakisma", r)
        self.assertEqual(len(self.runs()), 1)

    def test_onayla_gecersiz_utf8_toml_json_doner(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        with mock.patch.object(ks, "_yaz", side_effect=OSError("disk dolu")):
            self.assertEqual(self.onayla(rev, sha)["sonuc"], "hata")
        [toml] = (self.home / "work").rglob("kosu.toml")
        toml.write_bytes(bytes([0xFF, 0xFE]) + b" bozuk")
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "cakisma", r)


    # --- Codex Faz 2 üçüncü tur regresyonları
    def test_devralma_sira_kilidi_altinda(self):
        """Bayat kilit okunup silinene kadar başka süreç kilit bırakamaz/alamaz (sıra kilidi tutulur)."""
        import subprocess
        import sys
        self.plan_donemi()
        self.belirle()
        olu = subprocess.Popen([sys.executable, "-c", "pass"])
        olu.wait()
        self._kilit(olu.pid)
        s = load_settings()
        gozlem = []
        gercek = ks._pid_yasiyor

        def kancali(pid):
            def dene():
                try:
                    with mock.patch.object(ks, "KILIT_BEKLEME", 0.1), ks._sira_kilidi(s):
                        gozlem.append("alindi")
                except ks.SecimHatasi:
                    gozlem.append("bekledi")
            th = threading.Thread(target=dene)
            th.start()
            th.join()
            return gercek(pid)
        with mock.patch.object(ks, "_pid_yasiyor", kancali):
            with ks.tarih_kilidi(s, TARIH):
                pass
        self.assertEqual(gozlem, ["bekledi"])

    def _yetkili_ac(self):
        self.plan_donemi()
        self.belirle()
        return self.onayla(*self.kimlik())["run_id"]

    def test_bagli_yetkili_kosunun_konu_satiri_yok_cakisma(self):
        rid = self._yetkili_ac()
        self.assertTrue(self.plan()["isci_yetkisi"])
        c = sqlite3.connect(self.home / "state" / "ybs.sqlite3")
        try:
            c.execute("PRAGMA foreign_keys=OFF")
            c.execute("DELETE FROM topics WHERE id=(SELECT topic_id FROM runs WHERE id=?)", (rid,))
            c.commit()
        finally:
            c.close()
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"]), ("cakisma", False))

    def test_bozuk_veya_eksik_isci_onayi_yetki_vermez(self):
        self._yetkili_ac()
        p = self.kayit_p()
        asil = json.loads(p.read_text(encoding="utf-8"))
        for bozuk in ({}, {"kaynak": "baslatici"}, dict(asil["kosu"]["isci_onayi"], secim_sha256="0" * 64),
                      dict(asil["kosu"]["isci_onayi"], kapsam="her_sey"),
                      dict(asil["kosu"]["isci_onayi"], secim_revizyon=True)):
            with self.subTest(bozuk=bozuk):
                k = json.loads(json.dumps(asil))
                k["kosu"]["isci_onayi"] = bozuk
                p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
                s = self.plan()
                self.assertEqual((s["isci_yetkisi"], s["is_var"]), (False, False))

    def test_toml_acilisi_elle_ise_yetki_yok(self):
        self._yetkili_ac()
        [toml] = (self.home / "work").rglob("kosu.toml")
        toml.write_text(toml.read_text(encoding="utf-8").replace('acilis = "isci_onayi"', 'acilis = "elle"'),
                        encoding="utf-8")
        self.assertFalse(self.plan()["isci_yetkisi"])


    # --- Codex Faz 2 dördüncü tur regresyonları
    def test_yeniden_onay_bozuk_isci_onayini_kabul_etmez(self):
        rev, sha = (self.plan_donemi(), self.belirle(), self.kimlik())[2]
        self.onayla(rev, sha)
        p = self.kayit_p()
        k = json.loads(p.read_text(encoding="utf-8"))
        k["kosu"]["isci_onayi"] = {}
        p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
        self.sql("DELETE FROM stage_log WHERE event='worker_authorized'")
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "zaten_acik_yetkisiz", r)
        self.assertEqual(self.loglar(), [])

    def test_bos_kilit_dosyasi_devralinir(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        k = self.home / "plans" / "konu_secimleri" / f".{TARIH}.lock"
        k.write_bytes(b"")
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        self.assertFalse(k.exists())

    def test_pid_yazilamazsa_bos_kilit_kalmaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        gercek = os.write
        k = self.home / "plans" / "konu_secimleri" / f".{TARIH}.lock"

        def dolu(fd, veri):
            raise OSError(28, "No space left on device")
        with mock.patch.object(ks.os, "write", dolu):
            r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "hata", r)
        self.assertFalse(k.exists())
        self.assertEqual(self.runs(), [])
        self.assertEqual(self.onayla(rev, sha)["sonuc"], "acildi")


    # --- Codex Faz 2 beşinci tur regresyonları
    def test_yeniden_onay_bag_run_id_baska_kosuyu_gosterirse_log_yazilmaz(self):
        rid = self._yetkili_ac()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", "Başka gün", "--date", "2026-12-01"]), 0)
        diger = rid + 1
        p = self.kayit_p()
        k = json.loads(p.read_text(encoding="utf-8"))
        k["kosu"]["run_id"] = diger
        p.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
        self.sql("DELETE FROM stage_log WHERE event='worker_authorized'")
        r = self.onayla(k["kosu"]["kayit_revizyon"], k["kosu"]["kayit_sha256"])
        self.assertEqual(r["sonuc"], "cakisma", r)
        self.assertEqual(self.loglar(), [])

    def test_yarim_isci_acilisini_elle_new_run_devralamaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        with mock.patch.object(isci, "_yetki_logu"),                 mock.patch("ybs_asistan.db.create_run", side_effect=sqlite3.OperationalError("kesinti")):
            self.assertEqual(self.onayla(rev, sha)["sonuc"], "hata")
        [toml] = (self.home / "work").rglob("kosu.toml")
        self.assertIn('acilis = "isci_onayi"', toml.read_text(encoding="utf-8"))
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", KONU["baslik"], "--date", TARIH]), 2, buf.getvalue())
        self.assertEqual(self.runs(), [])
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        self.assertTrue(self.plan()["isci_yetkisi"])


    # --- Codex Faz 2 altıncı tur regresyonları
    def test_yarim_isci_acilisini_new_run_secim_tamamlamaz(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        with mock.patch("ybs_asistan.db.create_run", side_effect=sqlite3.OperationalError("kesinti")):
            self.assertEqual(self.onayla(rev, sha)["sonuc"], "hata")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", TARIH]), 2, buf.getvalue())
        self.assertEqual(self.runs(), [])
        self.assertNotIn("kosu", json.loads(self.kayit_p().read_text(encoding="utf-8")))
        r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        self.assertTrue(self.plan()["isci_yetkisi"])

    def test_son_dogrulama_tarih_kilidi_altinda(self):
        self.plan_donemi()
        self.belirle()
        rev, sha = self.kimlik()
        gercek = isci._yetki_logu
        sonuc = {}

        def kancali(s, rid, h):
            def elle():
                buf = io.StringIO()
                with mock.patch.object(ks, "KILIT_BEKLEME", 0.2), redirect_stdout(buf):
                    sonuc["kod"] = cli.main(["new-run", "--title", "Yarışan konu", "--date", TARIH])
            th = threading.Thread(target=elle)
            th.start()
            th.join()
            gercek(s, rid, h)
        with mock.patch.object(isci, "_yetki_logu", kancali):
            r = self.onayla(rev, sha)
        self.assertEqual(r["sonuc"], "acildi", r)
        self.assertEqual(sonuc["kod"], 1)            # tarih kilidini alamadı, koşu açmadı
        self.assertEqual(len(self.runs()), 1)



@_yalniz_kendi_testleri
class IsciCalistirTest(IsciOnayTest):
    """Faz 3: isci --calistir — ağ çağrıları sahte (discover/enrich), advance gerçek motor üzerinden."""

    def setUp(self):
        super().setUp()
        self.cagrilar = []
        self.hatalar = []
        self.atlanan = []
        self.enrich_hatalari = []
        gercek = isci._komut

        def sahte(*argv):
            self.cagrilar.append(argv[0])
            work = next((self.home / "work").glob(f"{TARIH}_*"))
            if argv[0] == "discover":
                with (work / "sorgular.toml").open("rb") as fh:
                    ids = [q["id"] for q in tomllib.load(fh)["sorgu"]]
                atla = set(self.atlanan)
                sorgular = [{"id": i, "raw_path": f"raw/{i}.json"} if i not in atla
                            else {"id": i, "hata": "çalıştırılmadı (istek tavanı)"} for i in ids]
                (work / "tarama_kaydi.json").write_text(json.dumps(
                    {"sorgular": sorgular, "hatalar": list(self.hatalar),
                     "uyarilar": [f"{i} atlandı" for i in atla],
                     "havuza_alinan": 0 if self.hatalar else 3, "istek_sayisi": 4}), encoding="utf-8")
                return (1 if self.hatalar else 0), "sahte discover"
            if argv[0] == "enrich":
                f = work / "tarama_kaydi.json"
                log = json.loads(f.read_text(encoding="utf-8"))
                log["dogrulama"] = {"bitis": "x", "hatalar": list(self.enrich_hatalari)}
                f.write_text(json.dumps(log), encoding="utf-8")
                (work / "adaylar.json").write_text("[]", encoding="utf-8")
                return 0, "sahte enrich"
            return gercek(*argv)
        patcher = mock.patch.object(isci, "_komut", sahte)
        patcher.start()
        self.addCleanup(patcher.stop)

    def calistir(self):
        return isci.calistir(load_settings(), TARIH)

    def test_yetkili_kosu_searched_olur_elemede_durur(self):
        rid = self._yetkili_ac()
        r = self.calistir()
        self.assertEqual((r["sonuc"], r["run_id"]), ("eleme_bekliyor", rid), r)
        self.assertEqual(self.cagrilar, ["discover", "enrich", "advance"])
        s = self.plan()
        self.assertEqual((s["karar"], s["is_var"], s["insan_gerekli"]), ("eleme_bekliyor", False, True))
        self.assertEqual(s["kosu"]["stage"], "searched")
        [sq] = (self.home / "work").rglob("sorgular.toml")
        q = tomllib.loads(sq.read_text(encoding="utf-8"))
        self.assertEqual([x["id"] for x in q["sorgu"]], ["O01", "C01", "O03"])
        self.assertEqual(q["sorgu"][0]["ifade"], '"data literacy" AND ("business intelligence")')
        # tekrar çalıştırma: iş yok, ağ çağrısı yok
        self.cagrilar.clear()
        self.assertEqual(self.calistir()["sonuc"], "eleme_bekliyor")
        self.assertEqual(self.cagrilar, [])

    def test_yetkisiz_kosu_calistirilmaz(self):
        self.plan_donemi()
        self.belirle()
        self.ac()                                      # elle new-run --secim
        r = self.calistir()
        self.assertEqual(r["sonuc"], "is_yok", r)
        self.assertEqual(self.cagrilar, [])
        self.assertFalse(list((self.home / "work").rglob("sorgular.toml")))

    def test_tarama_hatasinda_asama_ilerlemez_sonra_surer(self):
        self._yetkili_ac()
        self.hatalar = ["O01: HTTP 429"]
        r = self.calistir()
        self.assertEqual(r["sonuc"], "tarama_hatasi", r)
        self.assertNotIn("enrich", self.cagrilar)
        self.assertEqual(self.plan()["kosu"]["stage"], "planned")
        self.hatalar = []
        self.assertEqual(self.calistir()["sonuc"], "eleme_bekliyor")

    def test_mevcut_sorgular_toml_korunur(self):
        self._yetkili_ac()
        [toml] = (self.home / "work").rglob("kosu.toml")
        sq = toml.with_name("sorgular.toml")
        sq.write_text('[[sorgu]]\nid = "X01"\nservis = "openalex"\nifade = "elle"\nyil = [2020, 2026]\n',
                      encoding="utf-8")
        once = sq.read_bytes()
        self.assertEqual(self.calistir()["sonuc"], "eleme_bekliyor")
        self.assertEqual(sq.read_bytes(), once)

    def test_ikinci_ornek_calismaz(self):
        self._yetkili_ac()
        with isci._tek_ornek(self.home / "state" / "isci.kilit") as alindi:
            self.assertTrue(alindi)
            r = self.calistir()
        self.assertEqual(r["sonuc"], "zaten_calisiyor")
        self.assertEqual(self.cagrilar, [])

    def test_sorgu_uretimi_kural_tabanli(self):
        m = isci.sorgular_uret({"anahtar_en": "a b; c; d", "anahtar_tr": "", "yil_araligi": [2019, 2025]})
        q = tomllib.loads(m)
        self.assertEqual([x["id"] for x in q["sorgu"]], ["O01", "O02", "C01"])
        self.assertEqual(q["sorgu"][1]["ifade"], '"a b" AND "c" AND "d"')
        self.assertEqual(q["sorgu"][0]["yil"], [2019, 2025])
        self.assertIsNone(isci.sorgular_uret({"anahtar_en": "", "anahtar_tr": ""}))


    # --- Codex Faz 3 incelemesi regresyonları
    def test_atlanan_sorgu_varken_searched_yazilmaz(self):
        self._yetkili_ac()
        self.atlanan = ["C01"]
        r = self.calistir()
        self.assertEqual(r["sonuc"], "tarama_hatasi", r)
        self.assertIn("C01", r["gerekce"])
        self.assertEqual(self.plan()["kosu"]["stage"], "planned")

    def test_discover_cikis_kodu_hataliysa_eski_kayitla_ilerlemez(self):
        self._yetkili_ac()
        gercek = isci._komut

        def bozuk(*argv):
            if argv[0] == "discover":
                return 1, "sorgular.toml ayrıştırılamadı"
            return gercek(*argv)
        self.assertEqual(self.calistir()["sonuc"], "eleme_bekliyor")      # tam tarama kaydı oluşsun
        self.sql("UPDATE runs SET stage='planned', status='running'")
        with mock.patch.object(isci, "_komut", bozuk):
            r = self.calistir()
        self.assertEqual(r["sonuc"], "tarama_hatasi", r)

    def test_enrich_hatasinda_elemeye_gecilmez(self):
        self._yetkili_ac()
        self.enrich_hatalari = ["A01 doaj 1234-5678: zaman aşımı"]
        r = self.calistir()
        self.assertEqual(r["sonuc"], "tarama_hatasi", r)
        self.assertEqual(self.plan()["kosu"]["stage"], "planned")
        self.enrich_hatalari = []
        self.assertEqual(self.calistir()["sonuc"], "eleme_bekliyor")

    def test_tarama_sirasinda_elle_new_run_tarih_kilidini_alamaz(self):
        self._yetkili_ac()
        gercek_sahte = isci._komut
        sonuc = {}

        def araya(*argv):
            if argv[0] == "enrich":
                buf = io.StringIO()
                with mock.patch.object(ks, "KILIT_BEKLEME", 0.2), redirect_stdout(buf):
                    sonuc["kod"] = cli.main(["new-run", "--title", "Araya giren konu", "--date", TARIH])
            return gercek_sahte(*argv)
        with mock.patch.object(isci, "_komut", araya):
            r = self.calistir()
        self.assertEqual(r["sonuc"], "eleme_bekliyor", r)
        self.assertEqual(sonuc["kod"], 1)
        self.assertEqual(len(self.runs()), 1)

    def test_cakisma_durumunda_insan_gerekli_cikis_2(self):
        self._yetkili_ac()
        self.elle_kosu_zorla = None
        self.sql("UPDATE runs SET stage='bilinmeyen'")
        r = self.calistir()
        self.assertEqual(r["sonuc"], "insan_gerekli", r)
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["isci", "--calistir", "--tarih", TARIH]), 2)



class DoajGeciciHataTest(unittest.TestCase):
    def test_gecici_doaj_hatasi_onbellege_yazilmaz(self):
        from ybs_asistan.discovery import collect, http, sources
        with tempfile.TemporaryDirectory() as d:
            work, raw = Path(d) / "w", Path(d) / "raw"
            work.mkdir()
            (work / "adaylar.json").write_text(json.dumps([{"aday_no": "A01", "issn": ["1234-5678"]}]),
                                               encoding="utf-8")
            (work / "tarama_kaydi.json").write_text("{}", encoding="utf-8")
            with mock.patch.object(sources, "doaj_journal", side_effect=http.HttpError("https://doaj.org", 503, "zaman aşımı")):
                collect.enrich(work, raw, "2026-12-09", "Europe/Istanbul")
            onb = json.loads((work / "dogrulama_onbellek.json").read_text(encoding="utf-8"))
            self.assertNotIn("1234-5678", onb["doaj"])
            log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
            self.assertTrue(log["dogrulama"]["hatalar"])
            self.assertFalse([x.name for x in work.iterdir() if x.name.endswith(".tmp")])


    def test_crossref_404_tarama_hatasi_sayilmaz(self):
        from ybs_asistan.discovery import collect, http, sources
        with tempfile.TemporaryDirectory() as d:
            work, raw = Path(d) / "w", Path(d) / "raw"
            work.mkdir()
            (work / "adaylar.json").write_text(json.dumps([{"aday_no": "A81", "doi": "10.1/yok"}]),
                                               encoding="utf-8")
            (work / "tarama_kaydi.json").write_text("{}", encoding="utf-8")
            with mock.patch.object(sources, "crossref_work",
                                   side_effect=http.HttpError("https://api.crossref.org", 404, "Not Found")):
                collect.enrich(work, raw, "2026-12-09", "Europe/Istanbul")
            log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
            self.assertEqual(log["dogrulama"]["hatalar"], [])
            self.assertEqual(len(log["dogrulama"]["bulunamayan"]), 1)
            [aday] = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
            self.assertFalse(aday["dogrulama"]["crossref"]["bulundu"])



class GuvenliUrlTest(unittest.TestCase):
    """Koşu #8 gerçek denemesinde enrich'i düşüren URL (boşluklu yayıncı PDF bağlantısı)."""

    def test_bosluklu_url_kodlanir(self):
        from ybs_asistan.discovery import http
        u = "https://ornek.org/get/JAFM/VOL. 12 NO. 1 2026/Digital Transformation 473-492.pdf"
        self.assertEqual(http.guvenli_url(u),
                         "https://ornek.org/get/JAFM/VOL.%2012%20NO.%201%202026/Digital%20Transformation%20473-492.pdf")

    def test_mevcut_kacis_ve_sorgu_korunur(self):
        from ybs_asistan.discovery import http
        u = "https://ornek.org/a%20b/c.pdf?x=1&y=a%2Fb"
        self.assertEqual(http.guvenli_url(u), u)

    def test_gecersiz_url_httperror_olur(self):
        from ybs_asistan.discovery import collect
        r = collect.check_link("bozuk adres")
        self.assertIn("hata", r)
        self.assertIsNone(r["http"])


if __name__ == "__main__":
    unittest.main()
