"""Panel: Bugün ekranı, Kaynaklar, makale okuyucu, yerel PDF ve kişisel notlar — ağ yok."""
import hashlib
import io
import json
import os
import re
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
        self.assertIn("id='kaynakca'", body)                               # sağ kaynakça & DOI paneli
        self.assertIn("DOI doğrula (yeni sekme)", body)
        self.assertIn("https://doi.org/10.1000/test-1", body)
        # ?gun=1 ile doğrudan 1. gün seçilebiliyor
        body_g1 = text(call(self.root, "/?gun=1"))
        self.assertIn("Dünkü sentez başlığı", body_g1)
        self.assertIn("aria-current='page'", body_g1)
        # Derin özümseme blokları Çalış (alistirma) görünümünde: kartlar, kavram haritası, kendini sına, Feynman
        body_al = text(call(self.root, "/?gorunum=alistirma"))
        self.assertIn("Kısa bilgi kartları", body_al)                      # eğitici bilgi kartları
        self.assertIn("Araştırma neyi soruyor?", body_al)
        self.assertIn("id='kavram-haritasi'", body_al)
        self.assertIn("id='kendini-sina'", body_al)
        self.assertIn("id='feynman-ozet'", body_al)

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
        self.assertIn("Veri okuryazarlığı", body)                          # temel kavramlar çubuğu
        self.assertEqual(body.count("class='btn primary'"), 1)
        body_al = text(call(self.root, "/?gorunum=alistirma"))
        self.assertIn("Pano tasarımı ve karar kalitesi: literatür bu başlıkta ne gösteriyor?", body_al)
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

    def test_audit_ui_ux_modes_card_filter_focus_and_notebook_export(self):
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text(
            "# Önceki gün sentezi\n\n"
            "## Kısa özet\n\nAna bulgu burada.\n\n"
            "## Bulgular\n\n### Alt başlık\n\nDetaylı bulgu.\n\n"
            "## Kanıt sınırları\n\n- Kesitsel veri kullanıldı.\n\n"
            "## Yalın anlatım\n\n**Soru 1?** Yalın cevap.\n\n"
            "## Kaynakça\n\n[A01] Kaya, A. (2022). Başlık. https://doi.org/10.1000/test-1\n",
            encoding="utf-8",
        )
        # Geçmiş gün seçilince üstte ince Bugüne dön şeridi + birincil eylem "Okumaya başla"
        past = text(call(self.root, "/?gun=1"))
        self.assertIn("today-mini", past)
        self.assertIn("Bugüne dön", past)
        self.assertIn("<a class='btn primary' href='#okuma-alani'>Okumaya başla</a>", past)
        self.assertEqual(past.count("class='btn primary'"), 1)
        self.assertIn("Rapor seçenekleri", past)
        self.assertIn("Rapor seç", past)                                   # mobil seçici
        # Görünüm sekmeleri: Alıştırma modunda APA metin gizli, kartlar görünür
        al = text(call(self.root, "/?gun=1&gorunum=alistirma"))
        self.assertIn("id='bilgi-kartlari'", al)
        self.assertNotIn("aria-label='APA 7 literatür sentezi'", al)
        # Bilgi kartı kategori filtresi
        kf = text(call(self.root, "/?gun=1&kart=sinir"))
        self.assertIn("aria-current='true'>Sınırlar", kf)
        # Odak modu
        od = text(call(self.root, "/?gun=1&odak=1"))
        self.assertIn("class='focus-mode'", od)
        self.assertIn("Odak modundan çık", od)
        self.assertNotIn("id='kaynakca'", od)
        # Boş defter doğrudan son yayımlanan rapora bağlanır + Markdown indirme çalışır
        nb_empty = text(call(self.root, "/defter"))
        self.assertIn("href='/?gun=1'", nb_empty)
        call(self.root, "/ozet/1", "POST",
             {"csrf": S.csrf_token(), "rev": "0", "geri": "/?gun=1", "metin": "Markdown ihracı testi."})
        code, hdr, raw = call(self.root, "/defter/indir")
        self.assertEqual(code, 200)
        self.assertIn("ybs-calisma-defterim.md", hdr["Content-Disposition"])
        self.assertIn("Markdown ihracı testi.", raw.decode("utf-8"))

    def test_citation_preview_target_bar_drill_mode_font_size_and_resume(self):
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested', work_dir='2026-03-10_bugun' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text(
            "# Gelişmiş stüdyo testi\n\n"
            "## Kısa özet\n\nAna bulgu burada [A01, s. 4].\n\n"
            "## Bulgular\n\n### Alt başlık\n\nDetaylı bulgu [A01, s. 6].\n\n"
            "## Kanıt sınırları\n\n- Kesitsel veri kullanıldı.\n\n"
            "## Yalın anlatım\n\n**Soru 1?** Yalın cevap.\n\n"
            "## Kaynakça\n\nKaya, A., & Can, B. (2022). Analytics & agility. https://doi.org/10.1000/a01\n",
            encoding="utf-8",
        )
        # 1) Atıf önizleme kartı (.cite-pop) + kapalı <details> dışında hedef dönüş şeridi (.bib-target-bar)
        code, hdr, raw = call(self.root, "/?gun=1&gorunum=rapor")
        body = raw.decode("utf-8")
        self.assertEqual(code, 200)
        self.assertIn("class='cite-pop'", body)
        self.assertIn("class='bib-target-bar'", body)
        self.assertIn("href='#cite-A01-1'>← Okuduğum yere dön</a>", body)
        self.assertIn("ybs_son_okuma=1:rapor", hdr.get("Set-Cookie", ""))
        self.assertIn("class='read-progress'", body)
        self.assertNotIn("<script", body.lower())
        # 2) Özet ve Alıştırma modlarında ölü H2 bağlantısı yok
        oz = text(call(self.root, "/?gun=1&gorunum=ozet"))
        self.assertIn("href='#kisa-ozet'", oz)
        self.assertNotIn("href='#bulgular'", oz)
        al = text(call(self.root, "/?gun=1&gorunum=alistirma"))
        self.assertNotIn("href='#bulgular'", al)
        self.assertNotIn("href='#yalin-anlatim'", al)
        self.assertIn("href='#bilgi-kartlari'", al)
        # 3) Tek kartlık alıştırma görünümü (konum göstergesi + Yanıtı göster + sonraki kart)
        tk = text(call(self.root, "/?gun=1&gorunum=alistirma&kart_gorunum=tek&kart_no=1"))
        self.assertIn("class='drill-stage", tk)
        self.assertIn("Yanıtı göster", tk)
        self.assertIn("1 / ", tk)
        self.assertIn("Sonraki kart →", tk)
        self.assertEqual(tk.count("class='btn primary'"), 1)
        # 4) Odak modu üst kontrol çubuğu + yazı boyutu çerezi
        od = text(call(self.root, "/?gun=1&odak=1"))
        self.assertIn("class='focus-bar'", od)
        self.assertIn("← Odak modundan çık", od)
        code, hdr, _ = call(self.root, "/yazi?boyut=buyuk&geri=/?gun=1")
        self.assertEqual((code, hdr["Location"]), (303, "/?gun=1"))
        self.assertIn("ybs_yazi=buyuk", hdr["Set-Cookie"])
        big = text(call(self.root, "/?gun=1", headers={"Cookie": "ybs_yazi=buyuk"}))
        self.assertIn("data-text-size='buyuk'", big)
        # 5) Kaldığın yerden devam et şeridi (farklı görünüm/gün açıkken)
        res = text(call(self.root, "/", headers={"Cookie": "ybs_son_okuma=1:rapor"}))
        self.assertIn("class='resume-pill'", res)
        self.assertIn("Kaldığın yerden devam et →", res)
        # 6) /rapor/<key> ekranında birincil eylem görünür Okumaya başla olur
        rdr = text(call(self.root, "/rapor/2026-03-09_dun"))
        self.assertIn("<a class='btn primary' href='#okuma-alani'>Okumaya başla</a>", rdr)
        self.assertEqual(rdr.count("class='btn primary'"), 1)

    def test_comfort_spaced_repetition_anki_export_and_archive_fulltext(self):
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested', work_dir='2026-03-10_bugun' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text(
            "# Süreç modelleri sentezi\n\n"
            "## Kısa özet\n\nCRISP-DM uyarlamaları proje başarısını artırır [A01, s. 4].\n\n"
            "## Bulgular\n\n### Çevik döngü\n\nVeri hazırlama aşaması en kritik darboğazdır.\n\n"
            "## Kanıt sınırları\n\n- Örneklem çoğunlukla Avrupa merkezli.\n\n"
            "## Yalın anlatım\n\n**CRISP-DM nedir?** Altı aşamalı veri madenciliği döngüsüdür.\n\n"
            "## Kaynakça\n\nKaya, A., & Can, B. (2022). Analytics & agility. https://doi.org/10.1000/a01\n",
            encoding="utf-8",
        )
        # 1) Okuma konforu (/konfor) çerezi: Serif + Geniş + Ferah
        code, hdr, _ = call(self.root, "/konfor?font=serif&genislik=genis&aralik=ferah&geri=/?gun=1")
        self.assertEqual((code, hdr["Location"]), (303, "/?gun=1"))
        self.assertIn("ybs_konfor=serif:genis:ferah", hdr["Set-Cookie"])
        cmf = text(call(self.root, "/?gun=1", headers={"Cookie": "ybs_konfor=serif:genis:ferah"}))
        self.assertIn("data-font='serif'", cmf)
        self.assertIn("data-measure='genis'", cmf)
        self.assertIn("data-lh='ferah'", cmf)
        # 2) Tek kart öz-değerlendirme (POST /kart-puan/1) -> Tekrar kuyruğu + pekiştirme sayacı + 3 adımlı yol
        tk = text(call(self.root, "/?gun=1&gorunum=alistirma&kart_gorunum=tek&kart_no=1"))
        self.assertIn("class='journey-bar'", tk)
        self.assertIn("Tekrar et (bugün)", tk)
        self.assertIn("Biliyorum (+7g)", tk)
        m = re.search(r"name='kart_key' value='([^']+)'", tk)
        self.assertIsNotNone(m)
        ckey = m.group(1)
        code, hdr, _ = call(self.root, "/kart-puan/1", "POST", {
            "csrf": S.csrf_token(), "kart_key": ckey, "puan": "tekrar", "geri": "/?gun=1&gorunum=alistirma&kart_gorunum=tek&kart_no=2"
        })
        self.assertEqual(code, 303)
        home_due = text(call(self.root, "/"))
        self.assertIn("class='due-banner'", home_due)
        self.assertIn("1 bilgi kartı", home_due)
        call(self.root, "/kart-puan/1", "POST", {
            "csrf": S.csrf_token(), "kart_key": ckey, "puan": "bildim", "geri": "/?gun=1&gorunum=alistirma"
        })
        al_after = text(call(self.root, "/?gun=1&gorunum=alistirma"))
        self.assertIn("<strong>1/", al_after)
        self.assertIn("kart pekiştirildi", al_after)
        # 3) Anki (.tsv) kart dışa aktarımı
        code, hdr, raw = call(self.root, "/kartlar/indir/1")
        self.assertEqual(code, 200)
        self.assertIn("ybs-kartlar-kosu-1.tsv", hdr["Content-Disposition"])
        tsv = raw.decode("utf-8")
        self.assertIn("CRISP-DM nedir?\t", tsv)
        # 4) Arşiv tam metin araması ve vurgulanan bağlam parçası
        ar = text(call(self.root, "/arsiv?q=darbo%C4%9Faz"))
        self.assertIn("class='arch-snippet'", ar)
        self.assertIn("<mark>darboğaz</mark>", ar)
        # 5) Manuel Açık / Koyu tema modu + Konfor sıfırlama + Yan menü arama & Yukarı çık
        code, hdr, _ = call(self.root, "/mod?mod=acik&geri=/?gun=1")
        self.assertEqual((code, hdr["Location"]), (303, "/?gun=1"))
        self.assertIn("ybs_mod=acik", hdr["Set-Cookie"])
        light = text(call(self.root, "/?gun=1", headers={"Cookie": "ybs_mod=acik"}))
        self.assertIn("data-theme='acik'", light)
        self.assertIn("class='side-find'", light)
        self.assertIn("class='back-top'", light)
        self.assertIn("class='learn-meter'", light)
        code, hdr, _ = call(self.root, "/konfor?sifirla=1&geri=/?gun=1")
        self.assertEqual((code, hdr["Location"]), (303, "/?gun=1"))
        # 6) Tek kart tur bitiş özeti + Defterde kart sekmesi ve Markdown ihracı
        done_v = text(call(self.root, "/?gun=1&gorunum=alistirma&kart_gorunum=tek&tur_bitti=1"))
        self.assertIn("Alıştırma turu tamamlandı!", done_v)
        nb = text(call(self.root, "/defter"))
        self.assertIn("Tekrar bekleyen kartlar", nb)
        self.assertIn("class='nb-cards-row'", nb)
        nb_md = call(self.root, "/defter/indir")[2].decode("utf-8")
        self.assertIn("Bilgi kartları:", nb_md)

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

    def test_ozet_stale_csrf_and_conflict_keep_text(self):
        code, _, _ = call(self.root, "/ozet/2", "POST",
                          {"csrf": S.csrf_token(), "rev": "0", "metin": "ilk özet", "geri": "/?gun=2"})
        self.assertEqual(code, 303)
        f = self.root / "panel_notlari/kosu-2/OZET.json"
        before = f.read_bytes()
        # Eski CSRF belirteci: yazmaz, metni korur ve yeni belirteçle form sunar
        code, _, raw = call(self.root, "/ozet/2", "POST",
                            {"csrf": "eski", "rev": "1", "metin": "Yeni uzun özet <b>test</b>", "geri": "/?gun=2"})
        body = raw.decode()
        self.assertEqual(code, 403)
        self.assertEqual(f.read_bytes(), before)
        self.assertIn(">Yeni uzun özet &lt;b&gt;test&lt;/b&gt;</textarea>", body)
        self.assertIn(f"name='csrf' value='{S.csrf_token()}'", body)
        # Revizyon çakışması: yazmaz, 409 döner ve metni korur
        code, _, raw = call(self.root, "/ozet/2", "POST",
                            {"csrf": S.csrf_token(), "rev": "0", "metin": "Çakışan özet", "geri": "/?gun=2"})
        self.assertEqual(code, 409)
        self.assertEqual(f.read_bytes(), before)
        self.assertIn(">Çakışan özet</textarea>", raw.decode())

    def test_konfor_reset_has_security_headers_and_safe_redirect(self):
        code, hdr, _ = call(self.root, "/konfor?sifirla=1&geri=/")
        self.assertEqual(code, 303)
        self.assertEqual(hdr["Location"], "/")
        self.assertIn("default-src 'none'", hdr["Content-Security-Policy"])
        self.assertEqual(hdr["X-Content-Type-Options"], "nosniff")
        self.assertEqual(hdr["Cache-Control"], "no-store")
        # Ters eğik çizgiyle yönlendirme koruması
        code, hdr, _ = call(self.root, r"/konfor?sifirla=1&geri=/\kotu.example")
        self.assertEqual(code, 303)
        self.assertEqual(hdr["Location"], "/")

    def test_markdown_separator_only_table_does_not_crash(self):
        from ybs_panel.markdown import render_markdown
        html_out, _ = render_markdown("|---|---|\n\nSonraki paragraf")
        self.assertIn("<p>Sonraki paragraf</p>", html_out)

    def test_rate_card_concurrent_threads_no_conflict(self):
        import threading
        from ybs_panel.notestore import NoteStore
        ns = NoteStore(self.root / "panel_notlari")
        errors: list[Exception] = []

        def worker(i: int):
            try:
                ns.rate_card(2, f"k000000{i}", "bildim", "2026-12-11", "2026-12-18")
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        ratings, rev = ns.card_ratings(2)
        self.assertEqual(len(ratings), 6)
        self.assertEqual(rev, 6)

    def test_with_qs_does_not_double_encode(self):
        from ybs_panel.study import _with_qs
        url = _with_qs("/rapor/x?surum=v%201", gorunum="ozet")
        self.assertIn("surum=v%201", url)
        self.assertNotIn("%2520", url)
        self.assertIn("gorunum=ozet", url)

    def test_last_read_cookie_updated_on_view_switch_and_reader(self):
        rep = self.root / "reports/2026-03-10/bugun/rapor.md"
        rep.parent.mkdir(parents=True, exist_ok=True)
        rep.write_text("# Bugün Raporu\n\n## Yönetici Özeti\n\nKısa özet.\n", encoding="utf-8")
        # Düz '/' son okuma çerezini ezmez
        code, hdr, _ = call(self.root, "/")
        self.assertEqual(code, 200)
        self.assertNotIn("ybs_son_okuma=", hdr.get("Set-Cookie", ""))
        # Görünüm değişiminde çerez yazılır
        code, hdr, _ = call(self.root, "/?gorunum=alistirma")
        self.assertEqual(code, 200)
        self.assertIn("ybs_son_okuma=2:alistirma", hdr.get("Set-Cookie", ""))
        # Rapor okuyucuda da çerez güncellenir
        code, hdr, _ = call(self.root, "/rapor/2026-03-10_bugun?gorunum=rapor")
        self.assertEqual(code, 200)
        self.assertIn("ybs_son_okuma=2:rapor", hdr.get("Set-Cookie", ""))

    def test_reading_studio_ui_ux_fixes_a_to_e(self):
        import re as _re
        from collections import Counter
        from ybs_panel.styles import CSS
        self._select()
        self._db("UPDATE runs SET status='done', stage='wiki_ingested', work_dir='2026-03-10_bugun' WHERE id=1")
        self._db("UPDATE runs SET status='running', stage='synthesized' WHERE id=2")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True, exist_ok=True)
        rep.write_text(
            "# Süreç modelleri sentezi\n\n"
            "## Kısa özet\n\nİlk bulgu burada (Kaya & Can, 2022, PDF s. 2) [A01, s. 2].\n\n"
            "## Bulgular\n\n### Ana temalar\n\nİkinci atıf (Kaya & Can, 2022, PDF s. 5) [A01, s. 5].\n\n"
            "## Ayrışan bulgular ve boşluklar\n\nFarklı görüşler mevcuttur.\n\n"
            "## Kanıt sınırları\n\n- Kesitsel tasarım kullanıldı.\n\n"
            "## Yalın anlatım\n\n**Temel soru?** Kısa cevap (Kaya & Can, 2022) [A01, s. 2].\n\n"
            "## Kaynakça\n\nBalt, E., Salmi, S., Bhulai, S., & van der Mei, R. (2025). Multi-author paper. https://doi.org/10.1000/a01\n",
            encoding="utf-8",
        )
        # A1: Açılır kart ızgaraları ortak align-items:start kuralında
        self.assertIn(".cards-grid,.quiz-list,ol.concept-flow{align-items:start}", CSS)

        # A2, A3, B1-B5, C1-C3, E: Rapor sayfası HTML denetimi
        code, hdr, raw = call(self.root, "/?gun=1&gorunum=tumu")
        self.assertEqual(code, 200)
        page = raw.decode("utf-8")
        # Betik yok (CSP uyumu)
        self.assertNotIn("<script", page.lower())
        self.assertNotIn("onclick=", page.lower())
        # A3: Sayfada yinelenen id olmamalı
        ids = _re.findall(r"\bid=['\"]([^'\"]+)['\"]", page)
        dups = {k: v for k, v in Counter(ids).items() if v > 1}
        self.assertEqual(dups, {}, f"Yinelenen HTML kimlikleri: {dups}")
        self.assertIn("id='top-q'", page)
        self.assertIn("id='side-q'", page)
        # A3: Tekil sıralı atıf kimlikleri + kaynakçada kaç kez geçtiği
        self.assertIn("id='cite-A01-1'", page)
        self.assertIn("id='cite-A01-2'", page)
        self.assertIn("id='cite-A01-3'", page)
        self.assertIn("Metinde 3 kez:", page)
        # A2: Tüm .jumpbar a[href^="#"] hedefleri sayfada var ve tekil
        jb_match = _re.search(r"<nav class='jumpbar jumpbar-wide'[^>]*>(.*?)</nav>", page, _re.S)
        self.assertIsNotNone(jb_match)
        jb_targets = _re.findall(r"href='#([^']+)'", jb_match.group(1))
        self.assertTrue(len(jb_targets) >= 4)
        id_counts = Counter(ids)
        for tgt in jb_targets:
            self.assertEqual(id_counts.get(tgt, 0), 1, f"Jumpbar hedefi #{tgt} sayfada tekil değil")
        self.assertIn("↑ Bölümler", page)
        self.assertIn("--jump-h:", CSS)
        self.assertIn("scroll-padding-top:", CSS)
        self.assertIn("prefers-reduced-motion", CSS)
        # B1: Eyebrow + bilgi çipleri + Hakemli <details> açıklaması
        self.assertIn("class='studio-eyebrow'", page)
        self.assertIn("class='meta-chips'", page)
        self.assertIn("class='meta-explain'", page)
        # B2: 3 görünüm sekmesi + Hepsini tek sayfada göster
        self.assertIn("Hızlı bakış", page)
        self.assertIn(">Oku<", page)
        self.assertIn(">Çalış<", page)
        self.assertIn("Hepsini tek sayfada göster", page)
        # B3: 3'lü okuma durumu seçicisi + Tekrar okuyacağım + ⋯ Seçenekler
        self.assertIn("○ Okunmadı", page)
        self.assertIn("✓ Okudum", page)
        self.assertIn("↻ Tekrar okuyacağım", page)
        self.assertIn("⋯ Seçenekler", page)
        # B3: Okudum işaretlenince birincil eylem "Kartlarla çalış" olur
        call(self.root, "/durum/1", "POST",
             {"csrf": S.csrf_token(), "rev": "0", "geri": "/?gun=1", "durum": "okudum"})
        read_page = text(call(self.root, "/?gun=1"))
        self.assertIn("Kartlarla çalış", read_page)
        self.assertEqual(read_page.count("class='btn primary'"), 1)
        # B4: Bölüm sayısı + ilerleme şeridi + sağ sütun İçindekiler + ?bolum çerezi
        self.assertIn("Bu raporda <strong>", page)
        self.assertIn("class='studio-toc'", page)
        c_b, h_b, _ = call(self.root, "/?gun=1&bolum=bulgular")
        self.assertEqual(c_b, 200)
        self.assertIn("ybs_son_bolum=1:bulgular", h_b.get("Set-Cookie", ""))
        resumed = text(call(self.root, "/?gun=1", headers={"Cookie": "ybs_son_bolum=1:bulgular"}))
        self.assertIn("Bulgular bölümünden devam et →", resumed)
        # B5: Geçmiş gün bandı net metin + kapatma çerezi
        self.assertIn("Şu an <strong>1. Günü</strong> okuyorsun", page)
        c_k, h_k, _ = call(self.root, "/band-kapat?geri=/?gun=1")
        self.assertEqual((c_k, h_k["Location"]), (303, "/?gun=1"))
        self.assertIn("ybs_band_kapali=1", h_k.get("Set-Cookie", ""))
        no_band = text(call(self.root, "/?gun=1", headers={"Cookie": "ybs_band_kapali=1"}))
        self.assertNotIn("class='today-mini'", no_band)
        # C1 & C3: APA atfı doğrudan bağlantılı, gereksiz [A01, s. 2] çipi yok, kehribar callout var
        self.assertIn("class='cite-link", page)
        self.assertIn("class='cite-sup'", page)
        self.assertNotIn(">[A01, s. 2]<", page)
        self.assertIn("class='sec-callout'", page)
        # D1, D2, D3: Kısa yazar atfı + kapalı kart durum rozeti + tek kart accesskey/kbd
        self.assertIn("Balt vd. (2025) bu konuya ne katkı sunuyor?", page)
        self.assertIn("class='fc-status fc-st-new'>Yeni</span>", page)
        tk = text(call(self.root, "/?gun=1&gorunum=alistirma&kart_gorunum=tek&kart_no=1"))
        self.assertIn("accesskey='y'", tk)
        self.assertIn("<kbd>Y</kbd>", tk)
        self.assertIn("accesskey='1'", tk)
        self.assertIn("<kbd>1</kbd>", tk)
        # E: Sayfada tek H1 olmalı
        self.assertEqual(len(_re.findall(r"<h1\b", page)), 1)

    def test_pending_days_link_to_own_page_and_render_approval_view(self):
        self._select()
        # Koşu 1 yayımlanmış, Koşu 2 (bugün) ve Koşu 3 (diğer gün) onay bekliyor
        self._db("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
        rep = self.root / "reports/2026-03-09/dun/rapor.md"
        rep.parent.mkdir(parents=True)
        rep.write_text("# Dünkü yayımlanmış rapor\n\n## Kısa özet\n\nÖzet metni.\n", encoding="utf-8")

        (self.run / "eleme_ozet.md").write_text("# Bugün eleme özeti", encoding="utf-8")
        (self.run / "kaynaklar.json").unlink()
        (self.run / "onay.json").unlink()
        self._db("UPDATE runs SET status='waiting_human', stage='screened' WHERE id=2")

        run3 = self.root / "work/2026-03-11_bekleyen"
        run3.mkdir(parents=True)
        (run3 / "kosu.toml").write_text(
            'baslik = "Bekleyen üçüncü konu"\narastirma_sorusu = "Bekleyen günün araştırma sorusu nedir?"\n',
            encoding="utf-8",
        )
        (run3 / "eleme_ozet.md").write_text("# Koşu 3 eleme özeti", encoding="utf-8")
        (run3 / "adaylar.json").write_text(json.dumps([
            {"aday_no": f"A0{i}", "title": f"Makale {i}", "authors": ["Y. Yazar"], "year": 2024}
            for i in range(1, 7)
        ], ensure_ascii=False), encoding="utf-8")
        (run3 / "eleme.json").write_text(json.dumps([
            {"aday_no": "A01", "karar": "dahil"},
            {"aday_no": "A02", "karar": "dahil"},
            {"aday_no": "A03", "karar": "insana_sor"},
            {"aday_no": "A04", "karar": "haric"},
            {"aday_no": "A05", "karar": "haric"},
            {"aday_no": "A06", "karar": "haric"},
        ], ensure_ascii=False), encoding="utf-8")
        self._db("INSERT INTO topics VALUES(3,'Bekleyen üçüncü konu','bekleyen')")
        self._db(
            "INSERT INTO runs VALUES(3,3,'2026-03-11','waiting_human','screened',?,'t','2026-03-11T09:00:00+00:00',NULL)",
            (str(run3),),
        )

        before = snapshot(self.root / "raw", self.root / "work", self.root / "reports", self.root / "wiki", self.root / "state")

        home = text(call(self.root, "/"))
        # Gün şeridinde ve mobil menüde bekleyen günler "/" yerine "/?gun=N" adresine gider
        self.assertIn("<a class='day-pill pending' href='/?gun=2'", home)
        self.assertIn("<a class='day-pill pending' href='/?gun=3'", home)
        self.assertNotIn("<a class='day-pill pending' href='/'", home)

        # /rapor/ sayfasındaki gün şeridinde de bekleyen gün kendi sayfasına gider
        rdr = text(call(self.root, "/rapor/2026-03-09_dun"))
        self.assertIn("<a class='day-pill pending' href='/?gun=3'", rdr)

        # /?gun=3 sayfası Koşu 3'ün onay bekleyen görünümünü açar
        code, hdr, raw = call(self.root, "/?gun=3")
        self.assertEqual(code, 200)
        page = raw.decode("utf-8")
        self.assertIn("Bekleyen üçüncü konu", page)
        self.assertIn("Bekleyen günün araştırma sorusu nedir?", page)
        self.assertIn("Elendi: tamamlandı", page)
        self.assertIn("Onaylandı: sıradaki", page)
        self.assertIn("Karar bekleniyor", page)
        self.assertIn("<a class='btn primary' href='/w/2026-03-11_bekleyen/eleme_ozet.md'>Eleme özetini incele</a>", page)
        self.assertIn("<a class='link-more' href='/kaynaklar/3'>Kaynakları aç</a>", page)
        self.assertIn("Dahil: 2", page)
        self.assertIn("İnsana sor: 1", page)
        self.assertIn("Hariç: 3", page)
        self.assertIn("href='/?gun=3' aria-current='page'", page)
        self.assertEqual(page.count("class='btn primary'"), 1)
        self.assertNotIn("Dünkü yayımlanmış rapor", page)
        self.assertNotIn("ybs_son_okuma=3:", hdr.get("Set-Cookie", ""))

        after = snapshot(self.root / "raw", self.root / "work", self.root / "reports", self.root / "wiki", self.root / "state")
        self.assertEqual(before, after)

    def test_sources_pre_approval_missing_kaynaklar_has_no_warning_but_corrupt_warns(self):
        self._db("UPDATE runs SET status='waiting_human', stage='screened' WHERE id=2")
        (self.run / "kaynaklar.json").unlink()
        (self.run / "onay.json").unlink()

        code, _, raw = call(self.root, "/kaynaklar/2")
        self.assertEqual(code, 200)
        body = raw.decode("utf-8")
        self.assertNotIn("Kaynak listesi eksik olabilir", body)
        self.assertNotIn("Okunamayan dosyalar", body)
        self.assertNotIn("class='note warn'", body)
        self.assertIn("onaydan sonra", body)
        self.assertIn("<strong>Tümü</strong>: 3 kaynak", body)

        # Dosya var ama bozuksa uyarı aynen gösterilir
        (self.run / "kaynaklar.json").write_text("{bozuk json", encoding="utf-8")
        corrupt = text(call(self.root, "/kaynaklar/2"))
        self.assertIn("class='note warn'", corrupt)
        self.assertIn("Kaynak listesi eksik olabilir", corrupt)
        self.assertIn("kaynaklar.json", corrupt)

        # Onay sonrası aşamada kaynaklar.json yoksa yine uyarı gösterilir
        (self.run / "kaynaklar.json").unlink()
        self._db("UPDATE runs SET status='running', stage='fetched' WHERE id=2")
        post = text(call(self.root, "/kaynaklar/2"))
        self.assertIn("class='note warn'", post)
        self.assertIn("kaynaklar.json", post)

    def test_top_level_pdf_kimlik_verifies_pdf_with_is_oa_and_license(self):
        # Gerçek motor çıktısı biçimi: pdf_kimlik doğrudan sayfalar.<aday>.pdf_kimlik altında
        engine_pages = {"sayfalar": {"A01": {
            "kontrol_tarihi": "2026-03-10T10:00:00+03:00",
            "makale_sayfasi": {"url": "https://doi.org/10.1000/a01", "http": 200},
            "pdf": {"url": "https://example.org/a01.pdf", "http": 200, "pdf": True},
            "pdf_kimlik": {
                "durum": "indirildi",
                "raw_path": str(self.pdf),
                "raw_sha256": self.digest,
                "metin_kimlik": {"surum": 1, "karar": "dogrulandi", "dayanak": ["başlık ilk sayfada"]},
            },
        }}}
        # 1) makale_sayfasi.lisans yok, is_oa=True -> PDF açılır
        self._write_run(**{"sayfa_kontrol.json": engine_pages})
        page = text(call(self.root, "/kaynaklar/2/A01"))
        self.assertIn("<iframe class='pdf-frame' src='/kaynaklar/2/A01/pdf'", page)
        self.assertNotIn("kimlik kaydı yok", page)
        code, hdr, data = call(self.root, "/kaynaklar/2/A01/pdf")
        self.assertEqual((code, hdr["Content-Type"], data), (200, "application/pdf", PDF))
        self.assertIn(">Yerel PDF<span>1</span>", text(call(self.root, "/kaynaklar/2")))

        # 2) makale_sayfasi.lisans varsa is_oa=False olsa da PDF açılır ve lisans gösterilir
        cands_no_oa = json.loads((self.run / "adaylar.json").read_text(encoding="utf-8"))
        cands_no_oa[0]["is_oa"] = False
        pages_with_lic = json.loads(json.dumps(engine_pages))
        pages_with_lic["sayfalar"]["A01"]["makale_sayfasi"]["lisans"] = "cc-by"
        self._write_run(**{"adaylar.json": cands_no_oa, "sayfa_kontrol.json": pages_with_lic})
        page_lic = text(call(self.root, "/kaynaklar/2/A01"))
        self.assertIn("<iframe class='pdf-frame' src='/kaynaklar/2/A01/pdf'", page_lic)
        self.assertIn("Lisans: <code>cc-by</code>", page_lic)
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/pdf")[0], 200)

        # 3) lisans yok ve is_oa=None -> PDF paylaşılmaz ama kimlik kaydı yok denmez; çıkarılmış metin görünür
        cands_none_oa = json.loads(json.dumps(cands_no_oa))
        cands_none_oa[0]["is_oa"] = None
        self._write_run(**{"adaylar.json": cands_none_oa, "sayfa_kontrol.json": engine_pages})
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/pdf")[0], 404)
        page_no_oa = text(call(self.root, "/kaynaklar/2/A01"))
        self.assertIn("Açık erişim lisansı veya OA işareti kayıtlı değil", page_no_oa)
        self.assertNotIn("kimlik kaydı yok", page_no_oa)
        self.assertIn("Tam metin gövdesi.", page_no_oa)

        # 4) Üst düzey pdf_kimlik belirsizse PDF reddedilir
        pages_uncertain = json.loads(json.dumps(engine_pages))
        pages_uncertain["sayfalar"]["A01"]["pdf_kimlik"]["metin_kimlik"]["karar"] = "belirsiz"
        self._write_run(**{"sayfa_kontrol.json": pages_uncertain})
        self.assertEqual(call(self.root, "/kaynaklar/2/A01/pdf")[0], 404)
        self.assertIn("PDF kimliği doğrulanmamış", text(call(self.root, "/kaynaklar/2/A01")))

    def test_extracted_text_shown_without_pdf_and_abstract_only_keeps_label(self):
        # Yalnız özet kaynakta PDF yok ama metin/A02.txt okunabilir; "yalnız özet" etiketi korunur
        page_a02 = text(call(self.root, "/kaynaklar/2/A02"))
        self.assertIn("<strong>Yalnız özet.</strong>", page_a02)
        self.assertIn("Çıkarılmış metin (yalnız özet)", page_a02)
        self.assertIn("Özet dosyası.", page_a02)
        self.assertNotIn("<iframe", page_a02)


if __name__ == "__main__":
    unittest.main()
