"""v2 eleme altyapısı — ağ yok: sabit kimlik, çelişki saklama, geri açma, sayfa/PDF kontrolü, kural motoru."""
import json
import os
import stat
import tempfile
import unittest
import zlib
from pathlib import Path

from ybs_asistan import db
from ybs_asistan.discovery import assess, collect, http, pagecheck
from ybs_asistan.stages import Stage

from test_discovery import fake_response, oa_work


def _unlock(raw: Path):
    for p in raw.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)


class StableIdTest(unittest.TestCase):
    def _run(self, work, raw, results_by_call, toml):
        calls = []

        def fake_get(url, **kw):
            calls.append(url)
            return fake_response({"meta": {"count": 9, "cost_usd": 0.001}, "results": results_by_call[len(calls) - 1]})

        orig, http.get = http.get, fake_get
        try:
            (work / "sorgular.toml").write_text(toml, encoding="utf-8")
            collect.discover(work, raw, "2026-11-15", "Europe/Istanbul", {"max_requests": 5})
        finally:
            http.get = orig
        return {c["title"]: c["aday_no"] for c in json.loads((work / "adaylar.json").read_text(encoding="utf-8"))}

    def test_ids_survive_reordering_and_dropouts(self):
        q = '[[sorgu]]\nid="Q01"\nservis="openalex"\ndil="en"\nifade="a"\nyil=[2015,2026]\nadet={n}\n'
        with tempfile.TemporaryDirectory() as d:
            work, raw = Path(d) / "w", Path(d) / "raw"
            work.mkdir()
            first = self._run(work, raw, [[oa_work("10.1/a", "Alpha"), oa_work("10.1/b", "Beta")]], q.format(n=25))
            self.assertEqual(first, {"Alpha": "A01", "Beta": "A02"})
            # Girdi değişti (adet), sonuç sırası tersine döndü, Alpha artık dönmüyor, yeni kayıt geldi
            second = self._run(work, raw, [[oa_work("10.1/c", "Gamma"), oa_work("10.1/b", "Beta")]], q.format(n=100))
            self.assertEqual(second["Beta"], "A02")       # kimlik değişmedi
            self.assertEqual(second["Gamma"], "A03")      # yeni kimlik, eski kimlik yeniden kullanılmadı
            self.assertEqual(second["Alpha"], "A01")      # önceki sürümün ham yanıtından korunuyor
            cands = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
            alpha = next(c for c in cands if c["title"] == "Alpha")
            self.assertTrue(all("@onceki" in f["sorgu"] for f in alpha["found_via"]))
            log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
            self.assertEqual(len(log["onceki_sorgular"]), 1)
            _unlock(raw)


class ConflictTest(unittest.TestCase):
    def test_conflicting_fields_are_kept_apart(self):
        base = {"title": "Alpha", "venue": "J. One", "year": 2020, "abstract": None, "kaynak_servis": "openalex"}
        extra = {"title": "Alpha", "venue": "Other Journal", "year": 2021, "abstract": "x", "kaynak_servis": "crossref",
                 "found_via": [{"sorgu": "Q08", "sira": 1}]}
        collect._merge(base, extra)
        self.assertEqual(base["venue"], "J. One")       # üzerine yazılmadı
        self.assertEqual(base["abstract"], "x")         # boş alan dolduruldu, kaynağı yazıldı
        self.assertEqual(base["alan_kaynagi"]["abstract"], "crossref (Q08)")
        self.assertEqual({c["alan"] for c in base["celiskiler"]}, {"venue", "year"})
        same = {"title": "Alpha", "venue": "J &amp; One", "kaynak_servis": "crossref", "found_via": [{"sorgu": "Q9"}]}
        b2 = {"title": "Alpha", "venue": "J and One"}
        collect._merge(b2, same)
        self.assertNotIn("celiskiler", b2)              # &amp; / and farkı çelişki değil


