"""Keşif katmanı ve raw/ koruması — ağ yok (http.get sahte yanıtla değiştirilir)."""
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from ybs_asistan import rawstore
from ybs_asistan.discovery import collect, http, sources


def fake_response(payload: dict, url="https://api.openalex.org/works") -> http.Response:
    return http.Response(url, 200, {"x-ratelimit-remaining-usd": "0.09"},
                         json.dumps(payload).encode(), 0.01)


def oa_work(doi, title, year=2020, listed=None, doaj=False):
    return {"id": f"https://openalex.org/W{abs(hash(doi)) % 10**6}", "doi": f"https://doi.org/{doi}" if doi else None,
            "title": title, "publication_year": year, "type": "article", "language": "en",
            "authorships": [{"author": {"display_name": "Ada Yazar"}}],
            "primary_location": {"source": {"display_name": "J. Test", "type": "journal", "issn": ["1234-5678"],
                                            "listed_in": listed or [], "is_in_doaj": doaj}, "raw_type": "journal-article"},
            "open_access": {"is_oa": False, "oa_status": "closed"}, "biblio": {},
            "abstract_inverted_index": {"Merhaba": [0], "dünya": [1]}}


class RawProtectionTest(unittest.TestCase):
    def test_collector_can_add_but_not_modify(self):
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d)
            p1, h1 = rawstore.store(raw, "2026-11-15", "q01.json", b'{"a":1}')
            p2, h2 = rawstore.store(raw, "2026-11-15", "q02.json", b'{"b":2}')  # yeni belge eklenebilir
            self.assertNotEqual(p1, p2)
            with self.assertRaises(PermissionError):      # mevcut belge salt okunur
                open(p1, "ab").close()
            p3, _ = rawstore.store(raw, "2026-11-15", "q01.json", b'{"a":999}')  # farklı içerik -> yeni dosya
            self.assertNotEqual(p1, p3)
            self.assertTrue(rawstore.verify(p1, h1))      # özgün dosya değişmedi
            for p in (p1, p2, p3):
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)


class NormalizeTest(unittest.TestCase):
    def test_doi_and_abstract(self):
        self.assertEqual(sources.norm_doi("https://doi.org/10.1/ABC"), "10.1/abc")
        self.assertEqual(sources.abstract_from_inverted({"b": [1], "a": [0]}), "a b")


class PeerReviewRuleTest(unittest.TestCase):
    def test_doi_alone_is_not_evidence(self):
        rec = sources.openalex_to_record(oa_work("10.1/x", "T"))
        self.assertEqual(collect.peer_review(rec, None)[0], "belirsiz")

    def test_doaj_and_registry(self):
        rec = sources.openalex_to_record(oa_work("10.1/x", "T", listed=["norway-1"]))
        self.assertEqual(collect.peer_review(rec, None)[0], "dolayli")
        doaj = {"bibjson": {"editorial": {"review_process": ["Double anonymous peer review"]}}}
        self.assertEqual(collect.peer_review(rec, doaj)[0], "dolayli")   # v2: DOAJ dizin beyanıdır


class DiscoverTest(unittest.TestCase):
    def test_dedupe_and_raw(self):
        responses = {
            "q1": {"meta": {"count": 2, "cost_usd": 0.001}, "results": [oa_work("10.1/a", "Alpha"), oa_work("10.1/b", "Beta")]},
            "q2": {"meta": {"count": 2, "cost_usd": 0.001}, "results": [oa_work("10.1/A", "Alpha"), oa_work(None, "Gamma")]},
        }
        calls = []

        def fake_get(url, **kw):
            calls.append(url)
            return fake_response(responses["q1" if len(calls) == 1 else "q2"])

        orig = http.get
        http.get = fake_get
        try:
            with tempfile.TemporaryDirectory() as d:
                work, raw = Path(d) / "w", Path(d) / "raw"
                work.mkdir()
                (work / "sorgular.toml").write_text(
                    'max_aday = 2\n[[sorgu]]\nid="Q01"\nservis="openalex"\ndil="en"\nifade="a"\nyil=[2015,2026]\n'
                    '[[sorgu]]\nid="Q02"\nservis="openalex"\ndil="tr"\nifade="b"\nyil=[2015,2026]\n', encoding="utf-8")
                log = collect.discover(work, raw, "2026-11-15", "Europe/Istanbul", {"max_requests": 5})
                cands = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
                self.assertEqual(log["tekil_kayit"], 3)          # Alpha iki sorguda: birleşti
                self.assertEqual(len(cands), 3)                  # v2: havuz kesilmez (max_aday uyarı verir)
                self.assertTrue(any('max_aday' in u for u in log['uyarilar']))
                self.assertEqual(len(cands[0]["found_via"]), 2)
                self.assertEqual(len(list(raw.rglob("*.json"))), 2)
                for p in raw.rglob("*.json"):
                    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        finally:
            http.get = orig


