"""D02: koşu aralığı (iki günde bir) ve plan konusundaki dayanak kuramın koşuya/sentez istemine taşınması.
Geçici YBS_HOME; ağ/API yok."""
import io
import json
import os
import shutil
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan import cli, isci, konu_secimi as ks
from ybs_asistan.config import load_settings
from ybs_asistan.synthesis import PacketError, build_synthesis_task, kuram_rules
from ybs_panel.planstore import PlanStore, StoreError, validate_topic

ROOT = Path(__file__).resolve().parents[1]
KURAM = {"ad": "Görev-Teknoloji Uyumu", "temel_kaynaklar": ["Goodhue, D. L., & Thompson, R. L. (1995). MIS Quarterly."],
         "temel_onerme": "Uyum performansı artırır.", "sentezde_kullanim": "Uyum boyutlarına göre örgütle."}


def konu(i, kuram=None):
    sozcuk = {1: ("muhasebe", "denetim"), 2: ("lojistik", "rotalama"), 3: ("turizm", "rezervasyon")}[i]
    k = {"id": f"K{i:02d}-test", "baslik": f"{sozcuk[0].title()} {sozcuk[1]} çalışması",
         "arastirma_sorusu": f"{sozcuk[0]} için soru nedir?", "alan": "Test",
         "anahtar_tr": list(sozcuk), "anahtar_en": [f"{sozcuk[0]}x", f"{sozcuk[1]}y"],
         "dahil": ["hakemli ampirik çalışma"], "haric": [], "durum": "bekliyor"}
    if kuram:
        k["kuram"] = kuram
    return k


