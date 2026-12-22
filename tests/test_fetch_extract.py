"""fetch-extract — yalnız geçici sentetik koşu/raw/PDF; ağ, DB ve gerçek koşu kullanılmaz."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ybs_asistan.fetch_extract import ExtractError, build_package
from ybs_asistan.synthesis import build_synthesis_task


def make_pdf(pages: list[str]) -> bytes:
    """Helvetica metinli, geçerli xref tablolu en küçük PDF (her sayfa bir metin satırı; boş dize = metinsiz)."""
    n = len(pages)
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>",
            3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"}
    kids = []
    for i, text in enumerate(pages):
        pid, cid = 4 + 2 * i, 5 + 2 * i
        kids.append(f"{pid} 0 R".encode())
        stream = (f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode() if text else b"")
        objs[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                     f"/Resources << /Font << /F1 3 0 R >> >> /Contents {cid} 0 R >>").encode()
        objs[cid] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    objs[2] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % n
    out, offs = bytearray(b"%PDF-1.4\n"), {}
    for k in sorted(objs):
        offs[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % offs[k] for k in sorted(objs))
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class FetchExtractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.raw, self.run, self.outs = root / "raw", root / "work" / "run", root / "cikti"
        for d in (self.raw / "2026-01-01", self.run, self.outs):
            d.mkdir(parents=True)
        self.pdfs = {
            # İlk sayfa künyeyi taşır (başlık + yazar): PDF kimliği assess ile aynı kuralla doğrulanır.
            "A10": make_pdf(["Sentetik Kaynak A10 - Deneme - Birinci sayfa SSBI metni", "", "Ucuncu sayfa bulgu"]),
            "A11": make_pdf(["Sentetik Kaynak A11 - Deneme - Alternatif konum metni"]),
            "A13": make_pdf(["Sentetik Kaynak A13 - Deneme - Onaysiz kaynak metni"]),
        }
        sk = {}
        for sid, body in self.pdfs.items():
            p = self.raw / "2026-01-01" / f"{sha(body)[:12]}_pdf_{sid}.pdf"
            p.write_bytes(body)
            rec = {"raw_path": str(p), "raw_sha256": sha(body)}
            sk[sid] = ({"alternatif_konumlar": [{"surum": "publishedVersion", "pdf_kimlik": rec}]}
                       if sid == "A11" else {"pdf_kimlik": rec})
        sk["A15"] = {"pdf_kimlik": {"url": "x", "durum": "indirme_basarisiz"}}   # başarısız kayıt = PDF yok
        cands = [{"aday_no": s, "title": f"Sentetik Kaynak {s}", "authors": ["Deneme, A."], "year": 2024,
                  "venue": "Sentetik Dergi", "doi": f"10.0000/{s.lower()}", "abstract": f"{s} sentetik ozet."}
                 for s in ("A10", "A11", "A12", "A13", "A14", "A15")]
        cands[4].pop("abstract")                                                  # A14: özet yok
        self.put("adaylar.json", cands)
        self.put("sayfa_kontrol.json", {"sayfalar": sk})
        self.put("onay.json", {"surum": 1, "kararlar": [
            {"aday_no": "A10", "durum": "kullanildi"},
            {"aday_no": "A11", "durum": "kullanildi_yalniz_baglam"},
            {"aday_no": "A12", "durum": "kullanildi_dusuk_guven"},
            {"aday_no": "A14", "durum": "kullanildi"},
            {"aday_no": "A15", "durum": "kullanildi"},
            {"aday_no": "A13", "durum": "cikarildi"}]})

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, data):
        (self.run / name).write_text(json.dumps(data), encoding="utf-8")

    def raw_hashes(self):
        return {p.name: sha(p.read_bytes()) for p in self.raw.rglob("*") if p.is_file()}

    def build(self, name="paket", **kw):
        return build_package(self.run, self.outs / name, self.raw, **kw)

    def fails(self, fragment, name="paket", **kw):
        with self.assertRaises(ExtractError) as cm:
            self.build(name, **kw)
        self.assertIn(fragment, str(cm.exception))
        self.assertEqual([p.name for p in self.outs.iterdir()], [])     # yarım paket kalmaz

    def test_package_accepted_and_raw_unchanged(self):
        before = self.raw_hashes()
        res = self.build()
        self.assertEqual(before, self.raw_hashes())
        pk = build_synthesis_task(res.out_dir)
        acc = {k: (v.access, v.durum) for k, v in pk.sources.items()}
        self.assertEqual(acc, {"A10": ("tam_metin", "kullanildi"),
                               "A11": ("tam_metin", "kullanildi_yalniz_baglam"),
                               "A12": ("yalnizca_ozet", "kullanildi_dusuk_guven"),
                               "A14": ("yalnizca_kunye", "kullanildi"),
                               "A15": ("yalnizca_ozet", "kullanildi")})
        self.assertEqual(pk.excluded, ("A13",))
        text = (res.out_dir / "metin" / "A10.txt").read_text(encoding="utf-8")
        self.assertIn("=== [PDF sayfa 1] ===", text)
        self.assertIn("=== [PDF sayfa 3] ===\nUcuncu sayfa bulgu", text)
        self.assertIn("(bu sayfada çıkarılabilir metin yok)", text)
        self.assertIn("basılı sayfa numarası değildir", text.splitlines()[0])
        self.assertTrue(any("A10" in n and "[2]" in n for n in res.notes))

    def test_kuram_kosu_tomldan_pakete_yazilir(self):
        self.assertNotIn("kuram", json.loads((self.build("kuramsiz").out_dir / "kaynaklar.json")
                                             .read_text(encoding="utf-8")))
        (self.run / "kosu.toml").write_text('baslik = "x"\n\n[kuram]\nad = "Kurumsal Kuram"\n', encoding="utf-8")
        res = self.build("kuramli")
        self.assertEqual(json.loads((res.out_dir / "kaynaklar.json").read_text(encoding="utf-8"))["kuram"],
                         "Kurumsal Kuram")
        pk = build_synthesis_task(res.out_dir)
        self.assertEqual(pk.kuram, "Kurumsal Kuram")
        self.assertIn("## Kuramsal çerçeve", pk.task.user)

    def test_soru_written_and_validated(self):
        res = self.build(soru="  Sentetik soru nedir?  ")
        data = json.loads((res.out_dir / "kaynaklar.json").read_text(encoding="utf-8"))
        self.assertEqual(data["soru"], "  Sentetik soru nedir?  ")       # olduğu gibi yazılır
        self.assertEqual(build_synthesis_task(res.out_dir).soru, "Sentetik soru nedir?")
        self.assertNotIn("soru", json.loads((self.build("soru_yok").out_dir / "kaynaklar.json")
                                            .read_text(encoding="utf-8")))  # verilmezse eski biçim
        for bad in ("", "iki\nsatır", "x" * 501, "<KAYNAK id=A10>"):
            with self.assertRaises(ExtractError) as cm:
                self.build("bozuk", soru=bad)
            self.assertIn("'soru'", str(cm.exception))
            self.assertFalse((self.outs / "bozuk").exists())             # geçersiz soruyla paket üretilmez

    def test_unapproved_and_excluded_not_taken(self):
        res = self.build()
        self.assertFalse((res.out_dir / "metin" / "A13.txt").exists())
        ids = {e["aday_no"] for e in json.loads((res.out_dir / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"]}
        self.assertNotIn("A01", ids)
        self.assertEqual(ids, {"A10", "A11", "A12", "A13", "A14", "A15"})

    def test_no_pdf_is_never_full_text(self):
        res = self.build()
        data = {e["aday_no"]: e for e in json.loads((res.out_dir / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"]}
        for sid in ("A12", "A14", "A15"):
            self.assertNotEqual(data[sid]["erisim_duzeyi"], "tam_metin")
            self.assertIn("PDF", data[sid]["erisim_gerekcesi"])
        self.assertNotIn("metin", data["A14"])

    def test_hash_mismatch(self):
        sk = json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        sk["sayfalar"]["A10"]["pdf_kimlik"]["raw_sha256"] = "0" * 64
        self.put("sayfa_kontrol.json", sk)
        self.fails("SHA-256 uyuşmuyor")

    def _replace_pdf(self, sid, body):
        sk = json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        p = self.raw / "2026-01-01" / f"bozuk_{sid}.pdf"
        p.write_bytes(body)
        sk["sayfalar"][sid]["pdf_kimlik"] = {"raw_path": str(p), "raw_sha256": sha(body)}
        self.put("sayfa_kontrol.json", sk)

    def test_broken_pdf(self):
        self._replace_pdf("A10", b"%PDF-1.4\nbu bir pdf degil")
        self.fails("A10")
        self._replace_pdf("A10", b"merhaba")
        self.fails("PDF imzası yok")

    def test_empty_extraction(self):
        self._replace_pdf("A10", make_pdf(["", ""]))
        self.fails("boş çıkarım")

    def test_missing_raw_file_and_outside_raw(self):
        (self.raw / "2026-01-01" / f"{sha(self.pdfs['A10'])[:12]}_pdf_A10.pdf").unlink()
        self.fails("bulunamadı")

    def test_outside_raw_rejected(self):
        p = Path(self.tmp.name) / "disari.pdf"
        p.write_bytes(self.pdfs["A10"])
        sk = json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        sk["sayfalar"]["A10"]["pdf_kimlik"]["raw_path"] = str(p)
        self.put("sayfa_kontrol.json", sk)
        self.fails("raw/ dışında")

    def test_multiple_pdfs_require_explicit_pick(self):
        sk = json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        other = make_pdf(["Sentetik Kaynak A10 - Deneme - ikinci surum"])       # aynı makalenin başka dosyası
        p = self.raw / "2026-01-01" / f"{sha(other)[:12]}_pdf_A10_alt.pdf"
        p.write_bytes(other)
        sk["sayfalar"]["A10"]["alternatif_konumlar"] = [{"pdf_kimlik": {"raw_path": str(p), "raw_sha256": sha(other)}}]
        self.put("sayfa_kontrol.json", sk)
        self.fails("birden çok farklı yerel PDF")
        self.fails("tam olarak birine", picks={"A10": "ffffffff"})
        self.fails("onaylı olmayan", picks={"A13": sha(self.pdfs["A13"])[:8]})
        res = self.build(picks={"A10": sha(self.pdfs["A10"])[:8]})
        self.assertIn("Birinci sayfa", (res.out_dir / "metin" / "A10.txt").read_text(encoding="utf-8"))

    def test_other_articles_pdf_is_not_counted_for_a10(self):
        """A11'in PDF'i A10 kaydına eklenirse kimlik doğrulanmaz: seçime girmez, tahmin gerektirmez."""
        sk = json.loads((self.run / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        a11 = sk["sayfalar"]["A11"]["alternatif_konumlar"][0]["pdf_kimlik"]
        sk["sayfalar"]["A10"]["alternatif_konumlar"] = [{"pdf_kimlik": a11}]
        self.put("sayfa_kontrol.json", sk)
        self.fails("kimliği doğrulanmamış", picks={"A10": sha(self.pdfs["A11"])[:8]})
        e = {x["aday_no"]: x for x in json.loads((self.build().out_dir / "kaynaklar.json").read_text(
            encoding="utf-8"))["kaynaklar"]}["A10"]
        self.assertEqual((e["erisim_duzeyi"], e["yerel_sha256"]), ("tam_metin", sha(self.pdfs["A10"])))
        sk["sayfalar"]["A10"] = {"pdf_kimlik": a11}                              # yalnız yanlış PDF
        self.put("sayfa_kontrol.json", sk)
        e = {x["aday_no"]: x for x in json.loads((self.build("p3").out_dir / "kaynaklar.json").read_text(
            encoding="utf-8"))["kaynaklar"]}["A10"]
        self.assertEqual(e["erisim_duzeyi"], "yalnizca_ozet")
        self.assertIn("kimliği doğrulanmadı", e["erisim_gerekcesi"])

    def test_never_overwrites(self):
        (self.outs / "paket").mkdir()
        (self.outs / "paket" / "kaynaklar.json").write_text("eski", encoding="utf-8")
        with self.assertRaises(ExtractError):
            self.build()
        self.assertEqual((self.outs / "paket" / "kaynaklar.json").read_text(encoding="utf-8"), "eski")
        with self.assertRaises(ExtractError):
            build_package(self.run, self.run / "paket", self.raw)          # koşu klasörü içine yazmaz
        self.assertFalse((self.run / "paket").exists())

    def test_invalid_approval(self):
        (self.run / "onay.json").unlink()
        self.fails("onay.json")


if __name__ == "__main__":
    unittest.main()