class ReopenTest(unittest.TestCase):
    def test_reopen_only_before_approval(self):
        with tempfile.TemporaryDirectory() as d:
            with db.session(Path(d) / "s.sqlite3") as c:
                db.init_db(c)
                tid = db.upsert_topic(c, "t", "T")
                rid = db.create_run(c, tid, "2026-11-15", Path(d))
                for st in (Stage.PLANNED, Stage.SEARCHED, Stage.SCREENED):
                    db.complete_stage(c, rid, st)
                with self.assertRaises(ValueError):
                    db.reopen_run(c, rid, Stage.PLANNED, "")          # gerekçesiz olmaz
                db.reopen_run(c, rid, Stage.PLANNED, "kaynak seçimi onaylanmadı")
                self.assertEqual(c.execute("SELECT stage FROM runs WHERE id=?", (rid,)).fetchone()["stage"], "planned")
                ev = c.execute("SELECT event, note FROM stage_log WHERE run_id=? ORDER BY id DESC", (rid,)).fetchone()
                self.assertEqual(ev["event"], "reopened")
                for st in (Stage.SEARCHED, Stage.SCREENED, Stage.APPROVED):
                    db.complete_stage(c, rid, st)
                with self.assertRaises(ValueError):
                    db.reopen_run(c, rid, Stage.SEARCHED, "onaydan sonra")  # onaylanmış koşu geri açılmaz


class PageCheckTest(unittest.TestCase):
    HTML = b"""<html><head><meta name="citation_title" content="Alpha Study of SSBI">
    <meta name="citation_doi" content="10.1/ABC"><meta name="citation_pdf_url" content="/a.pdf"></head><body>
    <h1>Peer Review | Some Journal</h1>
    <p>Peer Review | Journal of Things | Open Access</p>
    <p>All manuscripts submitted to the journal undergo a double-blind peer review by at least two independent reviewers.</p>
    <a href="/peer-review-policy">Peer review policy</a><script>ignore me peer review</script></body></html>"""

    def test_match_snippets_and_links(self):
        page = pagecheck.parse(self.HTML, "text/html; charset=utf-8")
        rec = {"doi": "10.1/abc", "title": "Alpha study of SSBI"}
        m = pagecheck.article_match(page, rec)
        self.assertTrue(m["eslesir"] and m["doi_eslesir"])
        snips = pagecheck.peer_snippets(page)
        self.assertEqual(len(snips), 1)                        # başlık/menü satırları elendi
        self.assertIn("double-blind", snips[0])
        self.assertEqual(pagecheck.policy_links(page, "https://j.example/art/1"), ["https://j.example/peer-review-policy"])
        self.assertFalse(pagecheck.fulltext_markers(page)["html_tam_metin"])   # açılış sayfası tam metin değil

    def test_pdf_identity_in_compressed_stream(self):
        stream = zlib.compress(b"BT (doi: 10.1/ABC) Tj ET")
        pdf = b"%PDF-1.7\n1 0 obj<<>>stream\n" + stream + b"\nendstream\nendobj\n%%EOF"
        r = pagecheck.pdf_identity(pdf, {"doi": "10.1/abc", "title": "x"})
        self.assertTrue(r["pdf_imza"] and r["doi_pdfde"])
        self.assertEqual(r["doi_konumu"], "sıkıştırılmış PDF akışı")
        self.assertFalse(pagecheck.pdf_identity(b"%PDF-1.7 nothing", {"doi": "10.1/abc", "title": "x"})["doi_pdfde"])


class AltLocationPreserveTest(unittest.TestCase):
    def test_recheck_without_locations_keeps_previous_results(self):
        from ybs_asistan.discovery import pages
        with tempfile.TemporaryDirectory() as d:
            work, raw = Path(d) / "w", Path(d) / "raw"
            work.mkdir()
            (work / "adaylar.json").write_text(json.dumps([{"aday_no": "A01", "title": "T", "issn": []}]), encoding="utf-8")
            prev_alt = [{"kaynak": "Depo", "kontrol_tarihi": "2026-11-15T18:25:38+03:00", "pdf_kimlik": {"doi_pdfde": True}}]
            (work / "sayfa_kontrol.json").write_text(json.dumps(
                {"sayfalar": {"A01": {"alternatif_konumlar": prev_alt}}, "dergiler": {}, "url_onbellek": {}}), encoding="utf-8")
            orig = http.get
            http.get = lambda *a, **k: (_ for _ in ()).throw(AssertionError("ağ çağrısı olmamalı"))
            try:
                sk = pages.check_pages(work, raw, "2026-11-15", "Europe/Istanbul", {"A01"}, locations=False)
            finally:
                http.get = orig
            self.assertEqual(sk["sayfalar"]["A01"]["alternatif_konumlar"], prev_alt)   # silinmedi, tarih korundu


