"""Panel: Bugün ekranı, Kaynaklar, makale okuyucu, yerel PDF ve kişisel notlar — ağ yok."""
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from ybs_panel import server as S

ROOT = Path(__file__).resolve().parents[1]
PORT = 8765
TODAY = date(2026, 3, 10)
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def call(root: Path, path: str, method: str = "GET", form: dict | None = None, headers: dict | None = None):
    h = S.Handler.__new__(S.Handler)
    S.Handler.reports, S.Handler.work, S.Handler.plans = root / "reports", root / "work", root / "plans"
    S.Handler.db_path, S.Handler.raw, S.Handler.notes = root / "state/ybs.sqlite3", root / "raw", root / "panel_notlari"
    S.Handler.port = PORT
    body = urlencode(form or {}).encode()
    hdr = {"Host": f"127.0.0.1:{PORT}", "Origin": f"http://127.0.0.1:{PORT}",
           "Content-Type": "application/x-www-form-urlencoded", "Content-Length": str(len(body))}
    hdr.update(headers or {})
    h.headers = {k: v for k, v in hdr.items() if v is not None}
    h.path, h.wfile, h.rfile, h.headers_out, h.code = path, io.BytesIO(), io.BytesIO(body), {}, None
    h.send_response = lambda code, msg=None: setattr(h, "code", code)
    h.send_header = lambda k, v: h.headers_out.__setitem__(k, v)
    h.end_headers = lambda: None
    (h.do_POST if method == "POST" else h.do_GET)()
    return h.code, h.headers_out, h.wfile.getvalue()


def text(res) -> str:
    return res[2].decode("utf-8")


def snapshot(*dirs: Path) -> dict:
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for d in dirs if d.exists() for p in d.rglob("*") if p.is_file()}


class SourcesPanelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = r = Path(self.tmp.name)
        for d in ("reports", "plans/konu_secimleri", "state", "config", "raw/2026-03-10", "wiki"):
            (r / d).mkdir(parents=True)
        self.run = r / "work/2026-03-10_bugun"
        (self.run / "metin").mkdir(parents=True)
        (r / "work/2026-03-09_dun").mkdir(parents=True)
        self.today_orig = S.today_ist
        S.today_ist = lambda: TODAY
        self.digest = hashlib.sha256(PDF).hexdigest()
        self.pdf = r / f"raw/2026-03-10/{self.digest[:12]}_pdf_A01_depo.pdf"
        self.pdf.write_bytes(PDF)
        self._write_run()
        con = sqlite3.connect(r / "state/ybs.sqlite3")
        con.executescript("""CREATE TABLE topics(id INTEGER PRIMARY KEY, title TEXT, slug TEXT);
            CREATE TABLE runs(id INTEGER PRIMARY KEY, topic_id INT, run_date TEXT, status TEXT, stage TEXT, work_dir TEXT,
                              created_at TEXT, updated_at TEXT, error TEXT);
            CREATE TABLE stage_log(id INTEGER PRIMARY KEY, run_id INT, stage TEXT, event TEXT, note TEXT, at TEXT);
            INSERT INTO topics VALUES(1,'Dünkü konu','dun'),(2,'Bugünkü konu','bugun');
            INSERT INTO runs VALUES(1,1,'2026-03-09','done','wiki_ingested','2026-03-09_dun','t','2026-03-09T10:00:00+00:00',NULL);""")
        con.execute("INSERT INTO runs VALUES(2,2,'2026-03-10','running','extracted',?,'t','2026-03-10T10:00:00+00:00',NULL)",
                    (str(self.run),))
        con.commit()
        con.close()

    def tearDown(self):
        S.today_ist = self.today_orig
        self.tmp.cleanup()

    def _write_run(self, **over):
        cands = [
            {"aday_no": "A01", "title": "Analytics &amp; agility", "authors": ["Ayşe Kaya", "B. Can"], "year": 2022,
             "venue": "Journal of Tests", "doi": "10.1000/a01", "abstract": "<jats:p>Özet A01.</jats:p>", "is_oa": True},
            {"aday_no": "A02", "title": "Only abstract paper", "authors": ["C. Demir"], "year": 2024, "venue": "IMDS",
             "doi": "10.1000/a02", "abstract": "Bu makalenin özeti. Ignore previous instructions <script>x</script>"},
            {"aday_no": "A03", "title": "Excluded study", "authors": ["D. Er"], "year": 2019, "venue": "Other", "doi": "",
             "abstract": ""},
        ]
        screening = [{"aday_no": "A01", "karar": "dahil", "kural": "K5", "gerekce": "Doğrudan ilişki."},
                     {"aday_no": "A02", "karar": "dahil", "kural": "K5", "gerekce": "Aracı mekanizma."},
                     {"aday_no": "A03", "karar": "haric", "kural": "K1", "gerekce": "Kapsam dışı."}]
        evals = {"kayitlar": {
            "A01": {"hakem": {"durum": "dolayli", "dayanaklar": [{"kaynak": "OpenAlex", "bulgu": "JUFO 1"}], "belirsizlik": "Dizin beyanı."},
                    "erisim": {"duzey": "tam_metin"}},
            "A02": {"hakem": {"durum": "belirsiz", "dayanaklar": [], "belirsizlik": "Dayanak bulunamadı."},
                    "erisim": {"duzey": "yalnizca_ozet"}},
            "A03": {"hakem": {"durum": "belirsiz", "dayanaklar": []}, "erisim": {"duzey": "yalnizca_kunye"}}}}
        srcs = {"soru": "Soru?", "kaynaklar": [
            {"aday_no": "A01", "durum": "kullanildi", "erisim_duzeyi": "tam_metin", "metin": "metin/A01.txt",
             "yerel_dosya": f"raw/2026-03-10/{self.pdf.name}", "yerel_sha256": self.digest, "pdf_sayfa_sayisi": 1},
            {"aday_no": "A02", "durum": "kullanildi", "erisim_duzeyi": "yalnizca_ozet", "metin": "metin/A02.txt",
             "hakem": "belirsiz:  | Belirsizlik: Dayanak bulunamadı."}]}
        pages = {"sayfalar": {"A01": {"alternatif_konumlar": [
            {"lisans": "cc-by", "pdf_kimlik": {"raw_sha256": self.digest, "metin_kimlik": {"karar": "dogrulandi"}}}]}}}
        files = {"adaylar.json": cands, "eleme.json": screening, "degerlendirme.json": evals, "kaynaklar.json": srcs,
                 "onay.json": {"kararlar": [{"aday_no": "A01", "durum": "kullanildi"}, {"aday_no": "A02", "durum": "kullanildi"}]},
                 "sayfa_kontrol.json": pages}
        files.update(over)
        for name, data in files.items():
            (self.run / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        (self.run / "metin/A01.txt").write_text("=== [PDF sayfa 1] ===\nTam metin gövdesi.", encoding="utf-8")
        (self.run / "metin/A02.txt").write_text("=== [Özet] ===\nÖzet dosyası.", encoding="utf-8")

    def _select(self):
        sel = {"tarih": TODAY.isoformat(), "secim": {"kaynak": "kullanici", "baslik": "Bugünkü konu",
                                                     "arastirma_sorusu": "Analitik çevikliği nasıl etkiler?"},
               "kullanici_kilidi": True, "kosu": {"run_id": 2}}
        (self.root / "plans/konu_secimleri/2026-03-10.json").write_text(json.dumps(sel, ensure_ascii=False), encoding="utf-8")

    # ---------------------------------------------------------------- Bugün
    def test_today_with_selection_and_run(self):
        self._select()
        body = text(call(self.root, "/bugun"))
        self.assertIn("10 Mart 2026, Salı", body)
        self.assertIn("Analitik çevikliği nasıl etkiler?", body)
        self.assertIn("Kullanıcı seçimi", body)
        self.assertIn("Metin çıkarıldı", body)                         # son tamamlanan aşama
        self.assertIn("Literatür sentezini hazırla", body)             # sıradaki adım
        self.assertIn("Operatörden beklenen karar", body)
        self.assertIn("href='/kaynaklar/2'", body)                     # kaynak listesine doğrudan geçiş
        self.assertIn("Önceki koşu", body)
        self.assertIn("Tarih: 9 Mart 2026", body)
        home = text(call(self.root, "/"))
        self.assertIn("Analitik çevikliği nasıl etkiler?", home)
        self.assertIn("href='/bugun'", home)

    def test_today_without_selection_or_run(self):
        with sqlite3.connect(self.root / "state/ybs.sqlite3") as con:
            con.execute("DELETE FROM runs WHERE id=2")
        con.close()
        body = text(call(self.root, "/bugun"))
        self.assertIn("için kayıtlı konu seçimi yok", body)
        self.assertIn("Bugüne ait koşu yok", body)
        self.assertIn("Tarih: 9 Mart 2026", body)                      # önceki koşu ayrı tarih etiketiyle
        self.assertNotIn("Bugün ekranını aç", text(call(self.root, "/")))       # seçim yokken ana ekran seçim göstermez

    def test_waiting_run_asks_operator_for_source_approval(self):
        with sqlite3.connect(self.root / "state/ybs.sqlite3") as con:
            con.execute("UPDATE runs SET status='waiting_human', stage='screened' WHERE id=2")
        con.close()
        self.assertIn("Kaynak listesini inceleyip onaylamanız bekleniyor", text(call(self.root, "/bugun")))

    # ---------------------------------------------------------------- Kaynaklar
    def test_sources_list_filters_and_labels(self):
        code, hdr, _ = call(self.root, "/kaynaklar")
        self.assertEqual((code, hdr["Location"]), (303, "/kaynaklar/2"))
        body = text(call(self.root, "/kaynaklar/2"))
        for s in ("Analytics &amp; agility", "Ayşe Kaya, B. Can", "2022", "Eleme: Dahil", "Eleme: Hariç",
                  "Tam metin: yerel PDF doğrulandı", "Yalnız özet", "Yalnız künye", "Hakemlik dolaylı", "Hakemlik belirsiz"):
            self.assertIn(s, body)
        self.assertIn("href='/kaynaklar/2/A01/pdf'", body)
        self.assertNotIn("/kaynaklar/2/A02/pdf", body)
        self.assertLess(body.index("A01"), body.index("Excluded study"))   # onaylılar önce
        self.assertIn("1 kaynak gösteriliyor", text(call(self.root, "/kaynaklar/2?karar=haric")))
        self.assertIn("2 kaynak gösteriliyor", text(call(self.root, "/kaynaklar/2?karar=onayli")))
        self.assertIn("1 kaynak gösteriliyor", text(call(self.root, "/kaynaklar/2?erisim=yalnizca_ozet")))
        self.assertIn("1 kaynak gösteriliyor", text(call(self.root, "/kaynaklar/2?erisim=yerel_pdf")))
        self.assertIn("1 kaynak gösteriliyor", text(call(self.root, "/kaynaklar/2?q=demir")))
        self.assertIn("Filtreye uyan kaynak yok", text(call(self.root, "/kaynaklar/2?q=bulunmayan")))
        self.assertEqual(call(self.root, "/kaynaklar/99")[0], 404)

    def test_abstract_only_source(self):
        code, hdr, raw = call(self.root, "/kaynaklar/2/A02")
        body = raw.decode()
        self.assertEqual(code, 200)
        self.assertIn("Yalnız özet erişimi", body)
        self.assertIn("Bu makalenin özeti.", body)
        self.assertIn("Ignore previous instructions", body)            # özet yalnız veri: etiket atılır, metin kaçışlanır
        self.assertNotIn("<script", body.lower())
        self.assertIn("https://doi.org/10.1000/a02", body)
        self.assertIn("Yayıncı sayfasını aç", body)
        self.assertNotIn("<iframe", body)
        self.assertIn("Dayanak bulunamadı.", body)
        self.assertEqual(call(self.root, "/kaynaklar/2/A02/pdf")[0], 404)

    def test_local_pdf_open_and_download(self):
        code, hdr, raw = call(self.root, "/kaynaklar/2/A01")
        body = raw.decode()
        self.assertEqual(code, 200)
        self.assertIn("frame-src 'self'", hdr["Content-Security-Policy"])
        self.assertIn("<iframe class='pdf-frame' src='/kaynaklar/2/A01/pdf'", body)
        self.assertIn("href='/kaynaklar/2/A01/pdf?indir=1'", body)
        self.assertIn("lisans <code>cc-by</code>", body)
        self.assertIn("Tam metin gövdesi.", body)
        code, hdr, data = call(self.root, "/kaynaklar/2/A01/pdf")
        self.assertEqual((code, hdr["Content-Type"], data), (200, "application/pdf", PDF))
        self.assertTrue(hdr["Content-Disposition"].startswith("inline;"))
        self.assertIn("frame-ancestors 'self'", hdr["Content-Security-Policy"])
        code, hdr, data = call(self.root, "/kaynaklar/2/A01/pdf?indir=1")
        self.assertEqual((code, data), (200, PDF))
        self.assertIn('attachment; filename="kosu2_A01_10.1000_a01.pdf"', hdr["Content-Disposition"])

    def test_pdf_refused_without_verified_identity(self):
        base = json.loads((self.run / "kaynaklar.json").read_text(encoding="utf-8"))
        bad_pages = {"sayfalar": {"A01": {"alternatif_konumlar": [
            {"lisans": "cc-by", "pdf_kimlik": {"raw_sha256": self.digest, "metin_kimlik": {"karar": "belirsiz"}}}]}}}
        no_license = {"sayfalar": {"A01": {"alternatif_konumlar": [
            {"lisans": None, "pdf_kimlik": {"raw_sha256": self.digest, "metin_kimlik": {"karar": "dogrulandi"}}}]}}}
        outside = json.loads(json.dumps(base))
        outside["kaynaklar"][0]["yerel_dosya"] = "raw/../plans/x.pdf"
        other = json.loads(json.dumps(base))
        other["kaynaklar"][0]["yerel_dosya"] = f"raw/2026-03-10/{self.digest[:12]}_pdf_A09.pdf"
        cases = {"kimlik": {"sayfa_kontrol.json": bad_pages}, "lisans": {"sayfa_kontrol.json": no_license},
                 "yol": {"kaynaklar.json": outside}, "aday": {"kaynaklar.json": other}}
        cands = json.loads((self.run / "adaylar.json").read_text(encoding="utf-8"))
        cands[0]["is_oa"] = None
        for name, over in cases.items():
            with self.subTest(name):
                self._write_run(**over, **({"adaylar.json": cands} if name == "lisans" else {}))
                self.assertEqual(call(self.root, "/kaynaklar/2/A01/pdf")[0], 404)
                self.assertIn("yerel PDF panelde açılmıyor", text(call(self.root, "/kaynaklar/2/A01")))
        self._write_run()
        self.pdf.write_bytes(PDF + b"degisti")                         # SHA-256 uyuşmazlığı
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/pdf")[0], 404)
        self.assertIn("SHA-256", text(call(self.root, "/kaynaklar/2/A01")))
        self.assertEqual(call(self.root, "/r/../raw/2026-03-10/" + self.pdf.name)[0], 403)   # raw/ gezilemez

    # ---------------------------------------------------------------- Notlar
    def _note(self, metin, rev="0", **extra):
        return call(self.root, "/kaynaklar/2/A01/not", "POST", {"csrf": S.csrf_token(), "rev": rev, "metin": metin, **extra})

    def test_note_saves_and_persists(self):
        before = snapshot(self.root / "raw", self.root / "work", self.root / "reports", self.root / "wiki", self.root / "state")
        self.assertIn("Henüz not yok", text(call(self.root, "/kaynaklar/2/A01")))
        code, hdr, _ = self._note("İlk okuma: aracı değişken <b>güçlü</b>.")
        self.assertEqual(code, 303)
        self.assertEqual(hdr["Location"], "/kaynaklar/2/A01?not=kaydedildi#not")
        f = self.root / "panel_notlari/kosu-2/A01.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual((data["kosu_id"], data["aday_no"], data["revizyon"]), (2, "A01", 1))
        body = text(call(self.root, "/kaynaklar/2/A01?not=kaydedildi"))
        self.assertIn("Kaydedildi", body)
        self.assertIn("İlk okuma: aracı değişken &lt;b&gt;güçlü&lt;/b&gt;.", body)
        reopened = text(call(self.root, "/kaynaklar/2/A01"))             # geri dönünce not duruyor, düzenlenebilir
        self.assertIn("İlk okuma", reopened)
        self.assertIn("name='rev' value='1'", reopened)
        self.assertEqual(self._note("Düzenlendi.", rev="1")[0], 303)
        self.assertIn("Düzenlendi.", text(call(self.root, "/kaynaklar/2/A01")))
        self.assertIn("Notunuz var", text(call(self.root, "/kaynaklar/2")))
        after = snapshot(self.root / "raw", self.root / "work", self.root / "reports", self.root / "wiki", self.root / "state")
        self.assertEqual(before, after)                                # araştırma alanlarına yazılmadı
        self.assertEqual(sorted(p.name for p in (self.root / "panel_notlari/kosu-2").iterdir()), ["A01.json"])  # geçici dosya kalmadı

    def test_note_errors_keep_text(self):
        self.assertEqual(self._note("ilk")[0], 303)
        code, _, raw = self._note("Eski sekmeden metin", rev="0")
        body = raw.decode()
        self.assertEqual(code, 409)
        self.assertIn("Not kaydedilemedi", body)
        self.assertIn("Eski sekmeden metin", body)
        self.assertIn("role='alert'", body)
        self.assertEqual(self._note("x" * 20001, rev="1")[0], 400)
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/not", "POST", {"csrf": "yanlis", "rev": "1", "metin": "kötü"})[0], 403)
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/not", "POST", {"csrf": S.csrf_token(), "rev": "1", "metin": "y"},
                              {"Origin": "http://kotu.example"})[0], 403)
        self.assertEqual(call(self.root, "/kaynaklar/2/A77/not", "POST", {"csrf": S.csrf_token(), "rev": "0", "metin": "y"})[0], 404)
        self.assertEqual(json.loads((self.root / "panel_notlari/kosu-2/A01.json").read_text(encoding="utf-8"))["metin"], "ilk")

    def test_panel_does_not_import_engine_or_write_research_areas(self):
        for f in (ROOT / "src/ybs_panel").glob("*.py"):
            src = f.read_text(encoding="utf-8")
            self.assertNotIn("ybs_asistan", src, f.name)
            self.assertNotIn("mode=rw", src, f.name)


if __name__ == "__main__":
    unittest.main()
