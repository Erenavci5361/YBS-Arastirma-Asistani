"""PDF kimlik kararı: check-pages/assess ve fetch-extract aynı PDF + aynı künye ile aynı erişim kararını verir.

Yalnız sentetik PDF ve geçici dizinler; ağ, DB ve gerçek makale kullanılmaz.
"""
import hashlib
import io
import json
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path

from ybs_asistan.discovery import assess
from ybs_asistan.fetch_extract import build_package

DOI = "10.9999/sentetik.2026.8"
REC = {"aday_no": "A61", "title": "Determinants of Continuance Intention to Use a Synthetic Clinic Record System",
       "authors": ["Ada Ornek"], "venue": "Synthetic Journal of Human Sciences", "issn": ["1234-5679"],
       "doi": DOI, "year": 2026, "abstract": "Sentetik ozet.", "is_oa": True}


def _kerned(line: str, kern: bool = True) -> str:
    """Yayıncı PDF'lerindeki gibi kerning'li TJ dizisi: her sözcük ortasından bölünür (ham baytta sözcük bütün değil)."""
    parts = []
    for w in line.replace("(", "[").replace(")", "]").split(" "):
        h = max(1, len(w) // 2)
        parts.append(f"({w[:h]}) -12 ({w[h:]} )" if kern and len(w) > 3 else f"({w} )")
    return "[" + " ".join(parts) + "] TJ T*"


def make_pdf(pages: list[list[str]], compress: bool = True, kern: bool = True) -> bytes:
    """Her sayfa satır listesi; içerik akışı varsayılan olarak FlateDecode ile sıkıştırılır."""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>",
            3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"}
    kids = []
    for i, lines in enumerate(pages):
        pid, cid = 4 + 2 * i, 5 + 2 * i
        kids.append(f"{pid} 0 R".encode())
        ops = "BT /F1 11 Tf 14 TL 72 740 Td " + " ".join(_kerned(ln, kern) for ln in lines) + " ET"
        raw = ops.encode("latin-1")
        stream, filt = (zlib.compress(raw), b" /Filter /FlateDecode") if compress else (raw, b"")
        objs[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                     f"/Resources << /Font << /F1 3 0 R >> >> /Contents {cid} 0 R >>").encode()
        objs[cid] = b"<< /Length %d%s >>\nstream\n" % (len(stream), filt) + stream + b"\nendstream"
    objs[2] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % len(pages)
    out, offs = bytearray(b"%PDF-1.4\n"), {}
    for k in sorted(objs):
        offs[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % offs[k] for k in sorted(objs))
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


# DOI'siz, başlığı iki satıra bölünmüş doğru belge (A61 deseni): başlık + yazar + dergi + ISSN ilk sayfada.
RIGHT_NO_DOI = make_pdf([
    ["Synthetic Journal of Human Sciences Vol 18 No 1 (2026) 76-85", "pISSN: 1234 - 5679",
     "Determinants of Continuance Intention to Use a Synthetic", "Clinic Record System", "Ada Ornek*",
     "Abstract Purpose: a synthetic study."],
    ["Methods and results of the synthetic study."],
])
# Kimliği belirsiz: geçerli, metni çıkarılabilen PDF; künyeyle eşleşen hiçbir öğe yok.
UNKNOWN = make_pdf([["Annual activity report", "Unrelated text only."], ["More unrelated text."]])
# Yanlış makale: kendi DOI'si ve başlığı ilk sayfada; bizim DOI yalnız kaynakçada.
WRONG = make_pdf([
    ["Another Journal 2025 doi: 10.5555/baska.makale.1", "A Different Study of Something Else", "Bob Baska"],
    ["References", f"Ornek, A. (2026). Determinants of continuance intention. https://doi.org/{DOI}"],
])
# Doğru belge, DOI ilk sayfada ve başlık satıra bölünmüş.
RIGHT_WITH_DOI = make_pdf([
    [f"doi: {DOI}", "Determinants of Continuance Intention to Use", "a Synthetic Clinic Record System",
     "Ada Ornek"],
])


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class Pilot:
    """Geçici koşu: adaylar.json + sayfa_kontrol.json (yalnız raw_path/sha/imza; eski kayıt biçimi) + onay.json."""

    def __init__(self, root: Path, body: bytes, legacy_flags: dict | None = None, extra: dict | None = None):
        self.raw, self.run, self.outs = root / "raw", root / "work" / "run", root / "cikti"
        for d in (self.raw / "2026-01-01", self.run, self.outs):
            d.mkdir(parents=True)
        p = self.raw / "2026-01-01" / f"{sha(body)[:12]}_pdf_A61.pdf"
        p.write_bytes(body)
        pk = {"url": "https://yayinci.example/download/1", "http": 200, "content_type": "application/pdf",
              "durum": "indirildi", "raw_path": str(p), "raw_sha256": sha(body), "pdf_imza": True,
              "doi_pdfde": False, "doi_konumu": None, "baslik_kelimeleri_pdfde": False, "boyut": len(body)}
        pk.update(legacy_flags or {})
        pk.update(extra or {})
        self.page = {"pdf_kimlik": pk, "makale_sayfasi": {"http": 200}}
        (self.run / "adaylar.json").write_text(json.dumps([REC]), encoding="utf-8")
        (self.run / "sayfa_kontrol.json").write_text(json.dumps({"sayfalar": {"A61": self.page}}), encoding="utf-8")
        (self.run / "onay.json").write_text(json.dumps(
            {"surum": 1, "kararlar": [{"aday_no": "A61", "durum": "kullanildi"}]}), encoding="utf-8")

    def assess_level(self) -> dict:
        return assess.access(REC, self.page, "baslik_ozet", raw_root=self.raw)

    def extract_entry(self, name="paket") -> dict:
        res = build_package(self.run, self.outs / name, self.raw)
        return {e["aday_no"]: e for e in json.loads((res.out_dir / "kaynaklar.json").read_text(encoding="utf-8"))
                ["kaynaklar"]}["A61"]


class ConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def pilot(self, body, **kw) -> Pilot:
        self.n += 1
        return Pilot(Path(self.tmp.name) / f"p{self.n}", body, **kw)

    def both(self, body, **kw):
        p = self.pilot(body, **kw)
        return p.assess_level(), p.extract_entry()

    def test_raw_bytes_hide_title_reproduces_pilot_gap(self):
        """A61 deseni: ham baytta ne DOI ne başlık var (sıkıştırılmış akış), eski bayraklar False."""
        self.assertNotIn(b"Determinants", RIGHT_NO_DOI)
        self.assertNotIn(DOI.encode(), RIGHT_NO_DOI)

    def test_right_document_without_doi_and_split_title(self):
        a, e = self.both(RIGHT_NO_DOI)
        self.assertEqual(a["duzey"], "tam_metin")
        self.assertEqual(e["erisim_duzeyi"], "tam_metin")
        self.assertIn("başlık", a["eslesme"])
        self.assertIn("başlık", e["erisim_gerekcesi"])
        self.assertNotIn("DOI", a["eslesme"].split("(")[0])          # DOI dayanak değil

    def test_right_document_with_doi_on_first_page(self):
        a, e = self.both(RIGHT_WITH_DOI)
        self.assertEqual((a["duzey"], e["erisim_duzeyi"]), ("tam_metin", "tam_metin"))
        self.assertIn("DOI", a["eslesme"])

    def test_unknown_identity_is_not_full_text(self):
        a, e = self.both(UNKNOWN)
        self.assertEqual((a["duzey"], e["erisim_duzeyi"]), ("yalnizca_ozet", "yalnizca_ozet"))
        self.assertIn("kimliği doğrulanmadı", e["erisim_gerekcesi"])
        self.assertIn("kimliği doğrulanmadı", a["not"])

    def test_wrong_article_with_our_doi_only_in_references(self):
        # Eski ham-bayt bayrağı True olsa da (DOI yalnız kaynakçada) kimlik kabul edilmez.
        a, e = self.both(WRONG, legacy_flags={"doi_pdfde": True, "doi_konumu": "sıkıştırılmış PDF akışı"})
        self.assertEqual((a["duzey"], e["erisim_duzeyi"]), ("yalnizca_ozet", "yalnizca_ozet"))
        self.assertIn("uyuşmuyor", e["erisim_gerekcesi"])

    def test_http_200_signature_and_text_are_not_identity(self):
        p = self.pilot(UNKNOWN)
        self.assertEqual(p.page["pdf_kimlik"]["http"], 200)
        self.assertTrue(p.page["pdf_kimlik"]["pdf_imza"])
        self.assertNotEqual(p.assess_level()["duzey"], "tam_metin")

    def test_without_raw_root_legacy_flags_still_decide(self):
        """raw/ okunamıyorsa (eski çağrı biçimi) karar eski ham-bayt bayraklarıyla verilir; kayıt bozulmaz."""
        p = self.pilot(UNKNOWN, legacy_flags={"baslik_kelimeleri_pdfde": True})
        self.assertEqual(assess.access(REC, p.page, "baslik_ozet")["duzey"], "tam_metin")
        p2 = self.pilot(UNKNOWN)
        self.assertEqual(assess.access(REC, p2.page, "baslik_ozet")["duzey"], "yalnizca_ozet")

    def test_stored_text_evidence_used_when_file_unavailable(self):
        p = self.pilot(UNKNOWN, extra={"metin_kimlik": {"surum": 1, "karar": "dogrulandi",
                                                        "dayanak": ["başlık ilk sayfada", "yazar ilk sayfada"]}})
        self.assertEqual(assess.access(REC, p.page, "baslik_ozet")["duzey"], "tam_metin")
        # Dosya okunabildiğinde dosyadan yeniden hesaplanır; saklı kanıt dosyayla çelişemez.
        self.assertEqual(p.assess_level()["duzey"], "yalnizca_ozet")


class CheckPagesEvidenceTest(unittest.TestCase):
    def test_fetch_pdf_records_text_identity(self):
        from ybs_asistan.discovery import http, pagecheck
        with tempfile.TemporaryDirectory() as d:
            orig = http.get
            http.get = lambda *a, **k: type("R", (), {"status": 200, "url": a[0], "body": RIGHT_NO_DOI,
                                                      "headers": {"content-type": "application/pdf"}})()
            try:
                res, body = pagecheck.fetch_pdf("https://yayinci.example/d/1", Path(d) / "raw", "2026-01-01",
                                                "pdf_A61.pdf", "t", REC)
            finally:
                http.get = orig
        self.assertEqual(res["durum"], "indirildi")
        self.assertFalse(res["doi_pdfde"] or res["baslik_kelimeleri_pdfde"])   # eski ham-bayt araması bulamaz
        self.assertEqual(res["metin_kimlik"]["karar"], "dogrulandi")
        page = {"pdf_kimlik": res, "makale_sayfasi": {}}
        self.assertEqual(assess.access(REC, page, "baslik_ozet")["duzey"], "tam_metin")


class LegacyCliTest(unittest.TestCase):
    """Eski sayfa_kontrol.json (metin_kimlik yok) ile CLI: assess ve fetch-extract aynı kararı verir."""

    def _cli(self, root: Path, *argv) -> tuple[int, str]:
        import os
        from ybs_asistan import cli
        old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(root)
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                code = cli.main(list(argv))
        finally:
            if old is None:
                os.environ.pop("YBS_HOME")
            else:
                os.environ["YBS_HOME"] = old
        return code, buf.getvalue()

    def _setup(self, root: Path, body: bytes) -> Path:
        import shutil
        shutil.copytree(Path(__file__).resolve().parents[1] / "config", root / "config")
        code, out = self._cli(root, "new-run", "--title", "Sentetik konu", "--slug", "sentetik", "--date", "2026-01-01")
        self.assertEqual(code, 0, out)
        work = root / "work" / "2026-01-01_sentetik"
        rawp = root / "raw" / "2026-01-01" / f"{sha(body)[:12]}_pdf_A61.pdf"
        rawp.parent.mkdir(parents=True, exist_ok=True)
        rawp.write_bytes(body)
        pk = {"url": "u", "http": 200, "durum": "indirildi", "raw_path": str(rawp), "raw_sha256": sha(body),
              "pdf_imza": True, "doi_pdfde": False, "baslik_kelimeleri_pdfde": False}
        (work / "adaylar.json").write_text(json.dumps([REC]), encoding="utf-8")
        (work / "uygunluk.json").write_text(json.dumps({"kayitlar": {"A61": {
            "uygunluk": "yuksek", "grup": "dogrudan_ssbi", "dayanak": "baslik_ozet"}}}), encoding="utf-8")
        (work / "sayfa_kontrol.json").write_text(json.dumps(
            {"sayfalar": {"A61": {"pdf_kimlik": pk, "makale_sayfasi": {"http": 200}}}, "dergiler": {}}),
            encoding="utf-8")
        (work / "onay.json").write_text(json.dumps(
            {"surum": 1, "kararlar": [{"aday_no": "A61", "durum": "kullanildi"}]}), encoding="utf-8")
        return work

    def test_legacy_record_cli_consistent(self):
        for body, want in ((RIGHT_NO_DOI, "tam_metin"), (UNKNOWN, "yalnizca_ozet")):
            with self.subTest(want=want), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                work = self._setup(root, body)
                sk_before = (work / "sayfa_kontrol.json").read_bytes()
                code, out = self._cli(root, "assess", "1")
                self.assertEqual(code, 0, out)
                ev = json.loads((work / "degerlendirme.json").read_text(encoding="utf-8"))["kayitlar"]["A61"]
                self.assertEqual(ev["erisim"]["duzey"], want)
                self.assertEqual(sk_before, (work / "sayfa_kontrol.json").read_bytes())   # eski kayıt yazılmaz
                code, out = self._cli(root, "fetch-extract", work.name, "--out", str(root / "paket"))
                self.assertEqual(code, 0, out)
                e = json.loads((root / "paket" / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"][0]
                self.assertEqual(e["erisim_duzeyi"], want)


# Ham baytta da okunabilen (sıkıştırmasız, kerning'siz) sürümler: eski ham-bayt bayrakları True olur.
PLAIN_RIGHT = make_pdf([["Synthetic Journal of Human Sciences", "Determinants of Continuance Intention to Use a",
                         "Synthetic Clinic Record System", "Ada Ornek"]], compress=False, kern=False)
PLAIN_WRONG = make_pdf([["Another Journal doi: 10.5555/baska.makale.1", "A Different Study of Something Else",
                         "Bob Baska"], ["References", f"https://doi.org/{DOI}"]], compress=False, kern=False)


class _Resp:
    def __init__(self, url, body):
        self.url, self.status, self.body = url, 200, body
        self.headers = {"content-type": "application/pdf"}


class DirectPdfCliTest(LegacyCliTest):
    """Makale URL'si doğrudan PDF döndürür (citation_pdf_url / oa_pdf_url yok); aynı koşuda check-pages,
    assess ve fetch-extract CLI adımları. Ağ yok: http.get sahte yanıt döndürür."""

    LANDING = "https://yayinci.example/makale/1"

    def _run(self, body: bytes):
        from ybs_asistan.discovery import http
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        work = self._setup(root, body)
        (work / "sayfa_kontrol.json").unlink()                             # yeni koşu: kayıt check-pages'ten
        (work / "adaylar.json").write_text(json.dumps([dict(REC, landing_url=self.LANDING)]), encoding="utf-8")
        orig, calls = http.get, []
        http.get = lambda url, **k: calls.append(url) or _Resp(url, body)
        try:
            code, out = self._cli(root, "check-pages", "1", "--ids", "A61")
        finally:
            http.get = orig
        self.assertEqual((code, calls), (0, [self.LANDING]), out)
        pk = json.loads((work / "sayfa_kontrol.json").read_text(encoding="utf-8"))["sayfalar"]["A61"]["pdf_kimlik"]
        return root, work, pk

    def _steps(self, root: Path, work: Path):
        code, out = self._cli(root, "assess", "1")
        self.assertEqual(code, 0, out)
        er = json.loads((work / "degerlendirme.json").read_text(encoding="utf-8"))["kayitlar"]["A61"]["erisim"]
        n = len(list(root.glob("paket*")))
        code, out = self._cli(root, "fetch-extract", work.name, "--out", str(root / f"paket{n}"))
        fx = (json.loads((root / f"paket{n}" / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"][0]
              ["erisim_duzeyi"] if code == 0 else f"HATA: {out.strip()}")
        return er, fx

    def test_direct_pdf_record_has_local_file_and_evidence(self):
        root, work, pk = self._run(PLAIN_RIGHT)
        for k in ("raw_path", "raw_sha256", "pdf_imza", "metin_kimlik", "durum"):
            self.assertIn(k, pk)
        self.assertEqual((pk["durum"], pk["pdf_imza"], pk["metin_kimlik"]["karar"]), ("indirildi", True, "dogrulandi"))
        self.assertEqual(sha(Path(pk["raw_path"]).read_bytes()), pk["raw_sha256"])
        self.assertEqual(Path(pk["raw_path"]).read_bytes(), PLAIN_RIGHT)

    def test_direct_pdf_right_document_both_full_text(self):
        er, fx = self._steps(*self._run(PLAIN_RIGHT)[:2])
        self.assertEqual((er["duzey"], fx), ("tam_metin", "tam_metin"))

    def test_direct_pdf_wrong_document_never_full_text(self):
        root, work, pk = self._run(PLAIN_WRONG)
        self.assertTrue(pk["doi_pdfde"])                       # eski ham-bayt araması kaynakçadaki DOI'yi bulur
        er, fx = self._steps(root, work)
        self.assertEqual((er["duzey"], fx), ("yalnizca_ozet", "yalnizca_ozet"))

    def test_direct_pdf_split_title_without_doi(self):
        er, fx = self._steps(*self._run(RIGHT_NO_DOI)[:2])
        self.assertEqual((er["duzey"], fx), ("tam_metin", "tam_metin"))

    # ---- eski kayıtlar (yerinde değiştirilmez): kimlik kanıtı ile dosyanın kullanılabilirliği ayrı
    def _legacy(self, body: bytes, **pk_over):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        work = self._setup(root, body)
        sk = json.loads((work / "sayfa_kontrol.json").read_text(encoding="utf-8"))
        pk = sk["sayfalar"]["A61"]["pdf_kimlik"]
        for k, v in pk_over.items():
            if v is None:
                pk.pop(k, None)
            else:
                pk[k] = str(root / "raw" / "2026-01-01" / "silinmis.pdf") if v == "RAW_ICINDE_YOK" else v
        (work / "sayfa_kontrol.json").write_text(json.dumps(sk), encoding="utf-8")
        before = (work / "sayfa_kontrol.json").read_bytes()
        er, fx = self._steps(root, work)
        self.assertEqual(before, (work / "sayfa_kontrol.json").read_bytes())
        return er, fx

    def test_legacy_direct_record_without_raw_path(self):
        """Eski doğrudan-PDF kaydı: raw_path yok, ham-bayt bayrağı ve saklı kanıt 'doğrulandı'."""
        er, fx = self._legacy(PLAIN_RIGHT, raw_path=None, raw_sha256=None, durum=None, doi_pdfde=True,
                              metin_kimlik={"surum": 1, "karar": "dogrulandi", "dayanak": ["başlık ilk sayfada"]})
        self.assertEqual((er["duzey"], fx), ("yalnizca_ozet", "yalnizca_ozet"))
        self.assertIn("raw_path yok", er["not"])

    def test_legacy_record_local_file_missing(self):
        er, fx = self._legacy(PLAIN_RIGHT, raw_path="RAW_ICINDE_YOK", doi_pdfde=True,
                              metin_kimlik={"surum": 1, "karar": "dogrulandi", "dayanak": ["başlık ilk sayfada"]})
        self.assertEqual(er["duzey"], "yalnizca_ozet")
        self.assertIn("yerel PDF kullanılamıyor", er["not"])
        self.assertTrue(fx.startswith("HATA") and "bulunamadı" in fx, fx)    # fetch-extract sessiz düşürmez

    def test_legacy_record_without_pdf_imza(self):
        """fetch-extract sözleşmesi raw_path + raw_sha256 ister; pdf_imza alanı olmayan kayıt da aynı karar."""
        for body, want in ((PLAIN_RIGHT, "tam_metin"), (UNKNOWN, "yalnizca_ozet")):
            with self.subTest(want=want):
                er, fx = self._legacy(body, pdf_imza=None, doi_pdfde=None, baslik_kelimeleri_pdfde=None)
                self.assertEqual((er["duzey"], fx), (want, want))


if __name__ == "__main__":
    unittest.main()
