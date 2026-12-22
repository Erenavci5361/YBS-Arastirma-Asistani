"""WoS/Scopus dışa aktarma dosyaları: yalnız künye okunur, özet asla; keşifte dosya sorgusu (ağ sahte)."""
import json
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from ybs_asistan import isci
from ybs_asistan.discovery import collect, iceaktar

RIS = """TY  - JOUR
AU  - Goodhue, Dale L.
AU  - Thompson, Ronald L.
TI  - Task-technology fit and individual performance
T2  - MIS Quarterly
PY  - 1995
VL  - 19
IS  - 2
SP  - 213
EP  - 236
DO  - 10.2307/249689
AB  - GIZLI OZET METNI
KW  - anahtar
ER  -
TY  - JOUR
AU  - Yazar, A.
TI  - DOI'siz kayıt
PY  - 2024
ER  -
"""
BIB = """@article{k1,
  title = {Generative {AI} in analytics},
  author = {Doe, Jane and Roe, Rich},
  journal = {Information {\\&} Management},
  year = {2024}, volume = {61}, number = {3}, pages = {10--20},
  doi = {10.1016/j.im.2024.1},
  abstract = {GIZLI OZET METNI}
}"""
SCOPUS = ('﻿"Authors","Title","Year","Source title","Volume","Issue","Page start","Page end","DOI","Abstract"\n'
          '"Smith J.; Doe A.","AI capability and performance","2023","J. Bus. Res.","150","","1","12",'
          '"10.1016/j.jbusres.2023.1","GIZLI OZET METNI"\n')
WOS_TAB = ("PT\tAU\tTI\tSO\tPY\tVL\tIS\tBP\tEP\tDI\tAB\n"
           "J\tKim, A; Lee, B\tTechnostress and AI\tInt J Inf Manag\t2025\t80\t\t1\t9\t10.1016/j.ijinfomgt.2025.1\tGIZLI OZET METNI\n")
WOS_DUZ = """FN Clarivate Analytics Web of Science
VR 1.0
PT J
AU Kim, A
   Lee, B
TI Algorithmic management and
   worker autonomy
SO NEW TECHNOLOGY WORK AND EMPLOYMENT
PY 2022
VL 37
BP 5
EP 20
DI 10.1111/ntwe.1
AB GIZLI OZET METNI
ER

EF
"""


class AyristirmaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def oku(self, ad, metin, kod="utf-8"):
        f = self.d / ad
        f.write_bytes(metin.encode(kod))
        return iceaktar.oku(f)

    def ozet_yok(self, o):
        for k in o["kayitlar"]:
            self.assertEqual(set(k), set(iceaktar.KUNYE_ALANLARI))
            self.assertNotIn("GIZLI", json.dumps(k, ensure_ascii=False))

    def test_ris(self):
        o = self.oku("x.ris", RIS)
        self.assertEqual((o["bicim"], len(o["kayitlar"]), o["doi_sayisi"]), ("ris", 2, 1))
        k = o["kayitlar"][0]
        self.assertEqual((k["doi"], k["year"], k["venue"], k["pages"]), ("10.2307/249689", 1995, "MIS Quarterly", "213-236"))
        self.assertEqual(k["authors"], ["Goodhue, Dale L.", "Thompson, Ronald L."])
        self.ozet_yok(o)

    def test_bibtex(self):
        o = self.oku("x.bib", BIB)
        k = o["kayitlar"][0]
        self.assertEqual((k["title"], k["year"], k["pages"], k["doi"]),
                         ("Generative {AI} in analytics", 2024, "10-20", "10.1016/j.im.2024.1"))
        self.assertEqual(k["authors"], ["Doe, Jane", "Roe, Rich"])
        self.ozet_yok(o)

    def test_scopus_csv(self):
        o = self.oku("x.csv", SCOPUS)
        k = o["kayitlar"][0]
        self.assertEqual((o["bicim"], k["authors"], k["doi"], k["pages"]),
                         ("scopus_csv", ["Smith J.", "Doe A."], "10.1016/j.jbusres.2023.1", "1-12"))
        self.ozet_yok(o)

    def test_wos_sekmeli_utf16(self):
        o = self.oku("savedrecs.txt", WOS_TAB, "utf-16")
        k = o["kayitlar"][0]
        self.assertEqual((o["bicim"], k["authors"], k["year"]), ("wos_sekmeli", ["Kim, A", "Lee, B"], 2025))
        self.ozet_yok(o)

    def test_wos_duz(self):
        o = self.oku("savedrecs.txt", WOS_DUZ)
        k = o["kayitlar"][0]
        self.assertEqual((o["bicim"], k["title"], k["authors"], k["pages"]),
                         ("wos_duz", "Algorithmic management and worker autonomy", ["Kim, A", "Lee, B"], "5-20"))
        self.ozet_yok(o)

    def test_taninmayan_ve_bos(self):
        with self.assertRaises(iceaktar.IceaktarmaHatasi):
            self.oku("x.txt", "rastgele metin")
        with self.assertRaises(iceaktar.IceaktarmaHatasi):
            self.oku("x.ris", "TY  - JOUR\nER  -\n")


class KesifDosyaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        kok = Path(self.tmp.name)
        self.work = kok / "work" / "2026-12-25_x"
        self.work.mkdir(parents=True)
        self.raw = kok / "raw"
        d = kok / "iceaktarim" / "konu-1" / "wos"
        d.mkdir(parents=True)
        (d / "a.ris").write_text(RIS, encoding="utf-8")
        (kok / "disarida.ris").write_text(RIS, encoding="utf-8")
        self.kok = kok

    def tearDown(self):
        self.tmp.cleanup()

    def sorgu(self, dosya):
        (self.work / "sorgular.toml").write_text(
            f'[[sorgu]]\nid = "W01"\nservis = "dosya"\ndosya = "{dosya}"\nveritabani = "wos"\nyil = [1990, 2026]\n',
            encoding="utf-8")

    def openalex(self, dois):
        w = {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.2307/249689", "title": "Task-technology fit",
             "publication_year": 1995, "abstract_inverted_index": {"Açık": [0], "özet": [1]}}
        resp = mock.Mock()
        return resp, [w]

    def test_dosya_kesfi_doi_ile_openalex(self):
        self.sorgu("iceaktarim/konu-1/wos/a.ris")
        with mock.patch.object(collect.sources, "openalex_by_dois", side_effect=self.openalex) as m:
            log = collect.discover(self.work, self.raw, "2026-12-25", "Europe/Istanbul", {"max_requests": 5})
        self.assertEqual(m.call_count, 1)
        e = log["sorgular"][0]
        self.assertEqual((e["dosya_kayit"], e["doi_eslesen"], e["yalniz_kunye"]), (2, 1, 1))
        aday = json.loads((self.work / "adaylar.json").read_text(encoding="utf-8"))
        self.assertEqual(len(aday), 2)
        acik = next(a for a in aday if a.get("doi") == "10.2307/249689")
        self.assertEqual((acik["abstract"], acik["dis_dizin"]), ("Açık özet", "wos"))
        self.assertNotIn("GIZLI", (self.work / "adaylar.json").read_text(encoding="utf-8"))
        # dosya raw/'a kopyalanmaz; yalnız OpenAlex yanıtı saklanır
        self.assertFalse(any("GIZLI" in f.read_text(encoding="utf-8", errors="ignore") for f in self.raw.rglob("*")
                             if f.is_file()))
        # ikinci keşif: dosya değişmedi -> ağ çağrısı yok
        with mock.patch.object(collect.sources, "openalex_by_dois", side_effect=self.openalex) as m2:
            log2 = collect.discover(self.work, self.raw, "2026-12-25", "Europe/Istanbul", {"max_requests": 5})
        self.assertEqual(m2.call_count, 0)
        self.assertIn("onbellek", log2["sorgular"][0])

    def test_iceaktarim_disindaki_dosya_okunmaz(self):
        self.sorgu("disarida.ris")
        log = collect.discover(self.work, self.raw, "2026-12-25", "Europe/Istanbul", {"max_requests": 5})
        self.assertIn("iceaktarim/", log["sorgular"][0]["hata"])

    def test_isci_konu_klasorundeki_dosyalari_sorguya_ekler(self):
        dosyalar = isci.iceaktarim_dosyalari(self.kok, {"konu_id": "konu-1"})
        self.assertEqual(dosyalar, [("iceaktarim/konu-1/wos/a.ris", "wos")])
        self.assertEqual(isci.iceaktarim_dosyalari(self.kok, {"konu_id": "../x"}), [])
        q = tomllib.loads(isci.sorgular_uret({"anahtar_en": "a; b", "anahtar_tr": "", "yil_araligi": [2020, 2026]},
                                             dosyalar))["sorgu"]
        w = next(x for x in q if x["id"] == "W01")
        self.assertEqual((w["servis"], w["dosya"], w["veritabani"], w["yil"]),
                         ("dosya", "iceaktarim/konu-1/wos/a.ris", "wos", [2020, 2026]))


if __name__ == "__main__":
    unittest.main()