class Ortam(unittest.TestCase):
    aralik = 2

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.home / "config")
        prof = self.home / "config" / "research_profile.toml"
        metin = prof.read_text(encoding="utf-8").split("[konu_secimi]")[0]
        metin = "\n".join(x for x in metin.splitlines() if not x.startswith("uretim_baslangic_gunu"))  # gerçek üretim başlangıç günü testlere girmez
        metin = "\n".join(x for x in metin.splitlines() if not x.startswith("kosu_araligi_gun"))
        metin = metin.replace("[zamanlama]", f"[zamanlama]\nkosu_araligi_gun = {self.aralik}", 1)
        prof.write_text(metin + "\n", encoding="utf-8")
        self._old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.home)
        d = self.home / "plans" / "donemler"
        d.mkdir(parents=True)
        (d / "D01.json").write_text(json.dumps({"id": "D01", "durum": "taslak", "revizyon": 1,
                                                "konular": [konu(1, KURAM), konu(2), konu(3)]},
                                               ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YBS_HOME", None)
        else:
            os.environ["YBS_HOME"] = self._old
        self.tmp.cleanup()

    def ks_main(self, argv, beklenen=0):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(ks.main(argv), beklenen, buf.getvalue())
        return buf.getvalue()

    def kayit(self, tarih):
        return json.loads((self.home / "plans" / "konu_secimleri" / f"{tarih}.json").read_text(encoding="utf-8"))


class AralikTest(Ortam):
    def test_ertesi_gun_ara_gun_sonraki_gun_secim(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.assertIn("ara gün", self.ks_main(["sec", "--tarih", "2026-12-26"]))
        self.assertFalse((self.home / "plans" / "konu_secimleri" / "2026-12-26.json").exists())
        p = isci.planla(load_settings(), "2026-12-26")
        self.assertEqual((p["karar"], p["is_var"], p["insan_gerekli"]), ("ara_gun", False, False))
        self.assertIn("2026-12-27", p["gerekce"])
        self.assertEqual(isci.planla(load_settings(), "2026-12-27")["karar"], "secim_gerekli")
        self.ks_main(["sec", "--tarih", "2026-12-27"])
        self.assertTrue((self.home / "plans" / "konu_secimleri" / "2026-12-27.json").exists())

    def test_onceki_gun_elle_acilmis_kosu_da_ara_gun_yapar(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--title", "Elle açılan konu", "--date", "2026-12-25"]), 0)
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "ara_gun")

    def test_kullanici_karari_ara_gunde_gecerli(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.ks_main(["belirle", "--tarih", "2026-12-26", "--konu-id", "K02-test", "--gerekce", "kullanıcı"])
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "acilis_onayi_bekliyor")

    def test_kacirilan_gun_birikmez_capa_son_kosudur(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        # 26 ara gün; 27 kaçırıldı; 28'de seçim yapılabilir (önceki 1 günde kayıt yok).
        self.assertEqual(isci.planla(load_settings(), "2026-12-28")["karar"], "secim_gerekli")


class BaslangicTest(Ortam):
    def test_baslangic_gununden_once_uretim_yok(self):
        s = load_settings()
        s.profile["zamanlama"]["uretim_baslangic_gunu"] = "2026-12-24"
        self.assertEqual(isci.planla(s, "2026-12-24")["karar"], "uretim_baslamadi")   # 23'ünde açılış
        self.assertEqual(isci.planla(s, "2026-12-25")["karar"], "secim_gerekli")      # 24'ünde açılış
        s.profile["zamanlama"]["uretim_baslangic_gunu"] = "gecersiz"
        self.assertEqual(isci.planla(s, "2026-12-24")["karar"], "secim_gerekli")


class SiraTest(Ortam):
    aralik = 1

    def test_plan_sirasi_ve_puan_kurali(self):
        s = load_settings()
        s.profile.setdefault("konu_ilkeleri", {})["secim_kurali"] = "plan_sirasi"
        uygun = [{"konu": {"id": "a"}, "puan": -1.0}, {"konu": {"id": "b"}, "puan": 0.5}]
        self.assertEqual(ks.en_iyi_aday(s, uygun)["konu"]["id"], "a")
        s.profile["konu_ilkeleri"]["secim_kurali"] = "puan"
        self.assertEqual(ks.en_iyi_aday(s, uygun)["konu"]["id"], "b")
        del s.profile["konu_ilkeleri"]["secim_kurali"]
        self.assertEqual(ks.secim_kurali(s), "puan")

    def test_profilde_plan_sirasi_ilk_konuyu_secer(self):
        prof = self.home / "config" / "research_profile.toml"
        satirlar = [x for x in prof.read_text(encoding="utf-8").splitlines() if not x.startswith("secim_kurali")]
        satirlar = [x + '\nsecim_kurali = "plan_sirasi"' if x == "[konu_ilkeleri]" else x for x in satirlar]
        prof.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.assertEqual(self.kayit("2026-12-25")["secim"]["konu_id"], "K01-test")
        self.assertIn("plan sırası", self.kayit("2026-12-25")["secim"]["gerekce"])


class HerGunTest(Ortam):
    aralik = 1

    def test_aralik_bir_eski_davranis(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "secim_gerekli")

    def test_gecersiz_aralik_bire_duser(self):
        s = load_settings()
        for v in (0, 8, "2", True, None):
            s.profile["zamanlama"]["kosu_araligi_gun"] = v
            self.assertEqual(ks.kosu_araligi(s), 1, v)


class KuramTasimaTest(Ortam):
    aralik = 1

    def test_kuram_secimden_kosu_tomla_tasinir(self):
        self.ks_main(["belirle", "--tarih", "2026-12-25", "--konu-id", "K01-test", "--gerekce", "kuram testi"])
        k = self.kayit("2026-12-25")
        self.assertEqual(k["secim"]["kuram"]["ad"], KURAM["ad"])
        md = (self.home / "plans" / "konu_secimleri" / "2026-12-25.md").read_text(encoding="utf-8")
        self.assertIn("Dayanak kuram:** Görev-Teknoloji Uyumu", md)
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", "2026-12-25"]), 0, buf.getvalue())
        work = self.home / self.kayit("2026-12-25")["kosu"]["work_dir"]
        toml = tomllib.loads((work / "kosu.toml").read_text(encoding="utf-8"))
        self.assertEqual(toml["kuram"]["ad"], KURAM["ad"])
        self.assertEqual(toml["kuram"]["temel_kaynaklar"], KURAM["temel_kaynaklar"])

    def test_kuramsiz_konu_alani_yazmaz(self):
        self.ks_main(["belirle", "--tarih", "2026-12-25", "--konu-id", "K02-test", "--gerekce", "kuramsız"])
        self.assertNotIn("kuram", self.kayit("2026-12-25")["secim"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", "2026-12-25"]), 0)
        work = self.home / self.kayit("2026-12-25")["kosu"]["work_dir"]
        self.assertNotIn("kuram", tomllib.loads((work / "kosu.toml").read_text(encoding="utf-8")))

    def test_kuram_temizle(self):
        self.assertIsNone(ks.kuram_temizle({"temel_onerme": "ad yok"}))
        self.assertIsNone(ks.kuram_temizle("dizgi"))
        self.assertEqual(ks.kuram_temizle({"ad": " X ", "bilinmeyen": 1, "temel_kaynaklar": ["a", 3, " "]}),
                         {"ad": "X", "temel_kaynaklar": ["a"]})


class DonemGecisiTest(Ortam):
    aralik = 1

    def d02(self, durum):
        k = konu(3, KURAM)
        k["id"] = "D02-K01-test"
        (self.home / "plans" / "donemler" / "D02.json").write_text(
            json.dumps({"id": "D02", "durum": durum, "revizyon": 1, "konular": [k]}, ensure_ascii=False),
            encoding="utf-8")
        # D01'in 3. konusunu kaldır: D02 konusu yalnız sonraki dönemden gelebilsin.
        f = self.home / "plans" / "donemler" / "D01.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        d["konular"] = d["konular"][:2]
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def tuket_d01(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.ks_main(["sec", "--tarih", "2026-12-26"])

    def test_onayli_sonraki_donem_d01_tukeninde_secilir(self):
        self.d02("onaylandi")
        self.tuket_d01()
        self.assertEqual({self.kayit(t)["secim"]["konu_id"] for t in ("2026-12-25", "2026-12-26")},
                         {"K01-test", "K02-test"})
        self.ks_main(["sec", "--tarih", "2026-12-27"])
        s = self.kayit("2026-12-27")["secim"]
        self.assertEqual(s["konu_id"], "D02-K01-test")
        self.assertTrue(s["gerekce"].startswith("D02 dönemindeki"))
        self.assertEqual(s["kuram"]["ad"], KURAM["ad"])

    def test_taslak_sonraki_donem_havuza_girmez(self):
        self.d02("taslak")
        self.tuket_d01()
        self.assertEqual(isci.planla(load_settings(), "2026-12-27")["karar"], "uygun_konu_yok")


class IptalTest(Ortam):
    def test_secim_iptali_ara_gunu_kaldirir_ve_kosu_acilmaz(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "ara_gun")
        self.ks_main(["iptal", "--tarih", "2026-12-25", "--gerekce", "kullanıcı D02'ye geçti"])
        k = self.kayit("2026-12-25")
        self.assertTrue(k["iptal"] and k["kullanici_kilidi"])
        self.assertEqual(k["gecmis"][-1]["olay"], "kullanici_iptali")
        p = isci.planla(load_settings(), "2026-12-25")
        self.assertEqual((p["karar"], p["is_var"], p["insan_gerekli"]), ("secim_iptal", False, False))
        self.assertIn("İPTAL EDİLDİ", (self.home / "plans" / "konu_secimleri" / "2026-12-25.md")
                      .read_text(encoding="utf-8"))
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "secim_gerekli")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", "2026-12-25"]), 1)
        self.assertIn("iptal", buf.getvalue())
        # belirle iptali kaldırır
        self.ks_main(["belirle", "--tarih", "2026-12-25", "--konu-id", "K02-test", "--gerekce", "geri aldım"])
        self.assertNotIn("iptal", self.kayit("2026-12-25"))

    def test_kosu_iptali_ara_gun_saymaz_ve_isci_kosu_iptal_der(self):
        self.ks_main(["sec", "--tarih", "2026-12-25"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", "2026-12-25"]), 0)
            rid = self.kayit("2026-12-25")["kosu"]["run_id"]
            self.assertEqual(cli.main(["cancel-run", str(rid), "--reason", "kısa"]), 1)
            self.assertEqual(cli.main(["cancel-run", str(rid), "--reason", "kullanıcı konuyu iptal etti"]), 0)
            self.assertEqual(cli.main(["cancel-run", str(rid), "--reason", "ikinci kez iptal"]), 1)
        self.assertEqual(isci.planla(load_settings(), "2026-12-25")["karar"], "kosu_iptal")
        self.assertEqual(isci.planla(load_settings(), "2026-12-26")["karar"], "secim_gerekli")
        self.ks_main(["iptal", "--tarih", "2026-12-25", "--gerekce", "bağlı kayıt iptal edilemez"], beklenen=1)

    def test_donem_kapatma(self):
        with tempfile.TemporaryDirectory() as d:
            st = PlanStore(Path(d))
            p = st.create_period("Dönem X")
            f = PlanstoreKuramTest.FORM
            k1 = st.add_topic(p["id"], f, ["A"], p["revizyon"])
            k2 = st.add_topic(p["id"], {**f, "baslik": "İkinci konu başlığı"}, ["A"], st.get(p["id"])["revizyon"])
            with self.assertRaises(StoreError):
                st.close_period(p["id"], st.get(p["id"])["revizyon"], {k1["id"]: "silindi"}, "geçersiz durum")
            q = st.close_period(p["id"], st.get(p["id"])["revizyon"], {k1["id"]: "tamamlandi", k2["id"]: "iptal"},
                                "Kullanıcı sonraki döneme geçti")
            self.assertEqual((q["durum"], [k["durum"] for k in q["konular"]]), ("tamamlandi", ["tamamlandi", "iptal"]))
            self.assertEqual(q["konular"][1]["gecmis"][-1]["onceki"], {"durum": "bekliyor"})


class SentezKuramTest(unittest.TestCase):
    def paket(self, **ek):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run = Path(tmp.name)
        (run / "metin").mkdir()
        (run / "metin" / "A01.txt").write_text("# A01 | sentetik\nÖzet metni.", encoding="utf-8")
        data = {"kaynaklar": [{"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet",
                               "metin": "metin/A01.txt", "yazarlar": ["Yazar, A."], "yil": 2024,
                               "baslik": "Başlık", "dergi": "Dergi"}], **ek}
        (run / "kaynaklar.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return build_synthesis_task(run)

    def test_kuramli_paket_kurallari_ekler(self):
        pk = self.paket(kuram="Görev-Teknoloji Uyumu")
        self.assertEqual(pk.kuram, "Görev-Teknoloji Uyumu")
        self.assertIn("## Kuramsal çerçeve", pk.task.user)
        self.assertIn("Dayanak kuram: Görev-Teknoloji Uyumu", pk.task.user)

    def test_kuramsiz_paket_istemi_degismez(self):
        pk = self.paket()
        self.assertIsNone(pk.kuram)
        self.assertNotIn("KURAMSAL ÇERÇEVE", pk.task.user)
        self.assertEqual(kuram_rules(None), "")

    def test_gecersiz_kuram_reddedilir(self):
        for v in ("", "a\nb", "x" * 301, "<KAYNAK A01>", 5):
            with self.assertRaises(PacketError):
                self.paket(kuram=v)


class PlanstoreKuramTest(unittest.TestCase):
    FORM = {"baslik": "Kuramlı test konusu", "arastirma_sorusu": "Bu bir test sorusu mudur?", "alan": "A",
            "anahtar_tr": "a, b", "anahtar_en": "c, d", "dahil": "x", "haric": "y", "ybs_katkisi": ""}

    def test_kuram_istege_bagli_ve_korunur(self):
        self.assertNotIn("kuram", validate_topic(self.FORM, ["A"]))
        t = validate_topic({**self.FORM, "kuram": {"ad": "Kurumsal kuram", "temel_kaynaklar": "k1\nk2"}}, ["A"])
        self.assertEqual(t["kuram"], {"ad": "Kurumsal kuram", "temel_kaynaklar": ["k1", "k2"]})
        with self.assertRaises(StoreError):
            validate_topic({**self.FORM, "kuram": {"ad": "x"}}, ["A"])
        with tempfile.TemporaryDirectory() as d:
            st = PlanStore(Path(d))
            p = st.create_period("Dönem 2")
            k = st.add_topic(p["id"], {**self.FORM, "kuram": {"ad": "Kurumsal kuram"}}, ["A"], p["revizyon"])
            rev = st.get(p["id"])["revizyon"]
            st.update_topic(p["id"], k["id"], {**self.FORM, "baslik": "Kuramlı test konusu 2"}, ["A"], rev)
            self.assertEqual(st.get(p["id"])["konular"][0]["kuram"], {"ad": "Kurumsal kuram"})


if __name__ == "__main__":
    unittest.main()


class GuncellikKuramSorguTest(unittest.TestCase):
    def test_kuram_sorgusu_uretilir(self):
        kosu = {"anahtar_en": "task-technology fit; generative AI analytics; self-service business intelligence",
                "anahtar_tr": "", "yil_araligi": [2020, 2026],
                "kuram": {"ad": "TTF", "arama_en": ["task-technology fit", "cognitive fit"]}}
        q = tomllib.loads(isci.sorgular_uret(kosu))["sorgu"]
        o4 = next(x for x in q if x["id"] == "O04")
        self.assertEqual(o4["ifade"], '("task-technology fit" OR "cognitive fit") AND '
                                      '("generative AI analytics" OR "self-service business intelligence")')
        self.assertTrue(all(x["yil"] == [2020, 2026] for x in q))
        self.assertNotIn("O04", [x["id"] for x in tomllib.loads(isci.sorgular_uret(
            {"anahtar_en": "a; b", "anahtar_tr": ""}))["sorgu"]])

    def test_oz_ve_anahtar_kelime_kurali(self):
        r = kuram_rules("TTF")
        self.assertIn("## Öz", r)
        self.assertIn("Anahtar kelimeler:", r)


class GuncelYilKosuTest(Ortam):
    aralik = 1

    def test_secimden_acilan_kosu_profil_yil_araligini_alir(self):
        s = load_settings()
        self.assertEqual(s.profile["tarama"].get("guncel_yil_araligi"), [2020, 2026])
        self.ks_main(["belirle", "--tarih", "2026-12-25", "--konu-id", "K01-test", "--gerekce", "yıl testi"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["new-run", "--secim", "2026-12-25"]), 0)
        work = self.home / self.kayit("2026-12-25")["kosu"]["work_dir"]
        self.assertEqual(tomllib.loads((work / "kosu.toml").read_text(encoding="utf-8"))["yil_araligi"], [2020, 2026])