class PdfDownloadTest(unittest.TestCase):
    GOOD = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\nstartxref\n0\n%%EOF\n"

    def _fetch(self, body, headers=None, max_bytes=1000):
        def fake_get(url, **kw):
            data = body[:kw["max_bytes"]] if kw.get("max_bytes") else body   # gerçek istemci gibi kesilir
            return http.Response(url, 200, headers or {"content-type": "application/pdf"}, data, 0.01)
        orig, http.get = http.get, fake_get
        try:
            with tempfile.TemporaryDirectory() as d:
                raw = Path(d) / "raw"
                res, out = pagecheck.fetch_pdf("https://x/a.pdf", raw, "2026-11-15", "a.pdf", "t", max_bytes=max_bytes)
                stored = [p for p in raw.rglob("*") if p.is_file()] if raw.exists() else []
                _unlock(raw) if raw.exists() else None
                return res, out, stored
        finally:
            http.get = orig

    def test_size_limit_is_not_silent_success(self):
        res, out, stored = self._fetch(self.GOOD + b"x" * 5000, max_bytes=1000)
        self.assertEqual(res["durum"], "boyut_siniri_asildi")
        self.assertIsNone(out)
        self.assertEqual(stored, [])                       # kesik dosya raw/'a yazılmadı

    def test_truncated_pdf_is_rejected(self):
        truncated = self.GOOD[:-20]                        # %%EOF ve startxref yok
        res, out, stored = self._fetch(truncated)
        self.assertEqual(res["durum"], "pdf_dogrulamasi_basarisiz")
        self.assertIn("%%EOF", res["hata"])
        self.assertEqual(stored, [])
        res, _, stored = self._fetch(truncated, {"content-type": "application/pdf", "content-length": "999"})
        self.assertEqual(res["durum"], "indirme_basarisiz")   # Content-Length uyuşmazlığı = eksik indirme
        self.assertEqual(stored, [])

    @staticmethod
    def _real_pdf() -> bytes:
        import io
        import pypdf                                       # zorunlu bağımlılık: yoksa test HATA verir, atlanmaz
        w = pypdf.PdfWriter()
        w.add_blank_page(width=100, height=100)
        buf = io.BytesIO()
        w.write(buf)
        return buf.getvalue()

    def test_valid_pdf_is_stored_with_real_parser(self):
        import pypdf
        res, out, stored = self._fetch(self._real_pdf())
        self.assertEqual(res["durum"], "indirildi")
        self.assertEqual(res["ayristirici"], f"pypdf {pypdf.__version__}: 1 sayfa açıldı")   # gerçek ayrıştırıcı
        self.assertEqual(len(stored), 1)
        self.assertIn("kusursuz kanıtı değildir", res["not"])

    def test_structurally_ok_but_unparseable_pdf_is_rejected(self):
        res, out, stored = self._fetch(self.GOOD)          # imza/%%EOF/startxref var, /Root yok
        self.assertEqual(res["durum"], "pdf_dogrulamasi_basarisiz")
        self.assertIn("pypdf açamadı", res["hata"])
        self.assertIsNone(out)
        self.assertEqual(stored, [])

    def test_missing_parser_is_not_silent_success(self):
        import sys
        saved = sys.modules.get("pypdf")
        sys.modules["pypdf"] = None                        # import pypdf -> ImportError
        try:
            ok, problems, note = pagecheck.validate_pdf(self.GOOD)
            res, out, stored = self._fetch(self.GOOD)
        finally:
            if saved is not None:
                sys.modules["pypdf"] = saved
            else:
                sys.modules.pop("pypdf", None)
        self.assertFalse(ok)
        self.assertEqual(note, pagecheck.NO_PARSER)
        self.assertEqual(res["durum"], "ayristirici_dogrulamasi_yok")
        self.assertIn("ayrıştırıcı doğrulaması yapılamadı", res["hata"])
        self.assertIsNone(out)
        self.assertEqual(stored, [])                       # doğrulanmamış dosya raw/'a yazılmadı
        page = {"pdf_kimlik": dict(res, pdf_imza=True, doi_pdfde=True), "makale_sayfasi": {}}
        acc = assess.access({"is_oa": True}, page, "baslik_ozet")
        self.assertNotEqual(acc["duzey"], "tam_metin")

    def test_invalid_marked_pdf_is_not_full_text(self):
        page = {"pdf_kimlik": {"pdf_imza": True, "doi_pdfde": True, "durum": "pdf_dogrulamasi_basarisiz",
                               "gecersiz": True, "url": "u"}, "makale_sayfasi": {}}
        self.assertNotEqual(assess.access({"is_oa": True}, page, "baslik_ozet")["duzey"], "tam_metin")


