"""Panel sertleştirme: GET Host denetimi, HEAD, 404, hata günlüğü, sayfalama, kart zamanlaması, açık tema CSS — ağ yok."""
import re
import unittest
from pathlib import Path

from ybs_panel import server as S
from ybs_panel import styles
from ybs_panel.notestore import NoteStore, is_due, schedule

import test_panel_kaynaklar as K
from test_panel_kaynaklar import PORT, call, text


class HardeningTest(unittest.TestCase):
    def setUp(self):
        self.base = K.SourcesPanelTest()
        self.base.setUp()
        self.root: Path = self.base.root
        S.Handler.log_path = None

    def tearDown(self):
        S.Handler.log_path = None
        self.base.tearDown()

    # ------------------------------------------------------------ Host / HEAD / 404
    def test_get_rejects_foreign_host(self):
        code, _, body = call(self.root, "/w/", headers={"Host": f"evil.example:{PORT}"})
        self.assertEqual(code, 421)
        self.assertNotIn(b"<ul class='files'>", body)
        code, _, _ = call(self.root, "/", headers={"Host": None})
        self.assertEqual(code, 421)
        for host in (f"127.0.0.1:{PORT}", f"localhost:{PORT}", f"[::1]:{PORT}"):
            self.assertEqual(call(self.root, "/", headers={"Host": host})[0], 200)

    def test_head_sends_headers_without_body(self):
        h = S.Handler.__new__(S.Handler)
        call(self.root, "/")                    # sınıf yollarını kurar
        import io
        h.headers = {"Host": f"127.0.0.1:{PORT}"}
        h.path, h.wfile, h.headers_out, h.code = "/", io.BytesIO(), {}, None
        h.send_response = lambda code, msg=None: setattr(h, "code", code)
        h.send_header = lambda k, v: h.headers_out.__setitem__(k, v)
        h.end_headers = lambda: None
        h.do_HEAD()
        self.assertEqual(h.code, 200)
        self.assertIn("X-YBS-Panel", h.headers_out)
        self.assertGreater(int(h.headers_out["Content-Length"]), 0)
        self.assertEqual(h.wfile.getvalue(), b"")

    def test_unknown_report_is_404(self):
        code, _, body = call(self.root, "/rapor/olmayan-kayit")
        self.assertEqual(code, 404)
        self.assertIn("bulunamadı", body.decode("utf-8"))

    # ------------------------------------------------------------ hata yakalama
    def test_unexpected_error_renders_500_and_logs(self):
        log = self.root / "logs" / "panel.log"
        S.Handler.log_path = log
        orig = S.view_notebook

        def boom(*a, **k):
            raise RuntimeError("deneme-hatasi")
        S.view_notebook = boom
        try:
            code, _, body = call(self.root, "/defter")
        finally:
            S.view_notebook = orig
        self.assertEqual(code, 500)
        page = body.decode("utf-8")
        self.assertIn("Beklenmeyen bir hata oluştu", page)
        self.assertNotIn("deneme-hatasi", page)               # ayrıntı sayfaya sızmaz
        self.assertIn("deneme-hatasi", log.read_text(encoding="utf-8"))

    # ------------------------------------------------------------ sayfalama
    def test_sources_list_is_paginated(self):
        cands = [{"aday_no": f"A{i:02d}", "title": f"Makale {i}", "authors": ["X. Y"], "year": 2024,
                  "venue": "V", "doi": "", "abstract": ""} for i in range(1, 121)]
        self.base._write_run(**{"adaylar.json": cands})
        p1 = text(call(self.root, "/kaynaklar/2?g=tumu"))
        self.assertEqual(p1.count("<span class='code'>"), S.PAGE_SIZE)
        self.assertIn("Sayfa 1 / 3", p1)
        self.assertIn("Sonraki sayfa", p1)
        self.assertNotIn("Önceki sayfa", p1)
        p3 = text(call(self.root, "/kaynaklar/2?g=tumu&s=3"))
        self.assertEqual(p3.count("<span class='code'>"), 20)
        self.assertIn("Sayfa 3 / 3 · 101–120 / 120", p3)
        self.assertIn("start='101'", p3)
        # Sayfa numarası makale bağlantılarında taşınır, hızlı filtrelerde sıfırlanır.
        self.assertIn("/kaynaklar/2/A101?g=tumu&amp;s=3", p3)
        quick = re.search(r"<nav class='quick'.*?</nav>", p3, re.S).group(0)
        self.assertNotIn("s=3", quick)
        # Aralık dışı sayfa son sayfaya sıkışır; geçersiz değer yok sayılır.
        self.assertIn("Sayfa 3 / 3", text(call(self.root, "/kaynaklar/2?g=tumu&s=99")))
        self.assertIn("Sayfa 1 / 3", text(call(self.root, "/kaynaklar/2?g=tumu&s=abc")))

    # ------------------------------------------------------------ kart zamanlaması
    def test_schedule_sm2(self):
        first = schedule(None, "bildim")
        self.assertEqual(first["aralik"], 7)
        second = schedule(first, "bildim")
        self.assertGreater(second["aralik"], 7)             # başarılı tekrarda aralık uzar
        self.assertEqual(schedule(None, "zor")["aralik"], 3)
        again = schedule(second, "tekrar")
        self.assertEqual((again["aralik"], again["seri"]), (0, 0))
        self.assertLess(again["kolaylik"], second["kolaylik"])
        low = {"kolaylik": 1.3, "aralik": 5}
        self.assertEqual(schedule(low, "tekrar")["kolaylik"], 1.3)  # alt sınır
        with self.assertRaises(ValueError):
            schedule(None, "kotu")

    def test_due_count_uses_next_date_only(self):
        ns = NoteStore(self.root / "panel_notlari")
        ns.rate_card(2, "k1", "tekrar", "2026-03-10")        # bugün yeniden sorulur
        ns.rate_card(2, "k2", "bildim", "2026-03-10")        # 7 gün sonra
        ns.rate_card(2, "k3", "zor", "2026-03-10")           # 3 gün sonra
        self.assertEqual(ns.due_cards_count(2, "2026-03-10"), {"toplam_puanli": 3, "bildim": 1, "tekrar_bekleyen": 1})
        self.assertEqual(ns.due_cards_count(2, "2026-03-13")["tekrar_bekleyen"], 2)
        # Vadesi gelen "bildim" kartı aynı anda pekiştirilmiş sayılmaz.
        self.assertEqual(ns.due_cards_count(2, "2026-03-17"), {"toplam_puanli": 3, "bildim": 0, "tekrar_bekleyen": 3})
        ns.rate_card(2, "k1", "bildim", "2026-03-10")
        self.assertEqual(ns.due_cards_count(2, "2026-03-10")["tekrar_bekleyen"], 0)
        self.assertFalse(is_due({"sonraki": ""}, "2026-03-10"))

    def test_card_store_holds_many_cards(self):
        ns = NoteStore(self.root / "panel_notlari")
        for i in range(400):                                  # eski 20 000 karakter sınırı ~250 kartta dolardı
            ns.rate_card(2, f"kart{i:05d}", "bildim", "2026-03-10")
        ratings, _ = ns.card_ratings(2)
        self.assertEqual(len(ratings), 400)
        self.assertEqual(ratings["kart00000"]["sonraki"], "2026-03-17")

    def test_duplicate_rating_same_day_does_not_advance(self):
        ns = NoteStore(self.root / "panel_notlari")
        ns.rate_card(2, "k1", "bildim", "2026-03-10")
        ns.rate_card(2, "k1", "bildim", "2026-03-10")        # yinelenen form gönderimi
        self.assertEqual(ns.card_ratings(2)[0]["k1"]["sonraki"], "2026-03-17")

    def test_legacy_card_record_keeps_interval(self):
        import json
        ns = NoteStore(self.root / "panel_notlari")
        legacy = {"k1": {"durum": "bildim", "tarih": "2026-03-01", "sonraki": "2026-03-08"}}   # eski biçim: aralık alanı yok
        ns.save(2, "KARTLAR", json.dumps(legacy), 0, "Kart değerlendirmeleri")
        self.assertTrue(is_due(ns.card_ratings(2)[0]["k1"], "2026-03-10"))
        ns.rate_card(2, "k1", "bildim", "2026-03-10")
        self.assertGreater(ns.card_ratings(2)[0]["k1"]["aralik"], 7)   # ilk puanlama gibi 7 güne dönmez

    def test_unicode_page_number_is_ignored(self):
        code, _, body = call(self.root, "/kaynaklar/2?g=tumu&s=%C2%B2")   # '²' isdigit() ama int() değil
        self.assertEqual(code, 200)

    def test_article_back_link_follows_article_page(self):
        cands = [{"aday_no": f"A{i:02d}", "title": f"Makale {i}", "authors": ["X. Y"], "year": 2024,
                  "venue": "V", "doi": "", "abstract": ""} for i in range(1, 61)]
        self.base._write_run(**{"adaylar.json": cands})
        page = text(call(self.root, "/kaynaklar/2/A51?g=tumu"))
        self.assertIn("href='/kaynaklar/2?g=tumu&amp;s=2'", page)
        page = text(call(self.root, "/kaynaklar/2/A50?g=tumu&s=2"))
        self.assertIn("href='/kaynaklar/2?g=tumu'", page)

    def test_rejected_head_has_no_body(self):
        import io
        call(self.root, "/")
        h = S.Handler.__new__(S.Handler)
        h.headers = {"Host": "evil.example"}
        h.path, h.wfile, h.headers_out, h.code = "/", io.BytesIO(), {}, None
        h.send_response = lambda code, msg=None: setattr(h, "code", code)
        h.send_header = lambda k, v: h.headers_out.__setitem__(k, v)
        h.end_headers = lambda: None
        h.do_HEAD()
        self.assertEqual((h.code, h.wfile.getvalue()), (421, b""))

    def test_bound_loopback_host_is_allowed(self):
        old = S.Handler.bind_host
        S.Handler.bind_host = "127.0.0.2"
        try:
            self.assertEqual(call(self.root, "/", headers={"Host": f"127.0.0.2:{PORT}"})[0], 200)
        finally:
            S.Handler.bind_host = old

    def test_post_error_does_not_claim_no_change(self):
        orig = S.NoteStore.save

        def boom(*a, **k):
            raise RuntimeError("yazma-sonrasi")
        S.NoteStore.save = boom
        try:
            code, _, body = call(self.root, "/ozet/2", "POST", {"csrf": S.csrf_token(), "metin": "x", "rev": "0"})
        finally:
            S.NoteStore.save = orig
        page = body.decode("utf-8")
        self.assertEqual(code, 500)
        self.assertIn("doğrulanamadı", page)
        self.assertNotIn("değiştirilmedi", page)
        self.assertIn("günlük dosyasına yazılamadı", page)      # log_path yok: dosyaya yazıldı denmez

    def test_log_dir_inside_protected_area_is_refused(self):
        cfg = self.root / "config" / "settings.toml"
        cfg.write_text('[paths]\nlogs = "state/logs"\n', encoding="utf-8")
        import os
        old_env = os.environ.get("YBS_HOME")
        os.environ["YBS_HOME"] = str(self.root)
        try:
            self.assertEqual(S.main(["--port", "0"]), 2)
        finally:
            if old_env is None:
                os.environ.pop("YBS_HOME", None)
            else:
                os.environ["YBS_HOME"] = old_env


class ThemeCssTest(unittest.TestCase):
    def test_dark_media_blocks_respect_light_choice(self):
        """Sistem koyu olsa da data-theme='acik' seçimi açık kalmalı: koyu medya bloklarındaki her kök seçici acik'i dışlar."""
        for block in re.findall(r"@media \(prefers-color-scheme:dark\)\{(.*?)\}\}", styles.CSS, re.S):
            for sel in re.findall(r"(?:^|\})\s*([^{}]+)\{", block):
                sel = sel.strip()
                if sel.startswith((":root", "html")):
                    self.assertIn(':not([data-theme="acik"])', sel, sel)


if __name__ == "__main__":
    unittest.main()
