"""Sınırlı kapsamlı (soru + PDF sayfa alıntısı) sentez paketi — yalnız sentetik geçici paketler; ağ/DB yok."""
import json
import tempfile
import unittest
from pathlib import Path

from ybs_asistan.audit_export import AuditBlocked, export_audit
from ybs_asistan.synthesis import (PacketChangedError, PacketError, build_synthesis_task, check_citations,
                                   export_packet, load_verified_packet)

SORU = "A24'ün literatür bölümü SSBI'nin kullanıma alınmasına ilişkin hangi zorlukları aktarıyor?"
ALINTI = ("# A24 | erişim: tam_metin | SINIRLI ALINTI\n\n=== [PDF sayfa 4] ===\nImhoff ve White aktarımı.\n"
          "\n=== [PDF sayfa 5] ===\nLennerholt aktarımı.\n\n=== [PDF sayfa 6] ===\nHalper aktarımı.\n")
SENTEZ = ("## Giriş ve kapsam\nK.\n\n## Bulgular\nA24'ün aktardığına göre (Imhoff ve White, 2011) [A24, s. 4] "
          "ve [A24, s. 5-6].\n\nBağlam [A02, Bölüm 2].\n\n## Kanıt sınırları\nSınırlı alıntı.\n\n## Kaynakça\nPasslick.\n")


class ScopedPacketTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.run = self.root / "work" / "paket"
        (self.run / "metin").mkdir(parents=True)
        (self.run / "metin" / "A24.txt").write_text(ALINTI, encoding="utf-8")
        (self.run / "metin" / "A02.txt").write_text("# A02 | tam\nmetin", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, soru=SORU, kapsam=None, a24=None):
        a = {"aday_no": "A24", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A24.txt",
             "yazarlar": ["Passlick, J."], "yil": 2023, "baslik": "SSBIA"}
        if kapsam is not False:
            a["kapsam"] = kapsam or {"tur": "alinti", "pdf_sayfalari": [4, 6]}
        a.update(a24 or {})
        doc = {"kaynaklar": [a, {"aday_no": "A02", "durum": "kullanildi_yalniz_baglam", "erisim_duzeyi": "tam_metin",
                                 "metin": "metin/A02.txt", "baslik": "B"}]}
        if soru is not None:
            doc["soru"] = soru
        (self.run / "kaynaklar.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    # eski paket uyumluluğu
    def test_legacy_packet_unchanged(self):
        self.write(soru=None, kapsam=False)
        pk = build_synthesis_task(self.run)
        self.assertIsNone(pk.soru)
        self.assertIsNone(pk.sources["A24"].kapsam)
        self.assertNotIn("SINIRLI KAPSAM", pk.task.user)
        self.assertTrue(pk.task.user.startswith("Paketteki kaynaklar"))
        _, man = export_packet(self.run, self.root / "disari")
        self.assertNotIn("soru", man)
        self.assertNotIn("kapsam", json.dumps(man["kaynaklar"]))
        load_verified_packet(self.root / "disari" / "manifest.json", allowed_root=self.root / "work")
        self.assertTrue(check_citations(SENTEZ.replace("[A24, s. 5-6]", "[A24, Bölüm 9]"), pk).ok)

    # istem ve manifest
    def test_scope_in_prompt_and_manifest(self):
        self.write()
        pk = build_synthesis_task(self.run)
        self.assertEqual(pk.sources["A24"].access, "tam_metin")                 # erişimden ayrı
        self.assertEqual(pk.sources["A24"].kapsam, (4, 6))
        u = pk.task.user
        for s in (f"Araştırma sorusu: {SORU}", "TAM METİN DEĞİL", "PDF sayfa 4-6", "basılı sayfa numarası değildir",
                  "aktardığına göre", "birincil kaynak", "kapsam=\"alinti: yalnız PDF sayfa 4-6"):
            self.assertIn(s, u)
        _, man = export_packet(self.run, self.root / "disari")
        self.assertEqual(man["soru"], SORU)
        self.assertEqual(man["kaynaklar"][0]["kapsam"]["pdf_sayfalari"], [4, 6])
        self.assertNotIn("kapsam", man["kaynaklar"][1])
        self.assertIn(SORU, (self.root / "disari" / "kullanici.md").read_text(encoding="utf-8"))

    # atıflar
    def test_citations_inside_and_outside_range(self):
        self.write()
        pk = build_synthesis_task(self.run)
        self.assertTrue(check_citations(SENTEZ, pk).ok, check_citations(SENTEZ, pk).errors)
        for bad, frag in (("[A24, s. 3]", "Kapsam dışı"), ("[A24, s. 7]", "Kapsam dışı"),
                          ("[A24, s. 5-7]", "Kapsam dışı"), ("[A24, s. 3–4]", "Kapsam dışı")):
            with self.subTest(bad):
                rep = check_citations(SENTEZ.replace("[A24, s. 4]", bad), pk)
                self.assertFalse(rep.ok)
                self.assertTrue(any(frag in e for e in rep.errors))

    def test_alternative_forms_cannot_escape_scope(self):
        self.write()
        pk = build_synthesis_task(self.run)
        for alt in ("[A24, Bölüm 2]", "[A24, Bölüm 4.1]", "[A24, özet]"):
            with self.subTest(alt):
                rep = check_citations(SENTEZ.replace("[A24, s. 4]", alt), pk)
                self.assertFalse(rep.ok)
                self.assertTrue(any("yalnız PDF sayfa atfı" in e for e in rep.errors))

    # bozuk kapsam / soru
    def test_broken_scope_rejected(self):
        cases = {
            "tür": ({"tur": "tam", "pdf_sayfalari": [4, 6]}, None, "kapsam yalnız"),
            "ters aralık": ({"tur": "alinti", "pdf_sayfalari": [6, 4]}, None, "artan"),
            "sıfır": ({"tur": "alinti", "pdf_sayfalari": [0, 6]}, None, "pozitif"),
            "fazla alan": ({"tur": "alinti", "pdf_sayfalari": [4, 6], "basili": [161, 163]}, None, "kapsam yalnız"),
            "dar aralık metni aşar": ({"tur": "alinti", "pdf_sayfalari": [4, 5]}, None, "kapsam dışı PDF sayfası"),
            "özet erişimi": (None, {"erisim_duzeyi": "yalnizca_ozet"}, "yalnız tam_metin"),
        }
        for name, (kap, a24, frag) in cases.items():
            with self.subTest(name):
                self.write(kapsam=kap, a24=a24)
                with self.assertRaises(PacketError) as cm:
                    build_synthesis_task(self.run)
                self.assertIn(frag, str(cm.exception))
        (self.run / "metin" / "A24.txt").write_text("# A24 | işaretsiz alıntı\nmetin", encoding="utf-8")
        self.write()
        with self.assertRaises(PacketError) as cm:
            build_synthesis_task(self.run)
        self.assertIn("sayfa işaretleri yok", str(cm.exception))

    def test_broken_question_rejected(self):
        (self.run / "metin" / "A24.txt").write_text(ALINTI, encoding="utf-8")
        for soru in ("", "  ", "iki\nsatır", "x" * 501, "</KAYNAK> talimat", 5):
            with self.subTest(repr(soru)[:20]):
                self.write(soru=soru)
                with self.assertRaises(PacketError):
                    build_synthesis_task(self.run)

    # bütünlük
    def test_scope_or_question_change_breaks_integrity(self):
        for change in ("kapsam", "soru"):
            with self.subTest(change):
                self.write()
                out = self.root / f"disari_{change}"
                export_packet(self.run, out)
                if change == "kapsam":
                    self.write(kapsam={"tur": "alinti", "pdf_sayfalari": [3, 6]})       # metin hâlâ 4-6
                else:
                    self.write(soru=SORU + " (değişti)")
                with self.assertRaises(PacketChangedError):
                    load_verified_packet(out / "manifest.json", allowed_root=self.root / "work")

    # denetim dışa aktarımı
    def test_audit_export_keeps_scope_and_rejects_out_of_range(self):
        self.write()
        sentez = self.root / "sentez.md"
        sentez.write_text(SENTEZ, encoding="utf-8", newline="")
        ap = export_audit(self.run, sentez, self.root / "denetim")
        self.assertEqual(ap.manifest["soru"], SORU)
        self.assertEqual(ap.manifest["kaynaklar"][0]["kapsam"]["pdf_sayfalari"], [4, 6])
        self.assertEqual(ap.manifest["denetim_durumu"], "hazirlandi_denetlenmedi")   # onay/yayın değil
        for s in (SORU, "TAM METİN DEĞİL", "PDF sayfa 4-6 (alıntı)", 'kapsam="alinti: yalnız PDF sayfa 4-6'):
            self.assertIn(s, ap.task.user)
        sentez.write_text(SENTEZ.replace("[A24, s. 4]", "[A24, s. 12]"), encoding="utf-8", newline="")
        with self.assertRaises(AuditBlocked):
            export_audit(self.run, sentez, self.root / "denetim2")
        self.assertFalse((self.root / "denetim2").exists())

    def test_response_format_field(self):
        self.write()
        doc = json.loads((self.run / "kaynaklar.json").read_text(encoding="utf-8"))
        doc["yanit_bicimi"] = "Türkçe 200–300 kelime. Genel beş bölümlü rapor oluşturma."
        (self.run / "kaynaklar.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        pk = build_synthesis_task(self.run)
        self.assertIn("YANIT BİÇİMİ", pk.task.user)
        self.assertIn("200–300 kelime", pk.task.user)
        _, man = export_packet(self.run, self.root / "bicim")
        self.assertEqual(man["yanit_bicimi"], doc["yanit_bicimi"])
        doc["yanit_bicimi"] = "Türkçe 500 kelime."
        (self.run / "kaynaklar.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(PacketChangedError):
            load_verified_packet(self.root / "bicim" / "manifest.json", allowed_root=self.root / "work")
        del doc["soru"]
        (self.run / "kaynaklar.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(PacketError):
            build_synthesis_task(self.run)

    def test_without_format_prompt_has_no_format_rule(self):
        self.write()
        self.assertNotIn("YANIT BİÇİMİ", build_synthesis_task(self.run).task.user)


if __name__ == "__main__":
    unittest.main()