class AssessRuleTest(unittest.TestCase):
    def test_source_type_and_rules(self):
        rec = {"landing_url": "https://aisel.aisnet.org/ecis2026/x/5", "venue": "Journal of the Association for Information Systems"}
        st, why = assess.source_type(rec, {})
        self.assertEqual(st, "konferans_bildirisi")
        self.assertIn("yanlışlıkla", why)
        hk_self = {"durum": "dogrulandi", "dayanaklar": [{"tur": "dergi_politikasi"}]}
        hk_idx = {"durum": "dolayli", "dayanaklar": [{"tur": "dizin"}]}
        u = lambda g, l, d="baslik_ozet": {"grup": g, "uygunluk": l, "dayanak": d}
        self.assertEqual(assess.suggest(u("dogrudan_ssbi", "yuksek", "yalniz_baslik"), "dergi_makalesi", hk_idx)[1], "K2")
        self.assertEqual(assess.suggest(u("dogrudan_ssbi", "yuksek"), "konferans_bildirisi", hk_idx), ("insana_sor", "K4"))
        self.assertEqual(assess.suggest(u("dogrudan_ssbi", "orta"), "dergi_makalesi", hk_self), ("insana_sor", "K5b"))
        self.assertEqual(assess.suggest(u("dogrudan_ssbi", "orta"), "dergi_makalesi", hk_idx), ("dahil", "K5"))
        self.assertEqual(assess.suggest(u("genel_bi", "orta"), "dergi_makalesi", hk_idx), ("insana_sor", "K5"))
        self.assertEqual(assess.suggest(u("genel_bi", "dusuk"), "dergi_makalesi", hk_idx), ("haric", "K1"))

    def test_doaj_absence_is_not_negative(self):
        hk = assess.peer({"venue_listed_in": []}, {"crossref_beyanlari": {}}, {"kontroller": []}, "dergi_makalesi")
        self.assertEqual(hk["durum"], "belirsiz")
        self.assertIn("hakemsizlik kanıtı değildir", hk["belirsizlik"])


