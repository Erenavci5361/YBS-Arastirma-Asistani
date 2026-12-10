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
    def _db(self, sql, args=()):
        con = sqlite3.connect(self.root / "state/ybs.sqlite3")
        try:
            con.execute(sql, args)
            con.commit()
        finally:
            con.close()

    def test_today_with_selection_and_run(self):
        self._select()
        body = text(call(self.root, "/"))
        self.assertIn("10 Mart 2026, Salı", body)
        self.assertIn("Bugünkü konu", body)
        self.assertIn("Analitik çevikliği nasıl etkiler?", body)
        self.assertIn("<strong>Metin çıkarıldı</strong>", body)          # motorun kaydettiği son aşama
        self.assertIn("(6/10 aşama)", body)
        self.assertIn("Sıradaki: Literatür sentezini hazırla.", body)
        self.assertIn("<a class='btn primary' href='/kaynaklar/2'>Kaynakları aç</a>", body)
        self.assertEqual(body.count("class='btn primary'"), 1)            # tek birincil eylem
        self.assertNotIn("Karar bekleniyor", body)
        tech = body.split("Kayıt ayrıntıları", 1)[1]
        self.assertIn("Kullanıcı seçimi", tech)                          # ayrıntı açılır bölümde
        self.assertIn("Doğrulanamıyor", tech)                            # running canlı çalışma sayılmaz
        self.assertIn("Önceki koşular", body)
        self.assertIn("9 Mart 2026", body)
        self.assertIn("Dünkü konu", body)
        self.assertEqual(call(self.root, "/bugun")[1]["Location"], "/")   # eski bağlantı

    def test_today_without_selection_or_run(self):
        self._db("DELETE FROM runs WHERE id=2")
        body = text(call(self.root, "/"))
        self.assertIn("Bugün için kayıtlı konu yok", body)
        self.assertIn("<a class='btn primary' href='/plan'>Konu planını aç</a>", body)
        self.assertIn("Önceki koşular", body)
        self.assertIn("9 Mart 2026", body)

    def test_today_run_without_selection_uses_run_record(self):
        (self.run / "kosu.toml").write_text('arastirma_sorusu = "Kosu kaydindaki soru?"\n', encoding="utf-8")
        body = text(call(self.root, "/"))
        self.assertIn("Bugünkü konu", body)
        self.assertIn("Kosu kaydindaki soru?", body)
        self.assertIn("Kaynakları aç", body)

    def test_waiting_run_primary_action_is_screening_summary(self):
        self._select()
        (self.run / "eleme_ozet.md").write_text("# Eleme özeti", encoding="utf-8")
        self._db("UPDATE runs SET status='waiting_human', stage='screened' WHERE id=2")
        body = text(call(self.root, "/"))
        self.assertIn("Karar bekleniyor", body)
        self.assertIn("Kaynak listesini inceleyip onaylamanız bekleniyor", body)
        self.assertIn("<a class='btn primary' href='/w/2026-03-10_bugun/eleme_ozet.md'>Eleme özetini incele</a>", body)
        self.assertIn("<a class='link-more' href='/kaynaklar/2'>Kaynakları aç</a>", body)

    def test_published_today_primary_action_is_report(self):
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=2")
        rep = self.root / "reports/2026-03-10/bugun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text("# Günün raporu", encoding="utf-8")
        body = text(call(self.root, "/"))
        self.assertIn("<a class='btn primary' href='/rapor/2026-03-10_bugun'>Raporu oku</a>", body)
        self.assertIn("Koşu tamamlandı.", body)

    def test_today_audit_waiting_and_revision_rounds(self):
        self._select()
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        body0 = text(call(self.root, "/"))
        self.assertIn("<strong>Sentezlendi</strong>", body0)
        self.assertIn("(7/10 aşama)", body0)
        self.assertIn("<span class='badge '>Denetim bekliyor</span>", body0)
        self.assertNotIn("Düzeltme turu", body0)
        self.assertEqual(body0.count("class='btn primary'"), 1)
        self._db("INSERT INTO stage_log VALUES(1,2,'audited','revision_requested','tur 1','2026-03-10T09:00:00+00:00')")
        body1 = text(call(self.root, "/"))
        self.assertIn("<span class='badge '>Düzeltme turu 1/2 (en fazla 2)</span>", body1)
        self._db("INSERT INTO stage_log VALUES(2,2,'audited','revision_requested','tur 2','2026-03-10T09:30:00+00:00')")
        body2 = text(call(self.root, "/"))
        self.assertIn("<span class='badge '>Denetim bekliyor</span>", body2)
        self.assertIn("<span class='badge warn'>Düzeltme turu 2/2 (en fazla 2)</span>", body2)
        self.assertIn("2/2 düzeltme turu kaydedildi; en fazla 2", body2)
        self.assertIn("<dt>Düzeltme turu</dt><dd>2/2 (en fazla 2)</dd>", body2)
        self.assertEqual(body2.count("class='btn primary'"), 1)

    def test_today_studio_shows_latest_ready_day_plain_cards_and_doi_panel(self):
        # Koşu 1 (dün) yayımlanmış, Koşu 2 (bugün) henüz denetim bekliyor -> açılışta günler şeridi + 1. Gün stüdyosu
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text(
            "# Dünkü sentez başlığı\n\n"
            "## Kısa özet\n\nAnalitik çevikliği destekler (Kaya & Can, 2022) [A01, s. 2].\n\n"
            "## Yalın anlatım\n\n**Araştırma neyi soruyor?** Şirketler veriyi nasıl çevikliğe dönüştürür?\n\n"
            "## Kaynakça\n\nKaya, A., & Can, B. (2022). Analytics & agility. *Journal of Tests*. https://doi.org/10.1000/test-1\n",
            encoding="utf-8",
        )
        body = text(call(self.root, "/"))
        self.assertEqual(body.count("class='btn primary'"), 1)             # tek birincil eylem korunur
        self.assertIn("class='day-strip'", body)                           # günler arası geçiş şeridi
        self.assertIn("1. Gün", body)
        self.assertIn("2. Gün", body)
        self.assertIn("Dünkü sentez başlığı", body)                        # en son hazır gün doğrudan açılır
        self.assertIn("id='yalin-anlatim'", body)                          # yalın anlatım bloğu
        self.assertIn("Kısa bilgi kartları", body)                         # eğitici bilgi kartları
        self.assertIn("Araştırma neyi soruyor?", body)
        self.assertIn("id='kaynakca'", body)                               # sağ kaynakça & DOI paneli
        self.assertIn("DOI doğrula (yeni sekme)", body)
        self.assertIn("https://doi.org/10.1000/test-1", body)
        # ?gun=1 ile doğrudan 1. gün seçilebiliyor
        body_g1 = text(call(self.root, "/?gun=1"))
        self.assertIn("Dünkü sentez başlığı", body_g1)
        self.assertIn("aria-current='page'", body_g1)
        # Derin özümseme blokları: kavram/kanıt haritası, kendini sına ve Feynman özeti
        self.assertIn("id='kavram-haritasi'", body)
        self.assertIn("id='kendini-sina'", body)
        self.assertIn("id='feynman-ozet'", body)

    def test_palette_switch_cookie_and_feynman_summary_save(self):
        # Renk paleti seçimi: yalnız bilinen palet ve yerel geri dönüş yolu kabul edilir
        code, hdr, _ = call(self.root, "/tema?palet=parsomen&geri=/arsiv")
        self.assertEqual(code, 303)
        self.assertEqual(hdr["Location"], "/arsiv")
        self.assertIn("ybs_tema=parsomen", hdr["Set-Cookie"])
        # Dış yönlendirme reddedilir, "/"ye düşer
        code2, hdr2, _ = call(self.root, "/tema?palet=adacayi&geri=//evil.example")
        self.assertEqual((code2, hdr2["Location"]), (303, "/"))
        # Çerez ile gelen palet html data-palette özniteliğine yansır
        _, _, raw = call(self.root, "/", headers={"Cookie": "ybs_tema=parsomen"})
        self.assertIn("data-palette='parsomen'", raw.decode("utf-8"))
        # Feynman kişisel özeti CSRF ile panel_notlari/kosu-2/OZET.json'a kaydedilir
        code_p, hdr_p, _ = call(self.root, "/ozet/2", "POST",
                                {"csrf": S.csrf_token(), "rev": "0", "geri": "/", "metin": "Kendi cümlemle özet."})
        self.assertEqual(code_p, 303)
        self.assertEqual(hdr_p["Location"], "/?ozet=kaydedildi#feynman-ozet")
        ozet_file = self.root / "panel_notlari/kosu-2/OZET.json"
        self.assertTrue(ozet_file.is_file())
        self.assertIn("Kendi cümlemle özet.", ozet_file.read_text(encoding="utf-8"))

    def test_progress_toggle_notebook_and_old_report_cards(self):
        # Eski rapor (Yalın anlatım yok, Bulgular ### alt başlığı var) + kompakt üst şerit
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text(
            "# Eski gün raporu\n\n"
            "## Giriş ve kapsam\n\n**Veri okuryazarlığı** veriyi okuyup yorumlama yeteneğidir.\n\n"
            "## Bulgular\n\n### Pano tasarımı ve karar kalitesi\n\nPano sadeleştikçe karar doğruluğu artıyor.\n",
            encoding="utf-8",
        )
        body = text(call(self.root, "/"))
        self.assertIn("compact-strip", body)                               # kompakt süren koşu şeridi
        self.assertIn("Pano tasarımı ve karar kalitesi: literatür bu başlıkta ne gösteriyor?", body)
        self.assertIn("Veri okuryazarlığı", body)                          # temel kavramlar çubuğu
        self.assertEqual(body.count("class='btn primary'"), 1)
        # Boş Çalışma Defterim
        nb_empty = text(call(self.root, "/defter"))
        self.assertIn("Henüz kişisel Feynman özeti", nb_empty)
        self.assertEqual(nb_empty.count("class='btn primary'"), 1)
        # Öğrenme durumu: Okudum + Feynman özeti kaydet -> Günler şeridinde ve /defter'de görünür
        c1, h1, _ = call(self.root, "/durum/1", "POST",
                         {"csrf": S.csrf_token(), "rev": "0", "geri": "/", "durum": "okudum"})
        self.assertEqual((c1, h1["Location"]), (303, "/"))
        call(self.root, "/ozet/1", "POST",
             {"csrf": S.csrf_token(), "rev": "0", "geri": "/", "metin": "1. gün Feynman özetim."})
        body_after = text(call(self.root, "/"))
        self.assertIn("✓ Okundu", body_after)
        self.assertIn("<strong>1/1 gün okundu</strong>", body_after)
        nb = text(call(self.root, "/defter"))
        self.assertIn("1. gün Feynman özetim.", nb)
        self.assertIn("✓ Okundu", nb)
        self.assertEqual(nb.count("class='btn primary'"), 1)
        # Tekrar filtresi boş, ozet filtresi 1 gün
        self.assertIn("<strong>1</strong> gün gösteriliyor", text(call(self.root, "/defter?f=ozet")))
        self.assertIn("<strong>0</strong> gün gösteriliyor", text(call(self.root, "/defter?f=tekrar")))

    # ---------------------------------------------------------------- Kaynaklar
    def test_sources_quick_filters_and_rows(self):
        code, hdr, _ = call(self.root, "/kaynaklar")
        self.assertEqual((code, hdr["Location"]), (303, "/kaynaklar/2"))
        body = text(call(self.root, "/kaynaklar/2"))                      # varsayılan: Onaylılar
        self.assertIn("<strong>Onaylılar</strong>: 2 kaynak", body)
        self.assertIn("aria-current='true'>Onaylılar<span>2</span>", body)
        for label, n in (("Yerel PDF", 1), ("Notlular", 0), ("Tümü", 3)):
            self.assertIn(f">{label}<span>{n}</span>", body)
        self.assertNotIn("Excluded study", body)
        self.assertIn("Analytics &amp; agility", body)
        self.assertIn("Kaya ve Can (2022), Journal of Tests", body)       # kısa künye
        self.assertIn("<p class='why'>Doğrudan ilişki.</p>", body)        # eleme gerekçesi
        self.assertIn("Onaylandı", body)
        self.assertNotIn("Eleme: Dahil", body)                             # onaylıda tekrar eden karar rozeti yok
        self.assertNotIn("Hakemlik", body)                                 # hakem ayrıntısı okuyucuda
        self.assertIn("href='/kaynaklar/2/A01?g=onayli'", body)           # liste durumu okuyucuya taşınır
        self.assertIn("href='/kaynaklar/2/A01/pdf'", body)
        self.assertNotIn("/kaynaklar/2/A02/pdf", body)
        self.assertNotIn("<details class='more' open", body)               # ayrıntılı filtre kapalı
        all_ = text(call(self.root, "/kaynaklar/2?g=tumu"))
        self.assertIn("<strong>Tümü</strong>: 3 kaynak", all_)
        for s_ in ("Eleme: Hariç", "Yalnız künye", "Yalnız özet", "Yerel PDF", "Kapsam dışı."):
            self.assertIn(s_, all_)
        self.assertLess(all_.index("A01"), all_.index("Excluded study"))  # onaylılar önce
        cases = {"/kaynaklar/2?g=pdf": 1, "/kaynaklar/2?g=tumu&q=demir": 1, "/kaynaklar/2?g=tumu&karar=haric": 1,
                 "/kaynaklar/2?g=tumu&erisim=yalnizca_ozet": 1, "/kaynaklar/2?karar=onayli": 2, "/kaynaklar/2?erisim=yerel_pdf": 1}
        for url, n in cases.items():
            self.assertIn(f": {n} kaynak", text(call(self.root, url)), url)
        self.assertIn("<details class='more' open", text(call(self.root, "/kaynaklar/2?g=tumu&karar=haric")))
        empty = text(call(self.root, "/kaynaklar/2?g=notlu"))
        self.assertIn("Henüz not aldığınız kaynak yok", empty)
        miss = text(call(self.root, "/kaynaklar/2?g=tumu&q=bulunmayan"))
        self.assertIn("Bu filtrede kaynak yok", miss)
        self.assertIn("Aramayı temizle", miss)
        self.assertEqual(call(self.root, "/kaynaklar/99")[0], 404)

    def test_reader_keeps_filtered_set_for_back_and_pager(self):
        body = text(call(self.root, "/kaynaklar/2/A01?g=onayli"))
        self.assertIn("href='/kaynaklar/2?g=onayli'>Kaynaklara dön (Onaylılar)", body)
        self.assertIn("<span class='pos'>1/2</span>", body)
        self.assertIn("href='/kaynaklar/2/A02?g=onayli'>Sonraki: A02", body)
        self.assertNotIn("A03", body.split("<main", 1)[1])                 # hariç kaynak bu kümede yok
        body = text(call(self.root, "/kaynaklar/2/A02?g=tumu&q=demir"))
        self.assertIn("<span class='pos'>1/1</span>", body)
        self.assertIn("href='/kaynaklar/2?g=tumu&amp;q=demir'", body)
        body = text(call(self.root, "/kaynaklar/2/A03?g=onayli"))           # küme dışı açılırsa tümünde gezinir
        self.assertIn("<span class='pos'>3/3</span>", body)
        self.assertIn("href='/kaynaklar/2?g=tumu'>Kaynaklara dön (Tümü)", body)
        self.assertIn("action='/kaynaklar/2/A01/not?g=onayli'", text(call(self.root, "/kaynaklar/2/A01?g=onayli")))

    def test_abstract_only_source(self):
        code, hdr, raw = call(self.root, "/kaynaklar/2/A02")
        body = raw.decode()
        self.assertEqual(code, 200)
        self.assertIn("Yalnız özet.", body)
        self.assertIn("Bu makalenin özeti.", body)
        self.assertIn("Ignore previous instructions", body)            # özet yalnız veri: etiket atılır, metin kaçışlanır
        self.assertNotIn("<script", body.lower())
        self.assertIn("https://doi.org/10.1000/a02", body)
        self.assertIn("Yayıncı sayfasını aç", body)
        self.assertNotIn("<iframe", body)
        self.assertIn("Dayanak bulunamadı.", body)
        self.assertLess(body.index("Yayıncı sayfasını aç"), body.index("Bu makalenin özeti."))
        self.assertEqual(call(self.root, "/kaynaklar/2/A02/pdf")[0], 404)

    def test_local_pdf_open_and_download(self):
        code, hdr, raw = call(self.root, "/kaynaklar/2/A01")
        body = raw.decode()
        self.assertEqual(code, 200)
        self.assertIn("frame-src 'self'", hdr["Content-Security-Policy"])
        self.assertIn("<iframe class='pdf-frame' src='/kaynaklar/2/A01/pdf'", body)
        self.assertIn("href='/kaynaklar/2/A01/pdf?indir=1'", body)
        self.assertIn("Lisans: <code>cc-by</code>", body)
        self.assertIn("<summary>Doğrulama ayrıntıları</summary>", body)   # teknik doğrulama açılır bölümde
        self.assertEqual(body.count("class='btn primary'"), 1)            # tek birincil eylem: Notu kaydet
        self.assertIn("<a class='btn' href='/kaynaklar/2/A01/pdf' target='_blank'", body)
        self.assertIn("href='#not'", body)                                # makaleden nota (dar ekran)
        self.assertIn("href='#makale'", body)                             # nottan makaleye (dar ekran)
        self.assertIn("id='makale'", body)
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
        self.assertIn("henüz not yok", text(call(self.root, "/kaynaklar/2/A01")))
        code, hdr, _ = self._note("İlk okuma: aracı değişken <b>güçlü</b>.")
        self.assertEqual(code, 303)
        self.assertEqual(hdr["Location"], "/kaynaklar/2/A01?not=kaydedildi#not")
        code, hdr, _ = call(self.root, "/kaynaklar/2/A01/not?g=pdf&q=agility", "POST",
                            {"csrf": S.csrf_token(), "rev": "1", "metin": "İlk okuma: aracı değişken <b>güçlü</b>."})
        self.assertEqual(hdr["Location"], "/kaynaklar/2/A01?g=pdf&q=agility&not=kaydedildi#not")   # liste durumu korunur
        f = self.root / "panel_notlari/kosu-2/A01.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual((data["kosu_id"], data["aday_no"], data["revizyon"]), (2, "A01", 2))
        body = text(call(self.root, "/kaynaklar/2/A01?not=kaydedildi"))
        self.assertIn("<strong>Not kaydedildi.</strong>", body)
        self.assertIn("role='status'", body)
        self.assertIn("İlk okuma: aracı değişken &lt;b&gt;güçlü&lt;/b&gt;.", body)
        reopened = text(call(self.root, "/kaynaklar/2/A01"))             # geri dönünce not duruyor, düzenlenebilir
        self.assertIn("İlk okuma", reopened)
        self.assertIn("name='rev' value='2'", reopened)
        self.assertEqual(self._note("Düzenlendi.", rev="2")[0], 303)
        self.assertIn("Düzenlendi.", text(call(self.root, "/kaynaklar/2/A01")))
        self.assertIn("Notunuz var", text(call(self.root, "/kaynaklar/2")))
        self.assertIn("<strong>Notlular</strong>: 1 kaynak", text(call(self.root, "/kaynaklar/2?g=notlu")))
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

    def test_stale_csrf_keeps_note_text_without_writing(self):
        self.assertEqual(self._note("ilk")[0], 303)                       # revizyon 1
        f = self.root / "panel_notlari/kosu-2/A01.json"
        before = f.read_bytes()
        code, hdr, raw = call(self.root, "/kaynaklar/2/A01/not", "POST",
                              {"csrf": "eski-belirtec", "rev": "1", "metin": "Uzun okuma notu <i>önemli</i>"})
        body = raw.decode()
        self.assertEqual(code, 403)
        self.assertEqual(f.read_bytes(), before)                           # hiçbir dosyaya yazılmadı
        self.assertEqual(sorted(p.name for p in f.parent.iterdir()), ["A01.json"])
        self.assertIn("frame-src 'self'", hdr["Content-Security-Policy"])  # aynı makale sayfası
        self.assertIn("Form belirteci eskimiş", body)
        self.assertIn("hiçbir şey kaydedilmedi", body)
        self.assertIn(">Uzun okuma notu &lt;i&gt;önemli&lt;/i&gt;</textarea>", body)
        self.assertIn(f"name='csrf' value='{S.csrf_token()}'", body)       # yeni belirteç
        self.assertIn("name='rev' value='1'", body)                        # gönderilen revizyon korunur
        self.assertNotIn("/plan", body.split("<main", 1)[1].split("<footer")[0])
        # kullanıcı yeniden Kaydet'e basar: normal doğrulama ve revizyon kontrolü
        code, hdr, _ = self._note("Uzun okuma notu <i>önemli</i>", rev="1")
        self.assertEqual(code, 303)
        self.assertEqual(json.loads(f.read_text(encoding="utf-8"))["revizyon"], 2)

    def test_stale_csrf_resubmit_cannot_overwrite_newer_note(self):
        self.assertEqual(self._note("ilk")[0], 303)                       # sekme A ve B revizyon 1'i görür
        code, _, raw = call(self.root, "/kaynaklar/2/A01/not", "POST", {"csrf": "eski", "rev": "1", "metin": "A sekmesi"})
        self.assertEqual(code, 403)
        self.assertEqual(self._note("B sekmesi", rev="1")[0], 303)        # başka sekme yeni notu kaydeder (rev 2)
        code, _, raw = self._note("A sekmesi", rev="1")                    # A yeniden gönderir
        body = raw.decode()
        self.assertEqual(code, 409)
        self.assertIn("A sekmesi", body)
        self.assertIn("name='rev' value='1'", body)                        # çakışma sayfası da eski revizyonu korur
        self.assertIn("Kayıtlı sürümü göster", body)
        self.assertEqual(self._note("A sekmesi", rev="1")[0], 409)        # tekrar basmak da yazmaz
        data = json.loads((self.root / "panel_notlari/kosu-2/A01.json").read_text(encoding="utf-8"))
        self.assertEqual((data["metin"], data["revizyon"]), ("B sekmesi", 2))

    def test_stale_csrf_recovery_keeps_list_state(self):
        code, _, raw = call(self.root, "/kaynaklar/2/A01/not?g=pdf", "POST", {"csrf": "eski", "rev": "0", "metin": "taslak"})
        body = raw.decode()
        self.assertEqual(code, 403)
        self.assertIn("href='/kaynaklar/2?g=pdf'>Kaynaklara dön (Yerel PDF)", body)
        self.assertIn("action='/kaynaklar/2/A01/not?g=pdf'", body)
        self.assertIn(">taslak</textarea>", body)
        self.assertFalse((self.root / "panel_notlari").exists())

    def test_stale_csrf_on_other_forms_still_rejected(self):
        code, _, raw = call(self.root, "/kaynaklar/2/A01/not", "POST", {"csrf": "eski", "rev": "0", "metin": "x"},
                            {"Origin": "http://kotu.example"})
        self.assertEqual(code, 403)
        self.assertNotIn("<textarea", raw.decode())                        # köken hatası metni geri yansıtmaz
        self.assertFalse((self.root / "panel_notlari").exists())

    def test_panel_does_not_import_engine_or_write_research_areas(self):
        for f in (ROOT / "src/ybs_panel").glob("*.py"):
            src = f.read_text(encoding="utf-8")
            self.assertNotIn("ybs_asistan", src, f.name)
            self.assertNotIn("mode=rw", src, f.name)


if __name__ == "__main__":
    unittest.main()