# Koşu #3 düzeni: Crossref önce, OpenAlex önem sırasıyla (O05 O03'ün önünde). Her ifade URL'de ayırt edilir.
ONLY_QUERIES = (
    '[[sorgu]]\nid="C01"\nservis="crossref"\ndil="en"\nifade="cqone"\nyil=[2015,2026]\nadet=20\n'
    '[[sorgu]]\nid="O01"\nservis="openalex"\ndil="en"\nifade="oqone"\nyil=[2015,2026]\nadet=100\n'
    '[[sorgu]]\nid="O05"\nservis="openalex"\ndil="en"\nifade="oqfive"\nyil=[2015,2026]\nadet=100\n'
    '[[sorgu]]\nid="O03"\nservis="openalex"\ndil="en"\nifade="oqthree"\nyil=[2015,2026]\nadet=100\n'
    '[[sorgu]]\nid="O04"\nservis="openalex"\ndil="en"\nifade="oqfour"\nyil=[2015,2026]\nadet=100\n')
BUDGET = {"max_requests": 30, "openalex_min_remaining_usd": 0.02}


class DiscoverOnlyTest(unittest.TestCase):
    """--sorgu: yalnız seçilen sorgu ağa gider; diğerleri önbellekten ya da 'kapsam dışı' atlanır."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work, self.raw = Path(self._tmp.name) / "w", Path(self._tmp.name) / "raw"
        self.work.mkdir()
        (self.work / "sorgular.toml").write_text(ONLY_QUERIES, encoding="utf-8")
        self._orig = http.get
        self.calls = []
        # İlk tarama: O01 sonrası kalan bütçe eşik altında -> O05, O03, O04 çalışmaz (Koşu #3'teki durum).
        self._fake(lambda url: fake_response(
            {"meta": {"count": 1, "cost_usd": 0.001}, "results": [oa_work("10.1/a", "Alpha")]}, url)
            if "openalex" in url else self._crossref())
        first = collect.discover(self.work, self.raw, "2026-12-02", "Europe/Istanbul", BUDGET)
        status = {e["id"]: e for e in first["sorgular"]}
        self.assertEqual(len(self.calls), 2)
        self.assertIn("istek tavanı", status["O05"]["hata"])
        self.calls.clear()

    def tearDown(self):
        http.get = self._orig
        for p in self.raw.rglob("*.json"):
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        self._tmp.cleanup()

    def _crossref(self):
        body = {"message": {"total-results": 1, "items": [
            {"DOI": "10.1/c", "title": ["Crossref Cee"], "issued": {"date-parts": [[2021]]},
             "type": "journal-article", "container-title": ["J. Test"]}]}}
        return http.Response("https://api.crossref.org/works", 200, {}, json.dumps(body).encode(), 0.01)

    def _fake(self, handler):
        def fake_get(url, **kw):
            self.calls.append(url)
            if "openalex" in url:  # Koşu #3'teki gibi eşik altı kalan bütçe başlığı
                resp = handler(url)
                resp.headers["x-ratelimit-remaining-usd"] = "0.0193"
                return resp
            return handler(url)
        http.get = fake_get

    def _assert_scope(self, log):
        status = {e["id"]: e for e in log["sorgular"]}
        for qid in ("O03", "O04"):
            self.assertTrue(status[qid].get("kapsam_disi"), qid)
            self.assertIn("kapsam dışı", status[qid]["hata"])
        self.assertFalse(any(w in u for u in self.calls for w in ("oqthree", "oqfour", "cqone", "oqone")))
        self.assertEqual(log["secili_sorgu"], "O05")
        from ybs_asistan.discovery import render
        render.render_scan_log(self.work)
        text = (self.work / "tarama_kaydi.md").read_text(encoding="utf-8")
        self.assertIn("KAPSAM DIŞI", text)
        return status

    def test_o05_success_uses_cache_and_skips_o03_o04(self):
        self._fake(lambda url: fake_response(
            {"meta": {"count": 2, "cost_usd": 0.001}, "results": [oa_work("10.1/a", "Alpha"), oa_work("10.1/n", "Novel")]}, url))
        log = collect.discover(self.work, self.raw, "2026-12-02", "Europe/Istanbul", BUDGET, only="O05")
        self.assertEqual(len(self.calls), 1)
        self.assertIn("oqfive", self.calls[0])
        status = self._assert_scope(log)
        self.assertTrue(status["C01"].get("onbellek"))
        self.assertTrue(status["O01"].get("onbellek"))
        self.assertEqual(status["O05"]["alinan"], 2)
        self.assertEqual(log["istek_sayisi"], 1)
        titles = {c["title"] for c in json.loads((self.work / "adaylar.json").read_text(encoding="utf-8"))}
        self.assertEqual(titles, {"Alpha", "Novel", "Crossref Cee"})
        # Sonraki standart çalıştırma O05'i önbellekten alır; O03/O04 yeniden ağa uygun olur.
        self.assertIn("O05", collect._previous_entries(self.work))
        self.assertNotIn("O03", collect._previous_entries(self.work))

    def test_o05_http_error_and_broken_cache_send_no_other_requests(self):
        # Diğer sorguların önbelleği bozuk: kayıtlı SHA-256 değeri tutmuyor.
        lf = self.work / "tarama_kaydi.json"
        log0 = json.loads(lf.read_text(encoding="utf-8"))
        for e in log0["sorgular"]:
            if e["id"] in ("C01", "O01"):
                e["raw_sha256"] = "0" * 64
        lf.write_text(json.dumps(log0, ensure_ascii=False), encoding="utf-8")

        def boom(url):
            raise http.HttpError(url, 429, "Too Many Requests")
        self._fake(boom)
        log = collect.discover(self.work, self.raw, "2026-12-02", "Europe/Istanbul", BUDGET, only="O05")
        self.assertEqual(len(self.calls), 1)
        self.assertIn("oqfive", self.calls[0])
        status = self._assert_scope(log)
        self.assertIn("429", status["O05"]["hata"])
        self.assertTrue(any(h.startswith("O05:") for h in log["hatalar"]))
        for qid in ("C01", "O01"):
            self.assertTrue(status[qid].get("kapsam_disi"), qid)
        self.assertEqual(log["istek_sayisi"], 0)

    def test_unknown_id_rejected_before_network_and_writes(self):
        before = {n: (self.work / n).read_bytes() for n in ("adaylar.json", "tarama_kaydi.json", "kimlik_kaydi.json")}
        self._fake(lambda url: self.fail("ağ çağrısı yapılmamalı"))
        with self.assertRaises(ValueError):
            collect.discover(self.work, self.raw, "2026-12-02", "Europe/Istanbul", BUDGET, only="O99")
        self.assertEqual(self.calls, [])
        for n, b in before.items():
            self.assertEqual((self.work / n).read_bytes(), b, n)

    def test_cli_o05_429_exits_nonzero_keeps_pool_and_writes_log(self):
        import io
        import shutil
        from contextlib import redirect_stdout
        from ybs_asistan import cli
        root = Path(__file__).resolve().parents[1]
        home = Path(self._tmp.name) / "home"
        shutil.copytree(root / "config", home / "config")
        old = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(home)

        def run(*argv):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.main(list(argv))
            return code, buf.getvalue()
        try:
            self.assertEqual(run("new-run", "--title", "Uygun güvenme", "--date", "2026-12-02")[0], 0)
            work = next((home / "work").iterdir())
            (work / "sorgular.toml").write_text(ONLY_QUERIES, encoding="utf-8")
            # Önbellek: C01 + O01 başarılı; O01 sonrası eşik altı bütçe -> O05/O03/O04 çalışmaz.
            self._fake(lambda url: fake_response(
                {"meta": {"count": 1, "cost_usd": 0.001}, "results": [oa_work("10.1/a", "Alpha")]}, url)
                if "openalex" in url else self._crossref())
            self.assertEqual(run("discover", "1")[0], 0)   # parametresiz: havuz dolu -> 0 (eski davranış)
            pool = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
            self.calls.clear()

            def boom(url):
                raise http.HttpError(url, 429, "Too Many Requests")
            self._fake(boom)
            code, out = run("discover", "1", "--sorgu", "O05")
            self.assertNotEqual(code, 0)
            self.assertIn("O05", out)
            self.assertEqual(len(self.calls), 1)
            self.assertIn("oqfive", self.calls[0])
            self.assertFalse(any(w in u for u in self.calls for w in ("oqthree", "oqfour")))
            self.assertEqual(json.loads((work / "adaylar.json").read_text(encoding="utf-8")), pool)
            log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
            status = {e["id"]: e for e in log["sorgular"]}
            self.assertIn("429", status["O05"]["hata"])
            self.assertTrue(status["O03"]["kapsam_disi"] and status["O04"]["kapsam_disi"])
            self.assertTrue(status["C01"].get("onbellek") and status["O01"].get("onbellek"))
            self.assertIn("KAPSAM DIŞI", (work / "tarama_kaydi.md").read_text(encoding="utf-8"))
        finally:
            if old is None:
                os.environ.pop("YBS_HOME", None)
            else:
                os.environ["YBS_HOME"] = old
            for p in (home / "raw").rglob("*.json"):
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)

    def test_cli_parses_sorgu_and_default_is_none(self):
        from ybs_asistan import cli
        self.assertEqual(cli.build_parser().parse_args(["discover", "3", "--sorgu", "O05"]).sorgu, "O05")
        self.assertIsNone(cli.build_parser().parse_args(["discover", "3"]).sorgu)


if __name__ == "__main__":
    unittest.main()