class ReviewLabelTest(unittest.TestCase):
    """render_review: kanıt grubu etiketleri konudan bağımsız; kimlikler, toplamlar ve kararlar korunur."""

    def _write(self, work: Path):
        groups = ["dogrudan_ssbi", "dogrudan_ssbi", "genel_bi", "kuramsal", "kapsam_disi", "genel_bi",
                  "dogrudan_ssbi", "genel_bi", "kuramsal"]
        kararlar = ["dahil", "insana_sor", "dahil", "dahil", "haric", "haric", "dahil", "dahil", "dahil"]
        # A08: rol eksik; A09: bilinmeyen rol kimliği
        roller = {"A01": "cekirdek_ssbi", "A03": "baglam_genel_bi", "A04": "tanim_kuram",
                  "A07": "destekleyici_ssbi", "A09": "bilinmeyen_rol"}
        cands, deg, eleme = [], {}, []
        for i, (g, k) in enumerate(zip(groups, kararlar), 1):
            no = f"A{i:02d}"
            cands.append({"aday_no": no, "title": f"Tedarik zinciri dayanıklılığı çalışması {i}",
                          "authors": ["Yazar, X."], "year": 2020 + i, "venue": "Lojistik Dergisi", "doi": f"10.9/td{i}"})
            deg[no] = {"kontrol_edildi": False, "erisim": {"duzey": "yalnizca_ozet"}, "hakem": {}}
            e = {"aday_no": no, "karar": k, "kanit_grubu": g, "gerekce": f"gerekçe {i}"}
            if no in roller:
                e["rol"] = roller[no]
            if k == "insana_sor":
                e["oncelik"] = 1
                e["gecmis"] = [{"eski_karar": "dahil", "eski_gerekce": "eski gerekçe 2",
                                "yeni_karar": "insana_sor", "neden": "tam metin gerekli"}]
            eleme.append(e)
        (work / "adaylar.json").write_text(json.dumps(cands, ensure_ascii=False), encoding="utf-8")
        (work / "degerlendirme.json").write_text(json.dumps({"kurallar": "K1", "kayitlar": deg}, ensure_ascii=False),
                                                 encoding="utf-8")
        (work / "eleme.json").write_text(json.dumps(eleme, ensure_ascii=False), encoding="utf-8")
        return eleme

    def test_non_ssbi_topic_labels_and_totals(self):
        from ybs_asistan.discovery import render
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            eleme = self._write(work)
            inputs = ("adaylar.json", "degerlendirme.json", "eleme.json")
            before = {n: (work / n).read_bytes() for n in inputs}
            text = render.render_review(work).read_text(encoding="utf-8")
            for n in inputs:  # girdi JSON dosyalarına dokunulmaz
                self.assertEqual((work / n).read_bytes(), before[n], n)
            lines = text.splitlines()
            self.assertEqual(lines[0], "# Kaynak inceleme tablosu")  # koşu/sürüm etiketi yok
            self.assertIn("## Karar değişiklikleri", lines)
            self.assertNotIn("surumler/", text)
            self.assertNotIn("v1", text)
            # eleme.json'daki gerçek karar geçmişi görünür
            self.assertIn("| A02 | Dahil | eski gerekçe 2 | İnsana Sor | tam metin gerekli |", text)
            # Grup kimlikleri ve sırası değişmedi
            self.assertEqual([g for g, _ in render.EVIDENCE_GROUPS],
                             ["dogrudan_ssbi", "genel_bi", "kuramsal", "kapsam_disi"])
            labels = [lbl for _, lbl in render.EVIDENCE_GROUPS]
            header = next(ln for ln in text.splitlines() if ln.startswith("| Karar |"))
            heads = [h.strip() for h in header.strip("|").split("|")][1:-1]
            self.assertEqual(heads, labels)  # özet başlıkları = ortak eşleme
            for h in heads:  # özet tablosunun kanıt grubu başlıkları konudan bağımsız
                self.assertNotIn("SSBI", h)
                self.assertNotIn("Genel BI", h)
            self.assertIn("| Dahil | 2 | 2 | 2 | 0 | 6 |", text)
            self.assertIn("| İnsana Sor | 1 | 0 | 0 | 0 | 1 |", text)
            self.assertIn("| Hariç | 0 | 1 | 0 | 1 | 2 |", text)
            table = lines[lines.index("## Tablo"):lines.index("## Karar değişiklikleri")]
            row_lines = [ln for ln in table if ln.startswith("| A0")]
            rows = {ln.split(" | ")[0][2:]: ln.split(" | ") for ln in row_lines}
            self.assertEqual(len(rows), len(eleme))
            # Sıralama: karar → rol → öncelik → kanıt grubu → numara (rol eksik/bilinmeyen en sonda)
            self.assertEqual([ln.split(" | ")[0][2:] for ln in row_lines],
                             ["A01", "A07", "A04", "A03", "A08", "A09", "A02", "A06", "A05"])
            for e in eleme:  # hücre etiketi = özet sütunu etiketi; karar korunur
                cells = rows[e["aday_no"]]
                self.assertEqual(cells[2], render.GROUP_TR[e["kanit_grubu"]])
                self.assertIn(cells[2], labels)
                self.assertNotIn("SSBI", cells[2])      # Kanıt grubu hücresi konudan bağımsız
                self.assertNotIn("Genel BI", cells[2])
                self.assertTrue(cells[1].startswith(render.DECISION_TR[e["karar"]]))
            self.assertEqual(rows["A02"][1], "İnsana Sor (öncelik 1)")
            # Rol kimlikleri değişmedi; görünen dört rol etiketi konudan bağımsız
            self.assertEqual(render.ROLE_TR, {"cekirdek_ssbi": "çekirdek", "destekleyici_ssbi": "destekleyici",
                                              "baglam_genel_bi": "yalnız bağlam", "tanim_kuram": "tanım/kuram"})
            self.assertEqual(rows["A01"][1], "Dahil (çekirdek)")
            self.assertEqual(rows["A07"][1], "Dahil (destekleyici)")
            self.assertEqual(rows["A03"][1], "Dahil (yalnız bağlam)")
            self.assertEqual(rows["A04"][1], "Dahil (tanım/kuram)")
            self.assertEqual(rows["A08"][1], "Dahil")  # rol eksik
            self.assertEqual(rows["A09"][1], "Dahil")  # rol bilinmiyor
            for cells in rows.values():
                self.assertNotIn("SSBI", cells[1])
                self.assertNotIn("BI)", cells[1])
                self.assertNotIn("()", cells[1])


if __name__ == "__main__":
    unittest.main()
