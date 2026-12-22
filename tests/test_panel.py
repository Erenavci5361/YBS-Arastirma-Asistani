"""Yerel panel — ağ yok; istek işleyici doğrudan çağrılır."""
import io
import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from urllib.parse import urlencode

from ybs_panel import server as S

ROOT = Path(__file__).resolve().parents[1]
PORT = 8765


def call(root: Path, path: str, method: str = "GET", form: dict | None = None, headers: dict | None = None):
    h = S.Handler.__new__(S.Handler)
    S.Handler.reports, S.Handler.work, S.Handler.plans = root / "reports", root / "work", root / "plans"
    S.Handler.db_path = root / "state" / "ybs.sqlite3"
    S.Handler.raw, S.Handler.notes = root / "raw", root / "panel_notlari"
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
    return h.code, h.headers_out, h.wfile.getvalue().decode("utf-8")


V1 = "# Pilot v1\n\n## 1. Giriş\nMetin <script>alert(1)</script> ve [kötü](javascript:alert(1)) ile [iyi](https://doi.org/10.1/x).\n"
V2 = ("# Pilot v2\n\n> **Durum:** pilot\n\n## 1. Giriş\nUzun bağlantı https://doi.org/10.1234/" + "a" * 120 + "\n\n"
      "| A | B |\n|---|---|\n| 1 | 2 |\n\n## Kaynakça\nYazar, A. (2023). Başlık. https://doi.org/10.1/x\n")
