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


if __name__ == "__main__":
    unittest.main()