MANIFEST = {"baslik": "Pilot rapor", "tarih": "2026-01-01", "kosu_id": 1, "tur": "pilot",
            "aciklama": "Düzeltilmiş, üç kaynakla sınırlı pilot.",
            "denetim_ozeti": "İlk taslak bağımsız denetlendi; v2 düzeltmeleri bağımsız yeniden denetlenmedi.",
            "surumler": [{"surum": "v1", "dosya": "v1.md", "durum": "İlk", "denetim": "Denetlendi."},
                         {"surum": "v2", "dosya": "v2.md", "durum": "Düzeltilmiş", "guncel": True, "ilgili": ["v1.md"]},
                         {"surum": "v9", "dosya": "../../plans/plan_15gun.toml"}]}


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run = self.root / "work/2026-01-01_x"
        for d in ("reports", "plans", "state", "config"):
            (self.root / d).mkdir(parents=True)
        run.mkdir(parents=True)
        shutil.copy(ROOT / "plans/plan_15gun.toml", self.root / "plans/plan_15gun.toml")
        (self.root / "config/research_profile.toml").write_text(
            '[ilgi_alanlari]\nalanlar = ["İş zekâsı ve analitik", "Sürdürülebilirlik ve bilgi sistemleri", '
            '"Endüstri 5.0 — yapay zekâ ve YBS perspektifi"]\n', encoding="utf-8")
        (run / "v1.md").write_text(V1, encoding="utf-8")
        (run / "v2.md").write_text(V2, encoding="utf-8")
        (run / "rapor_kaydi.json").write_text(json.dumps(MANIFEST, ensure_ascii=False), encoding="utf-8")
        con = sqlite3.connect(self.root / "state/ybs.sqlite3")
        con.executescript("""CREATE TABLE topics(id INTEGER PRIMARY KEY, title TEXT, slug TEXT);
            CREATE TABLE runs(id INTEGER PRIMARY KEY, topic_id INT, run_date TEXT, status TEXT, stage TEXT, work_dir TEXT,
                              created_at TEXT, updated_at TEXT, error TEXT);
            CREATE TABLE stage_log(id INTEGER PRIMARY KEY, run_id INT, stage TEXT, event TEXT, note TEXT, at TEXT);
            INSERT INTO topics VALUES(1,'Konu','x');
            INSERT INTO runs VALUES(1,1,'2026-01-01','running','extracted','w','t','2026-01-01T10:00:00+00:00',NULL);
            INSERT INTO stage_log VALUES(1,1,'extracted','completed','not','2026-01-01T10:00:00+00:00');""")
        con.commit(); con.close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_views_and_security_headers(self):
        for path in ("/", "/plan", "/arsiv", "/rapor", "/rapor/2026-01-01_x?surum=v1", "/donem/D01/konu/yeni", "/w/"):
            code, hdr, body = call(self.root, path)
            self.assertEqual(code, 200, path)
            self.assertIn("form-action 'self'", hdr["Content-Security-Policy"])
            self.assertIn("default-src 'none'", hdr["Content-Security-Policy"])
            self.assertNotIn("<script", body.lower(), path)
            self.assertEqual(hdr["Cache-Control"], "no-store")

    def test_home_does_not_claim_activity(self):
        body = call(self.root, "/")[2]
        for word in ("Çalışıyor", "Devam eden"):
            self.assertNotIn(word, body)
        self.assertIn("Bugün için kayıtlı konu yok", body)
        self.assertIn("<a class='btn primary' href='/plan'>Konu planını aç</a>", body)
        self.assertIn("Önceki koşular", body)
        self.assertIn("1 Ocak 2026", body)
        self.assertIn("Sürdürülebilirlik ve bilgi sistemleri", body)   # profil korunur
        nav = body.split("aria-label='Ana gezinme'>", 1)[1].split("</nav>", 1)[0]
        self.assertEqual(nav.count(">Bugün<"), 1)                       # menüde tek günlük öğe
        self.assertNotIn("Ana ekran", nav)
        code, hdr, _ = call(self.root, "/bugun")                         # eski bağlantı çalışır
        self.assertEqual((code, hdr["Location"]), (303, "/"))

    def test_home_prioritizes_source_approval_and_links_screening_summary(self):
        run = self.root / "work/2026-01-01_x"
        (run / "eleme_ozet.md").write_text("# Eleme özeti", encoding="utf-8")
        with closing(sqlite3.connect(self.root / "state/ybs.sqlite3")) as con, con:
            con.execute("UPDATE runs SET stage='screened', status='waiting_human', work_dir=?", (str(run),))
        body = call(self.root, "/")[2]
        self.assertIn("Kaynak onayı bekliyor", body)
        self.assertIn("href='/w/2026-01-01_x/eleme_ozet.md'>Eleme özetini incele", body)
        self.assertEqual(call(self.root, "/w/2026-01-01_x/eleme_ozet.md")[0], 200)

    def test_home_completed_run_links_its_published_report(self):
        with closing(sqlite3.connect(self.root / "state/ybs.sqlite3")) as con, con:
            con.execute("UPDATE runs SET status='done', stage='wiki_ingested'")
        report = self.root / "reports/2026-01-01/x/rapor.md"
        report.parent.mkdir(parents=True)
        report.write_text("# Yayımlanmış rapor", encoding="utf-8")
        body = call(self.root, "/")[2]
        self.assertIn("Tamamlandı", body)
        self.assertIn("href='/rapor/2026-01-01_x'>Raporu oku", body)
        self.assertIn("Yayımlanmış rapor", call(self.root, "/rapor/2026-01-01_x")[2])

    def test_home_status_with_no_runs_or_unreadable_database(self):
        db_path = self.root / "state/ybs.sqlite3"
        with closing(sqlite3.connect(db_path)) as con, con:
            con.execute("DELETE FROM runs")
        self.assertIn("Henüz kayıtlı koşu yok", call(self.root, "/")[2])
        db_path.unlink()
        body = call(self.root, "/")[2]
        self.assertIn("Koşu kayıtları okunamadı", body)
        self.assertIn("role='alert'", body)

    def test_archive_versions_filters_and_unsafe_entries(self):
        body = call(self.root, "/arsiv")[2]
        self.assertIn("v2 sürümünü oku", body)
        self.assertIn("v1 sürümünü oku", body)
        self.assertNotIn("v9", body)                                   # klasör dışına işaret eden kayıt listelenmez
        self.assertIn("İlk taslak bağımsız denetlendi; v2 düzeltmeleri bağımsız yeniden denetlenmedi.", body)
        self.assertIn("Filtreye uyan rapor yok", call(self.root, "/arsiv?q=bulunmayan")[2])
        self.assertIn("Filtreye uyan rapor yok", call(self.root, "/arsiv?tur=tamamlanmis")[2])
        self.assertIn("v2 sürümünü oku", call(self.root, "/arsiv?tur=pilot&q=pilot")[2])

    def test_archive_prefers_latest_publication_over_drafts(self):
        run = self.root / "work/2026-02-01_y"
        run.mkdir(parents=True)
        (run / "sentez.md").write_text("# Taslak sentez\n\nTaslak metni.", encoding="utf-8")
        for sub in ("", "surum-2/"):
            f = self.root / f"reports/2026-02-01/y/{sub}rapor.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"# Yayın {sub or 'ilk'}\n\nYayın metni {sub}.", encoding="utf-8")
        body = call(self.root, "/arsiv")[2]
        self.assertIn("<a class='btn primary' href='/rapor/2026-02-01_y?surum=yay%C4%B1n-2'", body)
        self.assertIn("v1 sürümünü oku", body)                            # taslak sürüm geçmişinde kalır
        self.assertNotIn("rapor_kaydi.json eksik", body)                  # teknik not üst listede yok
        page = call(self.root, "/rapor/2026-02-01_y")[2]                   # varsayılan bağlantı
        self.assertIn("Yayın metni surum-2/", page)
        self.assertIn("Güncel sürüm", page)
        self.assertNotIn("Eski sürüm", page)
        self.assertIn("rapor_kaydi.json eksik", page.split("Dosya ayrıntıları", 1)[1])   # teknik not dosya ayrıntılarında
        draft = call(self.root, "/rapor/2026-02-01_y?surum=v1")[2]
        self.assertIn("Taslak metni.", draft)
        self.assertIn("Taslak; güncel sürüm yayımlanmış rapordur", draft)
        # yayını olmayan pilot: kayıttaki güncel sürüm seçimi korunur
        self.assertIn("<a class='btn primary' href='/rapor/2026-01-01_x?surum=v2'", body)
        self.assertIn("Güncel sürüm", call(self.root, "/rapor/2026-01-01_x")[2])

    def test_reader_escapes_and_shows_status(self):
        body = call(self.root, "/rapor/2026-01-01_x?surum=v1")[2]
        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("href='javascript:", body)
        self.assertIn("Eski sürüm", body)
        body = call(self.root, "/rapor/2026-01-01_x")[2]
        self.assertIn("Düzeltilmiş, üç kaynakla sınırlı pilot.", body)
        self.assertIn("Güncel sürüm", body)
        self.assertIn("id='kaynakca'", body)
        self.assertIn("role='region' tabindex='0'", body)
        self.assertIn("Bu kayıt veya sürüm bulunamadı", call(self.root, "/rapor/2026-01-01_x?surum=v9")[2])

    def test_download_and_traversal(self):
        code, hdr, _ = call(self.root, "/indir/w/2026-01-01_x/v2.md")
        self.assertEqual(code, 200)
        self.assertIn("attachment", hdr["Content-Disposition"])
        self.assertEqual(call(self.root, "/indir/w/../plans/plan_15gun.toml")[0], 404)
        self.assertEqual(call(self.root, "/w/../state/ybs.sqlite3")[0], 403)

    def _rev(self):
        return S.PlanStore(self.root / "plans").get("D01")["revizyon"]

    def _form(self, **extra):
        return {"csrf": S.csrf_token(), "rev": str(self._rev()), "baslik": "Endüstri 5.0'da insan-YZ işbirliği",
                "arastirma_sorusu": "İnsan-YZ işbirliği çalışan iyi oluşunu nasıl etkiler?", "alan": "Endüstri 5.0 — yapay zekâ ve YBS perspektifi",
                "anahtar_tr": "Endüstri 5.0", "anahtar_en": "Industry 5.0", "dahil": "Ampirik çalışmalar", "haric": "Robotik kontrol", **extra}

    def test_post_requires_csrf_origin_and_host(self):
        call(self.root, "/plan")                                       # ilk dönemi oluşturur
        self.assertEqual(call(self.root, "/donem/D01/konu/ekle", "POST", self._form(csrf="yanlis"))[0], 403)
        self.assertEqual(call(self.root, "/donem/D01/konu/ekle", "POST", self._form(), {"Origin": "http://kotu.example"})[0], 403)
        self.assertEqual(call(self.root, "/donem/D01/konu/ekle", "POST", self._form(), {"Origin": None, "Referer": None})[0], 403)
        self.assertEqual(call(self.root, "/donem/D01/konu/ekle", "POST", self._form(), {"Host": "kotu.example:8765"})[0], 403)
        self.assertEqual(len(S.PlanStore(self.root / "plans").get("D01")["konular"]), 15)   # hiçbir şey yazılmadı

    def test_add_edit_move_via_forms(self):
        call(self.root, "/plan")
        code, hdr, _ = call(self.root, "/donem/D01/konu/ekle", "POST", self._form())
        self.assertEqual(code, 303)
        d = S.PlanStore(self.root / "plans").get("D01")
        new = d["konular"][-1]
        self.assertEqual(len(d["konular"]), 16)
        self.assertIn("Konu eklendi", call(self.root, "/plan?mesaj=eklendi")[2])
        # hatalı form: 400, alan hataları ve aria-invalid
        code, _, body = call(self.root, "/donem/D01/konu/ekle", "POST", self._form(baslik="x", alan="uydurma"))
        self.assertEqual(code, 400)
        self.assertIn("aria-invalid='true'", body)
        self.assertIn("role='alert'", body)
        # sıralama: kimlikler değişmez
        before = [k["id"] for k in S.PlanStore(self.root / "plans").get("D01")["konular"]]
        code, _, _ = call(self.root, f"/donem/D01/konu/{new['id']}/tasi", "POST",
                          {"csrf": S.csrf_token(), "rev": str(self._rev()), "yon": "yukari"})
        self.assertEqual(code, 303)
        after = [k["id"] for k in S.PlanStore(self.root / "plans").get("D01")["konular"]]
        self.assertEqual(sorted(before), sorted(after))
        self.assertEqual(after.index(new["id"]), before.index(new["id"]) - 1)
        # eski revizyonla kayıt: 409, yazılmaz
        code, _, _ = call(self.root, "/donem/D01/konu/ekle", "POST", {**self._form(), "rev": "0"})
        self.assertEqual(code, 409)

    def test_empty_states(self):
        empty = Path(self.tmp.name) / "bos"
        for d in ("reports", "work", "plans"):
            (empty / d).mkdir(parents=True)
        body = call(empty, "/")[2]
        self.assertIn("Bugün için kayıtlı konu yok", body)
        self.assertIn("Koşu kayıtları okunamadı", body)
        self.assertIn("Kaynaklar", call(empty, "/kaynaklar")[2])
        self.assertIn("Henüz rapor yok", call(empty, "/arsiv")[2])

    def test_cancelled_run_neutral_not_promoted_and_real_failure_preserved(self):
        today = S.today_ist().isoformat()
        reason = "Dönem 1 konusu iptal, 24 Aralık'tan itibaren Dönem 2'ye geçildi"
        # Gün 1: yayımlanmış rapor; Gün 2 (bugün): kullanıcı iptali
        report = self.root / "reports/2026-01-01/x/rapor.md"
        report.parent.mkdir(parents=True)
        report.write_text("# Hazır rapor\n\n## 1. Giriş\nİçerik.\n", encoding="utf-8")
        with closing(sqlite3.connect(self.root / "state/ybs.sqlite3")) as con, con:
            con.execute("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
            con.execute("INSERT INTO topics VALUES(2, 'İptal edilen konu', 'iptal-konu')")
            con.execute(
                "INSERT INTO runs VALUES(2, 2, ?, 'failed', 'searched', 'w2', 't', '2026-12-22T19:54:20+00:00', ?)",
                (today, S.IPTAL_ONEKI + reason),
            )
            con.execute(
                "INSERT INTO stage_log VALUES(2, 2, 'searched', 'failed', ?, '2026-12-22T19:54:20+00:00')",
                (S.IPTAL_ONEKI + reason,),
            )
        body = call(self.root, "/")[2]
        self.assertIn("<span class='badge '>İptal edildi</span>", body)
        self.assertIn(S.esc(reason), body)
        self.assertNotIn("hatayı inceley", body)
        self.assertNotIn("badge err", body)
        self.assertNotIn("Başarısız", body)
        # İptal edilen koşu güncel iş olarak büyük kart açmaz; hazır rapor birincil görünür
        self.assertIn("Hazır rapor", body)
        self.assertNotIn("<h2 id='h-konu' class='topic'>İptal edilen konu</h2>", body)
        # İptal edilen koşu ?gun=2 ile açılınca nötr rozet + gerekçe görünür, hata uyarısı yok
        detail = call(self.root, "/?gun=2")[2]
        self.assertIn("<span class='badge '>İptal edildi</span>", detail)
        self.assertIn(S.esc(reason), detail)
        self.assertNotIn("hatayı inceley", detail)
        self.assertNotIn("note warn", detail)
        self.assertIn("İptal gerekçesi", detail)
        # Gerçek hata (IPTAL_ONEKI olmayan) hâlâ Başarısız + uyarı gösterir
        with closing(sqlite3.connect(self.root / "state/ybs.sqlite3")) as con, con:
            con.execute("UPDATE runs SET error='Bağlantı zaman aşımı' WHERE id=2")
        failed_body = call(self.root, "/")[2]
        self.assertIn("hatayı inceley", failed_body)
        self.assertIn("Başarısız", failed_body)

    def test_cancelled_selection_shows_secim_iptal_edildi(self):
        today = S.today_ist().isoformat()
        sel_dir = self.root / "plans/konu_secimleri"
        sel_dir.mkdir(parents=True, exist_ok=True)
        reason = "Dönem 1 kapatıldı, yeni döneme geçildi"
        (sel_dir / f"{today}.json").write_text(json.dumps({
            "tarih": today,
            "secim": {"baslik": "Eski dönem konusu", "arastirma_sorusu": "Eski soru?"},
            "iptal": {"zaman": "2026-12-22T19:54:20+00:00", "gerekce": reason},
        }, ensure_ascii=False), encoding="utf-8")
        # Yayımlanmış rapor yokken
        body = call(self.root, "/")[2]
        self.assertIn("Seçim iptal edildi", body)
        self.assertIn(reason, body)
        self.assertNotIn("Koşu henüz açılmadı", body)
        # Yayımlanmış rapor varken de mini bantta gösterilir
        report = self.root / "reports/2026-01-01/x/rapor.md"
        report.parent.mkdir(parents=True)
        report.write_text("# Hazır rapor\n", encoding="utf-8")
        with closing(sqlite3.connect(self.root / "state/ybs.sqlite3")) as con, con:
            con.execute("UPDATE runs SET status='done', stage='wiki_ingested' WHERE id=1")
        body_with_pub = call(self.root, "/")[2]
        self.assertIn("Seçim iptal edildi", body_with_pub)
        self.assertIn(reason, body_with_pub)

    def test_plan_iptal_state_kapanis_note_and_schedule_text(self):
        (self.root / "config/research_profile.toml").write_text(
            '[ilgi_alanlari]\nalanlar = ["İş zekâsı ve analitik", "Endüstri 5.0 — yapay zekâ ve YBS perspektifi"]\n'
            '[zamanlama]\nkosu_araligi_gun = 2\nuretim_baslangic_gunu = "2026-12-24"\n',
            encoding="utf-8",
        )
        self.assertEqual(S.TOPIC_STATE_TR.get("iptal"), "İptal edildi")
        call(self.root, "/plan")
        ps = S.PlanStore(self.root / "plans")
        d1 = ps.get("D01")
        tid = d1["konular"][0]["id"]
        ps.close_period("D01", d1["revizyon"], {tid: "iptal"}, "Dönem 1 kapatıldı ve D02'ye geçildi.")
        body = call(self.root, "/plan?donem=D01")[2]
        self.assertIn("İptal edildi", body)
        self.assertIn("Kapanış notu", body)
        self.assertIn("Dönem 1 kapatıldı ve D02&#x27;ye geçildi.", body)
        # Güncel zamanlama metni (eski metin kalmadı)
        self.assertNotIn("Günlük motor ve zamanlama henüz bağlı değil", body)
        self.assertNotIn("Günlük motor ve zamanlama bağlı olmadığı", body)
        self.assertIn("2 günde bir", body)
        self.assertIn("2026-12-24", body)
        self.assertIn("ertesi günün koşusunu hazırlar", body)

    def test_plan_kuram_display_badge_and_form_add_edit_validation(self):
        call(self.root, "/plan")
        # Kuram ile konu ekleme
        code, hdr, _ = call(self.root, "/donem/D01/konu/ekle", "POST", self._form(
            kuram_ad="Görev-Teknoloji Uyumu (TTF)",
            kuram_temel_kaynaklar="Goodhue & Thompson (1995)\nVessey (1991)",
            kuram_temel_onerme="Teknoloji görevle uyumluysa performans artar.",
            kuram_sentezde_kullanim="Bulgular uyum boyutlarına göre örgütlenir.",
        ))
        self.assertEqual(code, 303)
        d = S.PlanStore(self.root / "plans").get("D01")
        added = d["konular"][-1]
        self.assertEqual(added["kuram"]["ad"], "Görev-Teknoloji Uyumu (TTF)")
        self.assertEqual(len(added["kuram"]["temel_kaynaklar"]), 2)
        # Plan görünümünde kuram rozeti ve ayrıntıları
        plan_body = call(self.root, "/plan?donem=D01")[2]
        self.assertIn("<span class='badge '>Görev-Teknoloji Uyumu (TTF)</span>", plan_body)
        self.assertIn("Dayanak kuram", plan_body)
        self.assertIn("Goodhue &amp; Thompson (1995)", plan_body)
        self.assertIn("Teknoloji görevle uyumluysa performans artar.", plan_body)
        self.assertIn("Bulgular uyum boyutlarına göre örgütlenir.", plan_body)
        # Düzenleme formu mevcut kuram değerlerini doldurur ve güncelleyebilir
        edit_page = call(self.root, f"/donem/D01/konu/{added['id']}/duzenle")[2]
        self.assertIn("Görev-Teknoloji Uyumu (TTF)", edit_page)
        self.assertIn("Goodhue &amp; Thompson (1995)", edit_page)
        code, _, _ = call(self.root, f"/donem/D01/konu/{added['id']}/duzenle", "POST", self._form(
            kuram_ad="Bilişsel Uyum Kuramı",
            kuram_temel_kaynaklar="Vessey (1991)",
            kuram_temel_onerme="Problem temsili görevle uyumluysa karar hızlanır.",
            kuram_sentezde_kullanim="Tablo ve grafik bulguları karşılaştırılır.",
        ))
        self.assertEqual(code, 303)
        updated = next(k for k in S.PlanStore(self.root / "plans").get("D01")["konular"] if k["id"] == added["id"])
        self.assertEqual(updated["kuram"]["ad"], "Bilişsel Uyum Kuramı")
        # Geçersiz kuram (çok kısa ad) -> 400 ve planstore.validate_topic hatası
        code, _, err_body = call(self.root, "/donem/D01/konu/ekle", "POST", self._form(kuram_ad="AB"))
        self.assertEqual(code, 400)
        self.assertIn("Kuram adı 3–200 karakter olmalı.", err_body)
        self.assertIn("aria-invalid='true'", err_body)
        self.assertIn("href='#kuram'", err_body)
        # Boş kuram alanları -> isteğe bağlı, kuram eklenmeden kaydolur
        code, _, _ = call(self.root, "/donem/D01/konu/ekle", "POST", self._form(
            kuram_ad="", kuram_temel_kaynaklar="", kuram_temel_onerme="", kuram_sentezde_kullanim="",
        ))
        self.assertEqual(code, 303)
        no_kuram = S.PlanStore(self.root / "plans").get("D01")["konular"][-1]
        self.assertNotIn("kuram", no_kuram)


class ExclusiveBindTest(unittest.TestCase):
    def test_second_panel_cannot_share_port(self):
        first = S.ExclusiveServer(("127.0.0.1", 0), S.Handler)
        try:
            with self.assertRaises(OSError):
                S.ExclusiveServer(("127.0.0.1", first.server_address[1]), S.Handler).server_close()
        finally:
            first.server_close()

    def test_loopback_only(self):
        self.assertTrue(S.is_loopback("127.0.0.1") and S.is_loopback("::1") and S.is_loopback("localhost"))
        self.assertFalse(S.is_loopback("0.0.0.0") or S.is_loopback("192.168.1.5"))


if __name__ == "__main__":
    unittest.main()
