"""Yerel araştırma paneli (yalnız standart kütüphane).

Görünümler: bugün (/ tek günlük görünüm; eski /bugun buraya yönlenir), kaynaklar (/kaynaklar/<koşu>, liste durumu URL'de),
makale okuyucu ve kişisel not
(/kaynaklar/<koşu>/<aday>), konu planı ve dönemler (/plan), rapor arşivi (/arsiv), rapor okuyucu (/rapor/<kayıt>),
dosya gezgini (/w/, /p/, /r/).

Yazma: yalnız plans/donemler/ altındaki dönem dosyaları (konu ekleme, başlamamış konuyu düzenleme ve sıralama,
taslak dönem oluşturma ve onaylama), panel_notlari/ altındaki kişisel öğrenme kayıtları (makale notu, Feynman özeti,
okuma durumu, kart tekrar puanları) ve logs/panel.log hata günlüğü. Silme ve araştırma başlatma
yoktur; kaydetme araştırma başlatmaz. SQLite yalnız salt okunur açılır; raw/, reports/, wiki/ ve work/ yazılmaz.
Yerel PDF yalnız kaynak kaydıyla doğrulanmış tek dosya olarak sunulur (sources.py); raw/ gezilemez.

Güvenlik:
- Yalnız yerel arayüze bağlanır (127.0.0.1, ::1 veya localhost); port özel bağlanır (Windows'ta SO_EXCLUSIVEADDRUSE).
- GET/HEAD/POST: Host başlığı yerel panel adresi olmalı (DNS yeniden bağlama; aksi 421).
- POST: Host başlığı yerel adres olmalı (DNS yeniden bağlama), Origin (yoksa Referer) aynı köken olmalı, form
  süreç başına gizli anahtardan türetilen CSRF belirtecini taşımalı, gövde en fazla 64 KB olmalı.
- Markdown ve tüm veriler kaçışlanır; CSP betik çalıştırmayı kapatır, formlar yalnız aynı kökene gönderilebilir.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import html
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import sys
import tomllib
import traceback
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

from . import archive
from . import sources as srcmod
from . import study
from .markdown import render_markdown
from .notestore import GRADES, MAX_NOTE, NoteError, NoteStore
from .planstore import PlanStore, StoreError

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Istanbul")
except Exception:  # tzdata yoksa UTC gösterilir
    TZ = None

PANEL_VERSION = "5"
STARTED = datetime.now(timezone.utc)
CSRF_SECRET = secrets.token_bytes(32)
MAX_BODY = 64 * 1024
CSRF_ERROR = ("Form belirteci geçersiz veya süresi dolmuş (panel yeniden başlatılmış olabilir). "
              "Sayfayı yenileyip yeniden deneyin.")
# Makale okuyucu yalnız aynı kökenden PDF çerçevesi yükleyebilir; betik yine kapalı.
READER_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; frame-src 'self'; "
              "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

STAGE_TR = {"planned": "Planlandı", "searched": "Tarandı", "screened": "Elendi", "approved": "Onaylandı",
            "fetched": "Kaynaklar alındı", "extracted": "Metin çıkarıldı", "synthesized": "Sentezlendi",
            "audited": "Denetlendi", "published": "Yayımlandı", "wiki_ingested": "Wiki'ye işlendi"}
STAGE_ORDER = list(STAGE_TR)
STAGE_ACTION = {"planned": "Koşuyu planla", "searched": "Kaynakları tara", "screened": "Aday kaynakları ele",
                "approved": "Kaynak listesini incele ve onayla", "fetched": "Onaylı kaynakları al",
                "extracted": "Kaynak metinlerini çıkar", "synthesized": "Literatür sentezini hazırla",
                "audited": "Bağımsız denetimi tamamla", "published": "Raporu yayımla", "wiki_ingested": "Raporu wiki’ye işle"}
EVENT_TR = {"completed": "tamamlandı", "reopened": "geri açıldı", "failed": "başarısız",
            "revision_requested": "düzeltme istendi", "waiting_human": "onay bekliyor", "started": "başladı"}
STATUS_TR = {"waiting_human": "İnsan onayı bekliyor", "done": "Tamamlandı", "failed": "Başarısız",
             "pending": "Beklemede", "running": "Tamamlanmadı (kayıtlı durum: running)"}
IPTAL_ONEKI = "Kullanıcı iptali: "
TOPIC_STATE_TR = {"bekliyor": "Başlamadı", "basladi": "Başladı", "tamamlandi": "Tamamlandı", "iptal": "İptal edildi"}
PERIOD_STATE_TR = {"taslak": "Taslak", "onaylandi": "Onaylandı", "tamamlandi": "Tamamlandı"}
TEXT_SUFFIXES = {".md", ".json", ".txt", ".toml"}
FLASH = {"eklendi": "Konu eklendi. Kaydetme araştırma başlatmaz.",
         "guncellendi": "Konu güncellendi; eski değerler konu geçmişine yazıldı.",
         "tasindi": "Sıra güncellendi; konu kimlikleri değişmedi.",
         "donem": "Taslak dönem oluşturuldu. Konuları elle ekleyin.",
         "onay": "Dönem onaylandı. Panel doğrudan araştırma başlatmaz; başlatıcı PC açılınca zamanlamaya göre ertesi günün koşusunu hazırlar."}

from .styles import CSS


def _root() -> Path:
    env = os.environ.get("YBS_HOME")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def _settings(root: Path) -> dict:
    for name in ("settings.toml", "settings.example.toml"):
        f = root / "config" / name
        if f.exists():
            with f.open("rb") as fh:
                return tomllib.load(fh)
    return {}


def esc(x) -> str:
    return html.escape("" if x is None else str(x), quote=True)


def local_time(iso: str | datetime | None) -> str:
    if not iso:
        return "—"
    try:
        dt = iso if isinstance(iso, datetime) else datetime.fromisoformat(iso)
        if TZ and dt.tzinfo:
            dt = dt.astimezone(TZ)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return esc(iso)


def csrf_token() -> str:
    return hmac.new(CSRF_SECRET, b"ybs-panel-form", hashlib.sha256).hexdigest()


def csrf_field() -> str:
    return f"<input type='hidden' name='csrf' value='{csrf_token()}'>"


class Store:
    def __init__(self, reports: Path, work: Path, plans: Path, db: Path, raw: Path | None = None,
                 notes: Path | None = None, palette: str = "odak", req_path: str = "/",
                 text_size: str = "normal", last_read: tuple[int, str] | None = None,
                 comfort: dict | None = None, theme_mode: str = "sistem",
                 last_section: tuple[int, str] | None = None, banner_closed: bool = False):
        self.reports, self.work, self.plans, self.db = reports, work, plans, db
        self.raw = raw or work.parent / "raw"
        self.notes = NoteStore(notes or work.parent / "panel_notlari")
        self.planstore = PlanStore(plans)
        self.palette = palette if palette in PALETTE_IDS else "odak"
        self.text_size = text_size if text_size in TEXT_SIZES else "normal"
        self.theme_mode = theme_mode if theme_mode in THEME_MODE_IDS else "sistem"
        self.last_read = last_read
        self.last_section = last_section
        self.banner_closed = bool(banner_closed)
        self.comfort = comfort or {"font": "sans", "measure": "standart", "lh": "rahat"}
        self.req_path = req_path if (req_path or "").startswith("/") and not (req_path or "").startswith("//") else "/"

    def due_cards_total(self) -> int:
        """Tüm koşularda bugün tekrar bekleyen bilgi kartı sayısı (yan menü rozeti için)."""
        runs = self.runs() or []
        today_s = today_ist().isoformat()
        return sum(self.notes.due_cards_count(r["id"], today_s)["tekrar_bekleyen"] for r in runs)

    def run(self, run_id: int):
        rows = self.query("SELECT r.*, t.title, t.slug FROM runs r JOIN topics t ON t.id=r.topic_id WHERE r.id=?", (run_id,))
        return rows[0] if rows else None

    def run_dir(self, run) -> Path | None:
        """Koşu klasörü; yalnız work/ içindeyse döner."""
        work = self.work.resolve()
        d = Path(run["work_dir"] or "")
        d = (d if d.is_absolute() else work / d).resolve()
        if not d.is_relative_to(work):
            d = (work / d.name).resolve()
        return d if d.is_relative_to(work) and d != work and d.is_dir() else None

    def selection(self, day: date) -> dict | None:
        f = self.plans / "konu_secimleri" / f"{day.isoformat()}.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        except (OSError, ValueError):
            return {"hata": f"plans/konu_secimleri/{f.name} okunamadı."}
        return data if isinstance(data, dict) else None

    def query(self, sql: str, args=()) -> list[sqlite3.Row] | None:
        if not self.db.exists():
            return None
        try:
            con = sqlite3.connect(f"file:{self.db.as_posix()}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            try:
                return con.execute(sql, args).fetchall()
            finally:
                con.close()
        except sqlite3.Error:
            return None

    def runs(self):
        return self.query("SELECT r.*, t.title, t.slug FROM runs r JOIN topics t ON t.id=r.topic_id ORDER BY r.run_date DESC, r.id DESC")

    def events(self, n: int = 5):
        return self.query("SELECT s.run_id, s.stage, s.event, s.note, s.at FROM stage_log s ORDER BY s.id DESC LIMIT ?", (n,))

    def _profile(self) -> dict:
        f = self.plans.parent / "config" / "research_profile.toml"
        try:
            return tomllib.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except (OSError, tomllib.TOMLDecodeError):
            return {}

    def profile_areas(self) -> list[str]:
        return self._profile().get("ilgi_alanlari", {}).get("alanlar", [])

    def schedule_config(self) -> dict:
        z = self._profile().get("zamanlama")
        if not isinstance(z, dict):
            z = {}
        raw_interval = z.get("kosu_araligi_gun")
        interval = raw_interval if isinstance(raw_interval, int) and not isinstance(raw_interval, bool) and 1 <= raw_interval <= 7 else 1
        raw_start = z.get("uretim_baslangic_gunu")
        start = None
        if isinstance(raw_start, str) and raw_start.strip():
            try:
                start = date.fromisoformat(raw_start.strip()).isoformat()
            except ValueError:
                start = None
        return {"kosu_araligi_gun": interval, "uretim_baslangic_gunu": start}

    def archive(self) -> list[dict]:
        return archive.entries(self.work, self.reports)

    def max_revision_rounds(self) -> int:
        cfg = _settings(self.plans.parent)
        val = cfg.get("budget", {}).get("max_revision_rounds", 2)
        return val if isinstance(val, int) and val > 0 else 2

    def audit_status(self, run) -> dict:
        rows = self.query("SELECT event, note FROM stage_log WHERE run_id=? AND stage='audited' ORDER BY id ASC", (run["id"],))
        revs = [r for r in (rows or ()) if r["event"] == "revision_requested"]
        waiting = run["stage"] == "synthesized" and run["status"] not in ("done", "failed", "waiting_human")
        return {"waiting": waiting, "revisions": len(revs), "max_rounds": self.max_revision_rounds(),
                "last_note": revs[-1]["note"] if revs else None}


NAV = (("/", "Bugün", "home"), ("/defter", "Çalışma defterim", "defter"), ("/kaynaklar", "Kaynaklar", "kaynaklar"),
       ("/plan", "Konu planı", "plan"), ("/arsiv", "Rapor arşivi", "arsiv"), ("/w/", "Çalışma dosyaları", "files"))
NAV_GROUPS = (
    ("Okuma ve öğrenme", (("/", "Bugün", "home", "◉"), ("/defter", "Çalışma defterim", "defter", "▤"), ("/arsiv", "Rapor arşivi", "arsiv", "◫"))),
    ("Araştırma ve dosyalar", (("/kaynaklar", "Kaynaklar", "kaynaklar", "◈"), ("/plan", "Konu planı", "plan", "☰"), ("/w/", "Çalışma dosyaları", "files", "◰"))),
)
PALETTES = (("odak", "Gece & Zümrüt"), ("parsomen", "Parşömen"), ("adacayi", "Adaçayı"))
PALETTE_IDS = {k for k, _ in PALETTES}
THEME_MODES = (("sistem", "Sistem"), ("acik", "Açık"), ("koyu", "Koyu"))
THEME_MODE_IDS = {k for k, _ in THEME_MODES}
TEXT_SIZES = ("kucuk", "normal", "buyuk")
FONT_MODES = ("sans", "serif")
MEASURE_MODES = ("dar", "standart", "genis")
LH_MODES = ("siki", "rahat", "ferah")
VIEW_LABELS = {"": "Oku", "ozet": "Hızlı bakış", "rapor": "Oku", "alistirma": "Çalış", "tumu": "Tümü"}


def badge(text: str, kind: str = "") -> str:
    return f"<span class='badge {kind}'>{esc(text)}</span>"


def _palette_picker(st: Store | None) -> str:
    cur = st.palette if st else "odak"
    cur_m = st.theme_mode if st else "sistem"
    back = quote(st.req_path if st else "/", safe="/")
    pal_links = "".join(
        f"<a href='/tema?palet={k}&amp;geri={back}'" + (" aria-current='true'" if k == cur else "") + f">{esc(lbl)}</a>"
        for k, lbl in PALETTES
    )
    mod_links = "".join(
        f"<a href='/mod?mod={k}&amp;geri={back}'" + (" aria-current='true'" if k == cur_m else "") + f">{esc(lbl)}</a>"
        for k, lbl in THEME_MODES
    )
    return (f"<div class='palette-pick'><span class='pp-label'>Renk paleti</span><div class='pp-list'>{pal_links}</div>"
            f"<span class='pp-label' style='margin-top:var(--s3)'>Görünüm modu</span><div class='pp-list'>{mod_links}</div></div>")


def layout(title: str, body: str, active: str = "", desc: str = "", status: list[str] | None = None,
           st: Store | None = None, flash: str | None = None, focus: bool = False) -> bytes:
    due_total = st.due_cards_total() if st else 0
    nav_parts = []
    for grp_lbl, grp_items in NAV_GROUPS:
        nav_parts.append(f"<span class='nav-group'>{esc(grp_lbl)}</span>")
        for h, t, k, ico in grp_items:
            cnt = f"<span class='nav-count' title='{due_total} tekrar bekleyen kart'>{due_total}</span>" if (k == "defter" and due_total) else ""
            nav_parts.append(
                f"<a href='{h}'" + (" aria-current='page'" if k == active else "")
                + f"><span class='nav-ico' aria-hidden='true'>{ico}</span><span>{esc(t)}</span>{cnt}</a>"
            )
    nav = "".join(nav_parts)
    def _search_form(inp_id: str) -> str:
        return ("<form class='side-find' method='get' action='/arsiv' role='search' aria-label='Tüm raporlarda ara'>"
                f"<label class='sr-only' for='{inp_id}'>Raporlarda ara</label>"
                f"<input type='search' id='{inp_id}' name='q' maxlength='100' placeholder='Raporlarda ara…'>"
                "<button type='submit'>Ara</button></form>")
    top_search = _search_form("top-q")
    side_search = _search_form("side-q")
    areas = st.profile_areas() if st else []
    prof = ("<details class='profile'><summary><strong>Araştırma profili</strong></summary><ul>"
            + "".join(f"<li>{esc(a)}</li>" for a in areas) + "</ul></details>") if areas else ""
    pal = _palette_picker(st)
    pal_attr = f" data-palette='{esc(st.palette)}'" if st and st.palette != "odak" else ""
    theme_attr = f" data-theme='{esc(st.theme_mode)}'" if st and st.theme_mode in ("acik", "koyu") else ""
    size_attr = f" data-text-size='{esc(st.text_size)}'" if st and st.text_size != "normal" else ""
    cmf = (st.comfort if st else {}) or {}
    font_attr = f" data-font='{esc(cmf.get('font'))}'" if cmf.get("font") == "serif" else ""
    meas_attr = f" data-measure='{esc(cmf.get('measure'))}'" if cmf.get("measure") in ("dar", "genis") else ""
    lh_attr = f" data-lh='{esc(cmf.get('lh'))}'" if cmf.get("lh") in ("siki", "ferah") else ""
    body_cls = " class='focus-mode'" if focus else ""
    brand = "<a class='brand' href='/'>YBS Araştırma Paneli<small>Yerel çalışma alanı</small></a>"
    head = (f"<header class='page-head'><h1>{esc(title)}</h1>" + (f"<p>{desc}</p>" if desc else "")
            + (f"<ul class='status' aria-label='Durum'>{''.join(f'<li>{s}</li>' for s in status)}</ul>" if status else "")
            + "</header>")
    fl = f"<div class='note ok' role='status'><p>{esc(FLASH[flash])}</p></div>" if flash in FLASH else ""
    return (f"<!doctype html><html lang='tr'{pal_attr}{theme_attr}{size_attr}{font_attr}{meas_attr}{lh_attr}><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><meta name='color-scheme' content='light dark'>"
            f"<title>{esc(title)} | YBS Araştırma Paneli</title><style>{CSS}</style></head><body{body_cls}>"
            "<a class='skip' href='#icerik'>İçeriğe geç</a><div class='shell'>"
            f"<div class='topbar'>{brand}<details class='menu'><summary>Menü</summary><div class='panel'>"
            f"{top_search}<nav class='nav' aria-label='Ana gezinme (mobil)'>{nav}</nav>{prof}{pal}</div></details></div>"
            f"<aside class='side'>{brand}{side_search}<nav class='nav' aria-label='Ana gezinme'>{nav}</nav>{prof}{pal}</aside>"
            f"<main id='icerik' tabindex='-1'>{head}{fl}{body}"
            f"<footer><span>Yerel panel. Yalnız konu planını ve kişisel makale notlarını kaydeder; araştırma başlatmaz, veri silmez. Panel sürümü {PANEL_VERSION}, "
            f"sunucu başlangıcı {local_time(STARTED)}.</span><a class='back-top' href='#icerik'>↑ Yukarı çık</a></footer></main></div></body></html>").encode("utf-8")


def _next_stage(stage: str | None) -> str | None:
    if not stage:
        return STAGE_ORDER[0]
    i = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else -1
    return STAGE_ORDER[i + 1] if 0 <= i < len(STAGE_ORDER) - 1 else None


def _run_error(run) -> str:
    if not run:
        return ""
    try:
        err = run["error"]
    except (KeyError, IndexError, TypeError):
        return ""
    return err if isinstance(err, str) else ""


def _is_cancelled_run(run) -> bool:
    return bool(run and run["status"] == "failed" and _run_error(run).startswith(IPTAL_ONEKI))


def _cancel_reason(run) -> str:
    return _run_error(run)[len(IPTAL_ONEKI):].strip() if _is_cancelled_run(run) else ""


def _selection_cancel(sel_ok: dict | None) -> dict | None:
    if not isinstance(sel_ok, dict):
        return None
    ipt = sel_ok.get("iptal")
    if not ipt:
        return None
    return ipt if isinstance(ipt, dict) else {"gerekce": str(ipt)}


def _schedule_summary(st: Store) -> str:
    sc = st.schedule_config()
    aralik = sc["kosu_araligi_gun"]
    aralik_txt = "her gün (1 gün)" if aralik == 1 else f"{aralik} günde bir ({aralik} gün)"
    bas = sc["uretim_baslangic_gunu"]
    bas_txt = f"; üretim başlangıcı {tr_date(bas)} ({bas})" if bas else ""
    return (f"Zamanlama: koşu aralığı {aralik_txt}{bas_txt}. "
            "Başlatıcı PC açılınca ertesi günün koşusunu hazırlar.")


def run_facts(r, audit: dict | None = None) -> str:
    """Kayıtlı durum ile aktiflik ayrı: motor süreç veya yaşam sinyali kaydı tutmaz."""
    nxt = _next_stage(r["stage"])
    cancelled = _is_cancelled_run(r)
    act = ("Doğrulanamıyor. Motor aktif işlem kaydı tutmaz; aşamalar komutla ilerler. <code>running</code> yalnız "
           "'tamamlanmadı' demektir.") if r["status"] == "running" else "—"
    rev_html = (f"<dt>Düzeltme turu</dt><dd>{audit['revisions']}/{audit['max_rounds']} (en fazla {audit['max_rounds']})</dd>"
                if audit and audit.get("revisions", 0) > 0 else "")
    st_lbl = "İptal edildi" if cancelled else STATUS_TR.get(r["status"], r["status"])
    reason = _cancel_reason(r)
    reason_html = f"<dt>İptal gerekçesi</dt><dd>{esc(reason)}</dd>" if cancelled and reason else ""
    nxt_lbl = "yok" if (cancelled or r["status"] == "done" or not nxt) else STAGE_TR.get(nxt, "—")
    return (f"<dl class='facts'><dt>Son kayıtlı aşama</dt><dd>{esc(STAGE_TR.get(r['stage'], r['stage'] or '—'))}</dd>"
            f"<dt>Kayıtlı durum</dt><dd>{esc(st_lbl)}</dd>{reason_html}<dt>Aktif işlem</dt><dd>{act}</dd>"
            f"{rev_html}"
            f"<dt>Sıradaki aşama</dt><dd>{esc(nxt_lbl)}</dd>"
            f"<dt>Son güncelleme</dt><dd>{local_time(r['updated_at'])}</dd></dl>")


def _day_index(period: dict) -> int | None:
    """Onaylı ve başlangıç tarihi olan dönemde bugünün sıra indeksi."""
    if period.get("durum") != "onaylandi" or not period.get("baslangic_tarihi"):
        return None
    try:
        d0 = date.fromisoformat(period["baslangic_tarihi"])
    except ValueError:
        return None
    today = datetime.now(TZ).date() if TZ else date.today()
    i = (today - d0).days
    return i if 0 <= i < len(period["konular"]) else None


def next_period_html(st: Store, compact: bool = False) -> str:
    ns = st.planstore.next_period_status()
    rules = ("<ul class='small'><li>Otomatik konu üretimi bağlı değil; konular elle eklenir.</li>"
             "<li>Yeni dönem önce taslak olarak oluşturulur; onaylanmadan araştırma kuyruğuna alınmaz.</li>"
             f"<li>Onaylı sonraki dönem yoksa mevcut dönem bitince akış durur. {esc(_schedule_summary(st))}</li></ul>")
    if ns["durum"] == "donem_yok":
        return ("<div class='note warn'><p><strong>Etkin dönem yok.</strong> Onaylı yeni dönem olmadan akış durur.</p></div>"
                + ("" if compact else rules))
    nxt = ns["sonraki"]
    state = (f"{esc(nxt['ad'])}: {PERIOD_STATE_TR[nxt['durum']].lower()}, {len(nxt['konular'])} konu." if nxt
             else "Sonraki dönem henüz yok.")
    need = (f"<div class='note warn'><p><strong>Yeni dönem gerekiyor.</strong> Mevcut dönemde {ns['kalan']} konu kaldı ve "
            "onaylı bir sonraki dönem yok.</p></div>") if ns["gerekli"] else \
        (f"<p class='small muted'>Mevcut dönemde {ns['kalan']} konu kaldı. Yeni dönem gereksinimi 3 konu kalınca gösterilir.</p>")
    return f"<p>{state}</p>{need}" + ("" if compact else rules)


def _lst(xs) -> str:
    return ("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in xs) + "</ul>") if xs else "<p class='empty'>Belirtilmedi.</p>"


# ------------------------------------------------------------------ bugün (tek günlük görünüm)
AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")


def today_ist() -> date:
    """İstanbul saatine göre bugün (tzdata yoksa yerel saat)."""
    return datetime.now(TZ).date() if TZ else date.today()


def tr_date(d: date | str, weekday: bool = False) -> str:
    try:
        d = d if isinstance(d, date) else date.fromisoformat(str(d)[:10])
    except ValueError:
        return esc(d)
    return f"{d.day} {AYLAR[d.month - 1]} {d.year}" + (f", {GUNLER[d.weekday()]}" if weekday else "")


def operator_decision(run) -> str | None:
    """Kayıtlı duruma göre operatörden beklenen karar (yalnız durum alanından; canlı çalışma çıkarılmaz)."""
    nxt = _next_stage(run["stage"])
    if run["status"] == "waiting_human":
        if nxt == "approved":
            return "Kaynak listesini inceleyip onaylamanız bekleniyor."
        return f"Kayıtlı insan onayı bekleniyor: {STAGE_ACTION.get(nxt, 'sıradaki aşama')}."
    if _is_cancelled_run(run):
        return None
    if run["status"] == "failed":
        return "Koşu başarısız kaydedildi; hatayı inceleyip nasıl sürdürüleceğine karar vermeniz gerekiyor."
    return None


def _today_run(runs, sel: dict | None, today: date):
    rid = ((sel or {}).get("kosu") or {}).get("run_id")
    matches = [r for r in runs or () if (rid and r["id"] == rid) or r["run_date"] == today.isoformat()]
    return next((r for r in matches if not _is_cancelled_run(r)), matches[0] if matches else None)


def _run_question(st: Store, run) -> str | None:
    d = st.run_dir(run)
    try:
        return tomllib.loads((d / "kosu.toml").read_text(encoding="utf-8")).get("arastirma_sorusu") if d else None
    except (OSError, tomllib.TOMLDecodeError):
        return None


def _screening_link(st: Store, run) -> str | None:
    d = st.run_dir(run)
    for name in ("eleme_ozet.md", "eleme.md"):
        if d and (d / name).is_file():
            return "/w/" + quote((d / name).relative_to(st.work.resolve()).as_posix())
    return None


def _report_link(run, arch: list[dict]) -> str | None:
    key = f"{run['run_date']}_{run['slug']}"
    g = next((e for e in arch if e["anahtar"] == key and (e.get("guncel") or {}).get("yayin")), None)
    return f"/rapor/{quote(key)}" if g else None


def _has_sources(st: Store, run) -> bool:
    d = st.run_dir(run)
    return bool(d and any((d / n).is_file() for n in ("adaylar.json", "kaynaklar.json")))


def run_actions(st: Store, run, arch: list[dict]) -> list[tuple[str, str]]:
    """Bağlama göre eylemler, ilki birincil: yayımlandıysa rapor, onay bekleniyorsa eleme özeti, kaynak varsa kaynaklar."""
    acts = []
    rep = _report_link(run, arch)
    if rep:
        acts.append(("Raporu oku", rep))
    if run["status"] == "waiting_human" and _next_stage(run["stage"]) == "approved":
        link = _screening_link(st, run)
        if link:
            acts.append(("Eleme özetini incele", link))
    if _has_sources(st, run):
        acts.append(("Kaynakları aç", f"/kaynaklar/{run['id']}"))
    return acts


def stage_track(run, audit: dict | None = None) -> str:
    """Kayıtlı son aşamaya göre on adımlık sıra (bu bir dizidir; canlı çalışma göstermez)."""
    done = STAGE_ORDER.index(run["stage"]) + 1 if run["stage"] in STAGE_ORDER else 0
    items = "".join(
        f"<li class='{'done' if i < done else 'next' if i == done else ''}'>"
        f"<span class='sr-only'>{esc(STAGE_TR[s])}: {'tamamlandı' if i < done else 'sıradaki' if i == done else 'bekliyor'}</span></li>"
        for i, s in enumerate(STAGE_ORDER))
    last = STAGE_TR.get(run["stage"], "Henüz kayıtlı aşama yok")
    nxt = _next_stage(run["stage"])
    waiting_audit = bool(audit and audit.get("waiting"))
    revs = int((audit or {}).get("revisions") or 0)
    mx = int((audit or {}).get("max_rounds") or 2)
    tags = ""
    if waiting_audit:
        tags += badge("Denetim bekliyor")
        if revs > 0:
            tags += badge(f"Düzeltme turu {revs}/{mx} (en fazla {mx})", "warn" if revs >= mx else "")
    if _is_cancelled_run(run):
        tags += badge("İptal edildi")
        nxt_txt = "Kullanıcı kararıyla iptal edildi."
    elif run["status"] == "done" or nxt is None:
        nxt_txt = "Koşu tamamlandı."
    elif waiting_audit and revs > 0:
        nxt_txt = f"Denetim/düzeltme aşamasında ({revs}/{mx} düzeltme turu kaydedildi; en fazla {mx}). Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    elif waiting_audit:
        nxt_txt = f"Denetim bekliyor. Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    else:
        nxt_txt = f"Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    return (f"<div class='progress'><ol class='track' aria-label='Koşu aşamaları: {done}/{len(STAGE_ORDER)} tamamlandı'>{items}</ol>"
            f"<p class='stage'><strong>{esc(last)}</strong> <span class='muted'>({done}/{len(STAGE_ORDER)} aşama)</span>{tags}</p>"
            f"<p class='small muted'>{esc(nxt_txt)}</p></div>")


def _actions_html(acts: list[tuple[str, str]], primary: bool = True) -> str:
    if not acts:
        return ""
    first, rest = acts[0], acts[1:]
    return ("<div class='actions'>" + f"<a class='btn{' primary' if primary else ''}' href='{esc(first[1])}'>{esc(first[0])}</a>"
            + "".join(f"<a class='link-more' href='{esc(h)}'>{esc(t)}</a>" for t, h in rest) + "</div>")


def _run_state_short(run) -> tuple[str, str]:
    if run["status"] == "waiting_human" and _next_stage(run["stage"]) == "approved":
        return "Kaynak onayı bekliyor", "warn"
    if _is_cancelled_run(run):
        return "İptal edildi", ""
    if run["status"] == "failed":
        return "Başarısız", "err"
    if run["status"] == "done":
        return "Tamamlandı", "ok"
    if run["stage"] == "synthesized" and run["status"] == "running":
        return "Denetim bekliyor", ""
    return STAGE_TR.get(run["stage"], "Planlandı"), ""


def _published_for_run(run, arch: list[dict]) -> tuple[dict, dict] | None:
    key = f"{run['run_date']}_{run['slug']}"
    g = next((e for e in arch if e["anahtar"] == key and (e.get("guncel") or {}).get("yayin")), None)
    return (g, g["guncel"]) if g else None


def _run_for_key(runs, key: str):
    return next((r for r in runs or () if f"{r['run_date']}_{r['slug']}" == key), None)


def _day_strip_html(st: Store, runs, arch: list[dict], active_run_id: int | None, link_mode: str = "home") -> str:
    """Günler arası hızlı okuma (masaüstü şerit + mobil 'Rapor seç' ve önceki/sonraki), öğrenme ilerlemesi."""
    if not runs:
        return ""
    ordered = sorted(runs, key=lambda r: (r["run_date"], r["id"]))
    day_pairs = list(enumerate(ordered, 1))
    day_pairs.reverse()  # En yeni gün (süren + son hazır) ilk bakışta solda görünür
    pills = []
    mob_items = []
    ready_list: list[tuple[int, dict, str]] = []
    ready_n = done_n = ozet_n = note_n = 0
    active_info: tuple[int, dict, str] | None = None
    for idx, r in day_pairs:
        pub = _published_for_run(r, arch)
        prog = st.notes.run_progress(r["id"])
        note_n += prog["not_sayisi"]
        if prog["ozet"]:
            ozet_n += 1
        if pub:
            ready_n += 1
            if prog["durum"] == "okudum":
                done_n += 1
            g, _ = pub
            href = f"/?gun={r['id']}" if link_mode == "home" else f"/rapor/{quote(g['anahtar'])}"
            bits = []
            if prog["durum"] == "okudum":
                bits.append("✓ Okundu")
            elif prog["durum"] == "tekrar":
                bits.append("↻ Tekrar")
            else:
                bits.append("Hazır")
            if prog["ozet"]:
                bits.append("Özet")
            if prog["not_sayisi"]:
                bits.append(f"{prog['not_sayisi']} not")
            state_txt = " · ".join(bits)
            cls = "day-pill"
            ready_list.append((idx, r, href))
        else:
            href = f"/?gun={r['id']}"
            lbl, _ = _run_state_short(r)
            audit = st.audit_status(r)
            if audit["waiting"] and audit["revisions"] > 0:
                state_txt = f"Denetim {audit['revisions']}/{audit['max_rounds']}"
            else:
                state_txt = lbl
            cls = "day-pill pending"
        is_act = bool(active_run_id and r["id"] == active_run_id)
        if is_act:
            active_info = (idx, r, state_txt)
        cur = " aria-current='page'" if is_act else ""
        pills.append(
            f"<a class='{cls}' href='{esc(href)}'{cur}>"
            f"<span class='dp-top'><span>{idx}. Gün</span><span>{esc(tr_date(r['run_date']))}</span></span>"
            f"<span class='dp-title'>{esc(r['title'])}</span>"
            f"<span class='dp-state'>{esc(state_txt)}</span></a>"
        )
        mob_items.append(
            f"<li><a href='{esc(href)}'{cur}><strong>{idx}. Gün</strong> · {esc(r['title'])} "
            f"<span class='small muted'>({esc(state_txt)})</span></a></li>"
        )
    # Mobilde Önceki / Sonraki hazır rapor geçişi
    ready_chron = list(reversed(ready_list))
    cur_pos = next((i for i, (_, r, _) in enumerate(ready_chron) if r["id"] == active_run_id), None)
    prev_btn = (f"<a class='btn btn-sm' href='{esc(ready_chron[cur_pos - 1][2])}'>← {ready_chron[cur_pos - 1][0]}. Gün</a>"
                if cur_pos is not None and cur_pos > 0 else "<span></span>")
    next_btn = (f"<a class='btn btn-sm' href='{esc(ready_chron[cur_pos + 1][2])}'>{ready_chron[cur_pos + 1][0]}. Gün →</a>"
                if cur_pos is not None and cur_pos + 1 < len(ready_chron) else "<span></span>")
    a_idx, a_run, a_state = active_info or (day_pairs[0][0], day_pairs[0][1], "")
    mob_nav = (
        "<div class='day-mobile'>"
        "<details class='day-picker'><summary>"
        f"<span class='dp-m-head'><span>{a_idx}. Gün · {esc(a_state)}</span><span>Rapor seç ▾</span></span>"
        f"<span class='dp-m-title'>{esc(a_run['title'])}</span></summary>"
        f"<ul>{''.join(mob_items)}</ul></details>"
        f"<div class='dm-row'>{prev_btn}{next_btn}</div></div>"
    )
    bar = ""
    if ready_n:
        pct = round(100 * done_n / ready_n)
        bar = (f"<div class='learn-wrap'><div class='learn-bar'><span>Öğrenme ilerlemesi: <strong>{done_n}/{ready_n} gün okundu</strong>"
               f" · <strong>{ozet_n}</strong> Feynman özeti · <strong>{note_n}</strong> makale notu</span>"
               "<a href='/defter'>Çalışma defterim</a></div>"
               f"<div class='learn-meter' aria-hidden='true'><span style='width:{pct}%'></span></div></div>")
    return f"{bar}{mob_nav}<nav class='day-strip' aria-label='Günler arası geçiş'>{''.join(pills)}</nav>"


def _studio_html(st: Store, run, g: dict, v: dict, day_num: int | None = None,
                 primary_download: bool = False, ozet_saved: bool = False,
                 ozet_error: str = "", ozet_text: str | None = None,
                 ozet_rev: int | None = None, return_to: str = "/",
                 view_mode: str = "", card_filter: str = "",
                 primary_read: bool = False, focus_mode: bool = False,
                 card_mode: str = "", card_idx: int = 1, drill_done: bool = False,
                 active_section: str = "") -> str:
    f = archive.resolve(st.work, st.reports, v)
    md_text = f.read_text(encoding="utf-8", errors="replace")
    d = st.run_dir(run) if run else None
    recs = srcmod.load(d, st.raw)["kayitlar"] if d else []
    run_id = run["id"] if run else g.get("kosu_id")
    meta_parts = []
    eyebrow_parts = []
    if day_num is not None:
        meta_parts.append(f"<strong>{day_num}. Gün</strong>")
        eyebrow_parts.append(f"{day_num}. GÜN")
    tr_d = tr_date(g["tarih"])
    meta_parts.append(esc(tr_d))
    eyebrow_parts.append(tr_d.upper())
    meta_parts.append(f"Sürüm {esc(v['surum'])}")
    eyebrow_parts.append(str(v["surum"]).upper())
    meta_html = " · ".join(meta_parts)
    eyebrow_text = " · ".join(eyebrow_parts)
    others = [x for x in g["surumler"] if x.get("surum") != v.get("surum") and x.get("var")]
    other_html = "".join(f"<a class='link-more' href='/rapor/{quote(g['anahtar'])}?surum={quote(x['surum'])}'>"
                         f"{esc(x['surum'])} sürümünü aç</a>" for x in others)
    dl_cls = "btn primary" if primary_download else "btn"
    full_link = ("" if primary_download
                 else f"<a class='link-more' href='/rapor/{quote(g['anahtar'])}'>Tam rapor sayfasında aç</a>")
    acts_html = (f"<div class='actions'>"
                 f"<a class='{dl_cls}' href='/indir/{v['kaynak']}/{quote(v['yol'])}'>Markdown dosyasını indir</a>"
                 f"{full_link}{other_html}</div>")
    feynman = None
    progress = None
    if isinstance(run_id, int) and run_id >= 1:
        try:
            note = st.notes.get(run_id, "OZET")
        except NoteError as exc:
            note, ozet_error = None, ozet_error or str(exc)
        feynman = {
            "text": (note or {}).get("metin", "") if ozet_text is None else ozet_text,
            "rev": int((note or {}).get("revizyon", 0)) if ozet_rev is None else ozet_rev,
            "updated": local_time((note or {}).get("guncelleme")) if note else "",
            "saved": ozet_saved,
            "error": ozet_error,
            "csrf": csrf_field(),
            "action": f"/ozet/{run_id}",
            "return_to": return_to,
        }
        try:
            drec = st.notes.get(run_id, "DURUM")
        except NoteError:
            drec = None
        progress = {
            "durum": (drec or {}).get("metin", ""),
            "rev": int((drec or {}).get("revizyon", 0)),
            "csrf": csrf_field(),
            "return_to": return_to,
        }
    card_ratings = st.notes.card_ratings(run_id)[0] if run_id else {}
    last_sec = ""
    if st.last_section and run_id and st.last_section[0] == run_id:
        last_sec = st.last_section[1]
    return study.render_study_studio(
        md_text, recs, run_id, meta_html, acts_html, feynman=feynman, progress=progress,
        view_mode=view_mode, card_filter=card_filter, base_url=return_to,
        primary_read=primary_read, focus_mode=focus_mode,
        card_mode=card_mode, card_idx=card_idx, text_size=st.text_size,
        comfort=st.comfort, card_ratings=card_ratings,
        card_csrf=csrf_field() if run_id else "", today_iso=today_ist().isoformat(),
        drill_done=drill_done, eyebrow_text=eyebrow_text,
        last_section=last_sec, active_section=active_section,
    )


def _screening_counts(st: Store, run) -> dict[str, int] | None:
    d = st.run_dir(run) if run else None
    if not d:
        return None
    f = d / "eleme.json"
    if not f.is_file():
        return None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, list):
        return None
    counts = {"dahil": 0, "insana_sor": 0, "haric": 0}
    for item in data:
        if isinstance(item, dict):
            k = item.get("karar")
            if k in counts:
                counts[k] += 1
    return counts if any(counts.values()) else None


def _screening_counts_html(st: Store, run) -> str:
    counts = _screening_counts(st, run)
    if not counts:
        return ""
    base = f"/kaynaklar/{run['id']}?g=tumu&amp;karar="
    return (
        "<p class='screen-counts' aria-label='Eleme dağılımı'>"
        f"<a class='badge ok' href='{base}dahil'>Dahil: {counts['dahil']}</a>"
        f"<a class='badge warn' href='{base}insana_sor'>İnsana sor: {counts['insana_sor']}</a>"
        f"<a class='badge ' href='{base}haric'>Hariç: {counts['haric']}</a>"
        "</p>"
    )


def _run_card_html(st: Store, run, arch: list[dict], title: str, question: str | None = None,
                   sel_ok: dict | None = None, sel_date: date | None = None,
                   day_num: int | None = None, compact: bool = False) -> str:
    audit = st.audit_status(run) if run else None
    decision = operator_decision(run) if run else None
    acts = run_actions(st, run, arch) if run else []
    s = (sel_ok or {}).get("secim") or {}
    details = []
    if sel_ok and sel_date:
        src = {"otomatik": "Otomatik seçim", "kullanici": "Kullanıcı seçimi"}.get(s.get("kaynak"), s.get("kaynak") or "—")
        details.append(f"<dt>Konu seçimi</dt><dd>{esc(src)}{', kullanıcı kararı kilitli' if sel_ok.get('kullanici_kilidi') else ''}"
                       f" (<a href='/p/konu_secimleri/{sel_date.isoformat()}.json'>kayıt</a>)</dd>")
        sel_cancel = _selection_cancel(sel_ok)
        if sel_cancel:
            c_reason = (sel_cancel.get("gerekce") or "").strip()
            details.append(f"<dt>Seçim durumu</dt><dd>Seçim iptal edildi{f' — {esc(c_reason)}' if c_reason else ''}</dd>")
        if s.get("alan"):
            details.append(f"<dt>Alan</dt><dd>{esc(s['alan'])}</dd>")
    if compact and question:
        details.append(f"<dt>Araştırma sorusu</dt><dd>{esc(question)}</dd>")
    tech = ""
    if run or details:
        events = [e for e in (st.events(40) or []) if run and e["run_id"] == run["id"]][:6]
        ev_rows = []
        for e in events:
            ev_is_cancel = e["event"] == "failed" and isinstance(e["note"], str) and e["note"].startswith(IPTAL_ONEKI)
            ev_lbl = "iptal edildi" if ev_is_cancel else EVENT_TR.get(e["event"], e["event"])
            ev_note = e["note"][len(IPTAL_ONEKI):].strip() if ev_is_cancel else (e["note"] or "")
            ev_rows.append(
                f"<li><time datetime='{esc(e['at'])}'>{local_time(e['at'])}</time><div>"
                f"{esc(STAGE_TR.get(e['stage'], e['stage']))} {esc(ev_lbl)}"
                + (f"<span class='n'>{esc(ev_note[:140])}</span>" if ev_note else "") + "</div></li>"
            )
        ev = ("<h3>Son kayıtlı aşamalar</h3><ol class='timeline'>" + "".join(ev_rows) + "</ol>") if ev_rows else ""
        tech = ("<details class='tech'><summary>Kayıt ayrıntıları</summary>"
                + (f"<dl class='facts'>{''.join(details)}</dl>" if details else "")
                + (f"<p class='small'>Koşu #{run['id']}</p>" + run_facts(run, audit) if run else "") + ev + "</details>")
    if compact:
        hero = ("<div class='compact-row'><div class='compact-info'>"
                f"<h2 id='h-konu' class='topic'>{esc(title)}</h2>"
                f"{stage_track(run, audit)}</div>"
                + (_actions_html(acts) or _actions_html([("Konu planını aç", "/plan")])) + "</div>")
        return f"<section class='today raised compact-strip' aria-labelledby='h-konu'>{hero}{tech}</section>"
    eyebrow = (f"<p class='today-meta'><strong>{day_num}. Gün</strong> · {esc(tr_date(run['run_date']))}</p>"
               if (day_num is not None and run) else "")
    show_counts = bool(run and not _is_cancelled_run(run) and (run["stage"] == "screened" or (run["status"] == "waiting_human" and _next_stage(run["stage"]) == "approved")))
    counts_html = _screening_counts_html(st, run) if show_counts else ""
    cancel_note = ""
    if _is_cancelled_run(run):
        c_reason = _cancel_reason(run) or "Kullanıcı kararıyla iptal edildi."
        cancel_note = f"<div class='note' role='status'><p><strong>İptal edildi.</strong> {esc(c_reason)}</p></div>"
    hero = (eyebrow
            + f"<h2 id='h-konu' class='topic'>{esc(title)}</h2>"
            + (f"<p class='topic-q'>{esc(question)}</p>" if question else "")
            + (stage_track(run, audit) if run else "<p class='stage'><strong>Koşu henüz açılmadı.</strong> "
               "<span class='muted'>Koşu motor komutuyla açılır; panel koşu açmaz.</span></p>")
            + counts_html
            + cancel_note
            + (f"<div class='note warn' role='status'><p><strong>Karar bekleniyor.</strong> {esc(decision)}</p></div>" if decision else "")
            + (_actions_html(acts) or _actions_html([("Konu planını aç", "/plan")])))
    return f"<section class='today raised' aria-labelledby='h-konu'>{hero}{tech}</section>"


def view_today(st: Store, today: date | None = None, flash: str | None = None,
               gun: int | None = None, ozet_saved: bool = False,
               gorunum: str = "", kart: str = "", odak: bool = False,
               kart_gorunum: str = "", kart_no: int = 1, tur_bitti: bool = False,
               bolum: str = "") -> bytes:
    today = today or today_ist()
    sel = st.selection(today)
    sel_ok = sel if sel and "hata" not in sel else None
    runs = st.runs()
    arch = st.archive()
    run = _today_run(runs, sel_ok, today)
    today_cancelled_run = bool(run and _is_cancelled_run(run))
    active_run = None if today_cancelled_run else run
    sel_cancel = _selection_cancel(sel_ok)
    s = (sel_ok or {}).get("secim") or {}
    title = s.get("baslik") or (run["title"] if run else None)
    active_title = None if (sel_cancel or today_cancelled_run) else title
    question = s.get("arastirma_sorusu") or (_run_question(st, active_run) if active_run else None)
    alerts = ""
    if sel and "hata" in sel:
        alerts += f"<div class='note err' role='alert'><p><strong>Konu seçim kaydı okunamadı.</strong> {esc(sel['hata'])}</p></div>"
    if runs is None:
        alerts += ("<div class='note err' role='alert'><p><strong>Koşu kayıtları okunamadı.</strong> Veritabanı yok veya açılamadı; "
                   "koşu durumu gösterilemiyor.</p></div>")
    if st.planstore.next_period_status().get("gerekli"):
        alerts += ("<div class='note warn'><p><strong>Yeni dönem gerekiyor.</strong> Mevcut dönemde az konu kaldı. "
                   "<a href='/plan'>Konu planını aç</a></p></div>")

    # Okuma stüdyosu için seçili gün (gun parametresi) veya en son yayımlanmış gün
    ordered_runs = sorted(runs or (), key=lambda r: (r["run_date"], r["id"]))
    day_index_map = {r["id"]: i for i, r in enumerate(ordered_runs, 1)}
    study_target = None
    pending_target = None
    explicit_past = False
    if gun is not None:
        target_run = next((r for r in ordered_runs if r["id"] == gun), None)
        pub = _published_for_run(target_run, arch) if target_run else None
        if target_run and pub:
            study_target = (target_run, pub[0], pub[1])
            explicit_past = bool(not run or target_run["id"] != run["id"])
        elif target_run:
            pending_target = target_run
    if study_target is None and pending_target is None:
        for r in reversed(ordered_runs):
            pub = _published_for_run(r, arch)
            if pub:
                study_target = (r, pub[0], pub[1])
                break

    active_strip_id = (pending_target["id"] if pending_target
                       else study_target[0]["id"] if study_target
                       else (active_run["id"] if active_run else None))
    strip_html = (_day_strip_html(st, runs, arch, active_strip_id, "home")
                  if (runs and len(runs) >= 1 and (study_target or pending_target)) else "")

    # Geçmiş gün seçildiyse veya bugün koşu yokken hazır bir rapor varsa:
    # üstteki büyük kart yerine ince tek satır bilgi bandı; birincil eylem "Okumaya başla" olur!
    primary_on_studio = False
    if pending_target:
        try:
            t_date = date.fromisoformat(str(pending_target["run_date"])[:10])
        except ValueError:
            t_date = None
        t_sel = st.selection(t_date) if t_date else None
        t_sel_ok = t_sel if t_sel and "hata" not in t_sel else None
        t_s = (t_sel_ok or {}).get("secim") or {}
        t_title = pending_target["title"] or t_s.get("baslik") or f"Koşu #{pending_target['id']}"
        t_question = _run_question(st, pending_target) or t_s.get("arastirma_sorusu")
        hero_sec = _run_card_html(
            st, pending_target, arch, t_title, t_question,
            sel_ok=t_sel_ok, sel_date=t_date, day_num=day_index_map.get(pending_target["id"]), compact=False,
        )
    elif study_target and (explicit_past or not active_title):
        primary_on_studio = True
        if st.banner_closed:
            hero_sec = ""
        else:
            cur_day_num = day_index_map.get(study_target[0]["id"])
            dismiss_href = f"/band-kapat?geri={quote(st.req_path, safe='/')}"
            dismiss_btn = f"<a class='today-mini-close' href='{dismiss_href}' title='Bu bilgi bandını gizle' aria-label='Bilgi bandını kapat'>×</a>"
            if explicit_past and active_title:
                day_lbl = f"{cur_day_num}. Günü" if cur_day_num else "geçmiş bir günü"
                mini_txt = f"Şu an <strong>{day_lbl}</strong> okuyorsun · Bugünün konusu: <strong>{esc(active_title)}</strong>"
                mini_link = "<a class='today-mini-link' href='/'>Bugüne dön →</a>"
            elif sel_cancel:
                c_reason = (sel_cancel.get("gerekce") or "").strip()
                mini_txt = (f"{esc(tr_date(today))}: {badge('Seçim iptal edildi')} "
                            + (f"{esc(c_reason)} · " if c_reason else "")
                            + "En son hazır rapor açık.")
                mini_link = f"<a class='today-mini-link' href='/p/konu_secimleri/{today.isoformat()}.json'>Seçim kaydı</a>"
            elif today_cancelled_run:
                c_reason = _cancel_reason(run)
                mini_txt = (f"{esc(tr_date(today))}: {badge('İptal edildi')} "
                            + (f"{esc(c_reason)} · " if c_reason else "")
                            + "En son hazır rapor açık.")
                mini_link = "<a class='today-mini-link' href='/plan'>Konu planı</a>"
            else:
                mini_txt = f"{esc(tr_date(today))} için yeni koşu henüz açılmadı; en son hazır rapor açık."
                mini_link = "<a class='today-mini-link' href='/plan'>Konu planı</a>"
            hero_sec = (f"<div class='today-mini' role='status'><span>{mini_txt}</span>"
                        f"<span class='today-mini-acts'>{mini_link}{dismiss_btn}</span></div>")
    elif active_title:
        decision = operator_decision(active_run) if active_run else None
        compact_hero = bool(study_target and active_run and not decision and not _published_for_run(active_run, arch))
        hero_sec = _run_card_html(
            st, active_run, arch, active_title, question,
            sel_ok=sel_ok, sel_date=today, day_num=None, compact=compact_hero,
        )
    elif sel_cancel:
        c_reason = (sel_cancel.get("gerekce") or "").strip()
        c_time = local_time(sel_cancel.get("zaman")) if sel_cancel.get("zaman") else ""
        c_topic = f"<p class='small muted'>İptal edilen konu: {esc(s['baslik'])}</p>" if s.get("baslik") else ""
        c_note = (f"<div class='note' role='status'><p><strong>İptal gerekçesi:</strong> {esc(c_reason)}"
                  + (f" <span class='small muted'>({c_time})</span>" if c_time else "") + "</p></div>") if c_reason else ""
        hero_sec = ("<section class='today raised' aria-labelledby='h-konu'>"
                    f"<p class='today-meta'>{badge('Seçim iptal edildi')} {esc(tr_date(today))}</p>"
                    "<h2 id='h-konu' class='topic'>Seçim iptal edildi</h2>"
                    f"<p class='topic-q'>{esc(tr_date(today))} tarihli konu seçimi kullanıcı kararıyla iptal edildi.</p>"
                    f"{c_topic}{c_note}"
                    + _actions_html([("Konu planını aç", "/plan"), ("Seçim kaydı", f"/p/konu_secimleri/{today.isoformat()}.json")])
                    + "</section>")
    elif today_cancelled_run:
        c_reason = _cancel_reason(run)
        c_note = f"<div class='note' role='status'><p><strong>İptal gerekçesi:</strong> {esc(c_reason)}</p></div>" if c_reason else ""
        hero_sec = ("<section class='today raised' aria-labelledby='h-konu'>"
                    f"<p class='today-meta'>{badge('İptal edildi')} {esc(tr_date(today))}</p>"
                    "<h2 id='h-konu' class='topic'>Bugün için etkin koşu yok</h2>"
                    f"<p class='topic-q'>{esc(tr_date(today))} tarihli koşu kullanıcı kararıyla iptal edildi.</p>"
                    f"{c_note}" + _actions_html([("Konu planını aç", "/plan")]) + "</section>")
    else:
        cur = st.planstore.current()
        i = _day_index(cur) if cur else None
        plan_hint = (f"<p class='small'>Plan sırasına göre bugünün konusu: <strong>{esc(cur['konular'][i]['baslik'])}</strong>. "
                     "Seçim kaydı olmadığı için koşu açılmadı.</p>") if i is not None else ""
        hero_sec = ("<section class='today raised' aria-labelledby='h-konu'><h2 id='h-konu' class='topic'>Bugün için kayıtlı konu yok</h2>"
                    f"<p class='topic-q'>{esc(tr_date(today))} tarihli konu seçimi veya koşu bulunmadı. Konu seçimi ve koşu motor "
                    f"komutlarıyla açılır; panel araştırma başlatmaz.</p>{plan_hint}"
                    + _actions_html([("Konu planını aç", "/plan")]) + "</section>")

    # Günün Tekrar Kuyruğu (aralıklı tekrar bekleyen kartlar varsa)
    due_html = ""
    if not odak and ordered_runs:
        today_s = today.isoformat()
        total_due = 0
        first_due_run = None
        for r in reversed(ordered_runs):
            if not _published_for_run(r, arch):
                continue
            dc = st.notes.due_cards_count(r["id"], today_s)
            if dc["tekrar_bekleyen"]:
                total_due += dc["tekrar_bekleyen"]
                if first_due_run is None:
                    first_due_run = r
        if total_due and first_due_run:
            due_href = f"/?gun={first_due_run['id']}&gorunum=alistirma&kart=tekrar&kart_gorunum=tek#bilgi-kartlari"
            due_html = (
                "<div class='due-banner' role='region' aria-label='Günün tekrar kuyruğu'>"
                f"<span>Tekrar zamanı: <strong>{total_due} bilgi kartı</strong> pekiştirme bekliyor.</span>"
                f"<a class='resume-cta' href='{esc(due_href)}'>Tekrar oturumunu başlat →</a></div>"
            )

    # Kaldığım yerden devam et şeridi (çerezde son açık rapor/görünüm varsa ve şu an farklı bir yerdeysen)
    resume_html = ""
    if not odak and st.last_read:
        lr_id, lr_mode = st.last_read
        lr_run = next((r for r in ordered_runs if r["id"] == lr_id), None)
        if lr_run and _published_for_run(lr_run, arch):
            cur_id = study_target[0]["id"] if study_target else None
            if lr_id != cur_id or (lr_mode and lr_mode != gorunum):
                lr_day = day_index_map.get(lr_id)
                lr_href = f"/?gun={lr_id}" + (f"&gorunum={lr_mode}" if lr_mode else "") + "#okuma-alani"
                lr_lbl = VIEW_LABELS.get(lr_mode, "")
                mode_tag = f" · {lr_lbl}" if lr_mode and lr_lbl else ""
                resume_html = (
                    "<div class='resume-pill' role='region' aria-label='Kaldığın yerden devam et'>"
                    f"<span>Son açık çalışma: <strong>{lr_day}. Gün — {esc(lr_run['title'])}</strong>{esc(mode_tag)}</span>"
                    f"<a class='resume-cta' href='{esc(lr_href)}'>Kaldığın yerden devam et →</a></div>"
                )

    # Doğrudan okuma ve öğrenme stüdyosu (en son hazır gün veya seçili gün)
    studio_sec = ""
    if study_target:
        sr, sg, sv = study_target
        ret = f"/?gun={sr['id']}" if gun is not None else "/"
        studio_sec = (f"<section class='studio-sec' aria-label='Günlük okuma ve öğrenme stüdyosu'>"
                      f"{_studio_html(st, sr, sg, sv, day_index_map.get(sr['id']), primary_download=False, ozet_saved=ozet_saved, return_to=ret, view_mode=gorunum, card_filter=kart, primary_read=primary_on_studio, focus_mode=odak, card_mode=kart_gorunum, card_idx=kart_no, drill_done=tur_bitti, active_section=bolum)}</section>")

    # Önceki koşular (odak modunda gizlenir)
    prev_sec = ""
    if not odak:
        cur_card_run = pending_target or active_run
        prev = [r for r in runs or () if not cur_card_run or r["id"] != cur_card_run["id"]][:6]
        if prev:
            rows = []
            for r in prev:
                label, kind = _run_state_short(r)
                acts = run_actions(st, r, arch)
                link = (f"<a class='link-more' href='{esc(acts[0][1])}'>{esc(acts[0][0])}</a>" if acts else "")
                reason = _cancel_reason(r)
                reason_span = f"<span class='small muted' style='display:block'>{esc(reason)}</span>" if reason else ""
                rows.append(f"<li><time datetime='{esc(r['run_date'])}'>{esc(tr_date(r['run_date']))}</time>"
                            f"<span class='t'>{esc(r['title'])}{reason_span}</span>{badge(label, kind)}{link}</li>")
            prev_sec = (f"<section class='section' aria-labelledby='h-onceki'><h2 id='h-onceki'>Önceki koşular</h2>"
                        f"<ul class='runs'>{''.join(rows)}</ul><p class='small'><a href='/arsiv'>Tüm raporlar</a></p></section>")
        elif runs == [] and not active_run:
            prev_sec = "<section class='section'><h2>Önceki koşular</h2><p class='empty'>Henüz kayıtlı koşu yok.</p></section>"
    return layout("Bugün", alerts + strip_html + due_html + resume_html + hero_sec + studio_sec + prev_sec, "home",
                  esc(tr_date(today, True)), None, st, flash, focus=odak)


def _notebook_markdown(st: Store) -> str:
    """Çalışma Defterim içeriğini kişisel Markdown yedek dosyasına dönüştürür."""
    runs = st.runs() or []
    ordered = sorted(runs, key=lambda r: (r["run_date"], r["id"]))
    day_map = {r["id"]: i for i, r in enumerate(ordered, 1)}
    today_s = today_ist().isoformat()
    lines = ["# YBS Araştırma Paneli — Çalışma Defterim", ""]
    any_row = False
    for r in reversed(ordered):
        data = st.notes.all_for_run(r["id"])
        cs = st.notes.due_cards_count(r["id"], today_s)
        if not (data["ozet"] or data["makaleler"] or data["durum"] or cs["toplam_puanli"]):
            continue
        any_row = True
        dur_lbl = {"okudum": "Okundu", "tekrar": "Tekrar edilecek"}.get(data["durum"], "")
        lines.append(f"## {day_map[r['id']]}. Gün — {r['title']} ({r['run_date']})" + (f" · {dur_lbl}" if dur_lbl else ""))
        lines.append("")
        if cs["toplam_puanli"]:
            lines.append(f"- **Bilgi kartları:** {cs['bildim']} biliyorum · {cs['tekrar_bekleyen']} tekrar bekliyor ({cs['toplam_puanli']} puanlandı)")
            lines.append("")
        if data["ozet"]:
            lines.append("### Feynman Özeti")
            lines.append("")
            lines.append(data["ozet"].get("metin", "").strip())
            lines.append("")
        if data["makaleler"]:
            lines.append("### Makale Notları")
            lines.append("")
            for a in data["makaleler"]:
                lines.append(f"- **{a.get('aday_no')} — {a.get('makale') or ''}**: {a.get('metin', '').strip()}")
            lines.append("")
    if not any_row:
        lines.append("Henüz kayıtlı kişisel özet veya makale notu yok.")
    return "\n".join(lines).strip() + "\n"


def view_notebook(st: Store, filtre: str = "") -> bytes:
    """Çalışma Defterim: tüm günlerdeki Feynman özetleri, makale notları, kart pekiştirmeleri ve tekrar işaretleri tek yerde."""
    runs = st.runs() or []
    arch = st.archive()
    ordered = sorted(runs, key=lambda r: (r["run_date"], r["id"]))
    day_map = {r["id"]: i for i, r in enumerate(ordered, 1)}
    today_s = today_ist().isoformat()
    latest_ready = next((r for r in reversed(ordered) if _published_for_run(r, arch)), None)
    cta_href = f"/?gun={latest_ready['id']}" if latest_ready else "/"
    cta_lbl = f"Son raporu okumaya başla ({day_map[latest_ready['id']]}. Gün)" if latest_ready else "Bugünkü çalışmaya git"

    entries = []
    for r in reversed(ordered):
        data = st.notes.all_for_run(r["id"])
        cs = st.notes.due_cards_count(r["id"], today_s)
        data["kartlar"] = cs
        if data["ozet"] or data["makaleler"] or data["durum"] or cs["toplam_puanli"]:
            entries.append((r, day_map[r["id"]], data))

    counts = {
        "": len(entries),
        "ozet": sum(1 for _, _, d in entries if d["ozet"]),
        "makale": sum(1 for _, _, d in entries if d["makaleler"]),
        "kartlar": sum(1 for _, _, d in entries if d["kartlar"]["tekrar_bekleyen"]),
        "tekrar": sum(1 for _, _, d in entries if d["durum"] == "tekrar"),
    }
    if filtre not in counts:
        filtre = ""
    tabs = (("", "Tümü"), ("ozet", "Feynman özetleri"), ("makale", "Makale notları"),
            ("kartlar", "Tekrar bekleyen kartlar"), ("tekrar", "Tekrar edilecekler"))
    quick = ("<nav class='quick' aria-label='Defter filtresi'>" + "".join(
        f"<a href='/defter{('?f=' + k) if k else ''}'" + (" aria-current='true'" if k == filtre else "")
        + f">{lbl}<span>{counts[k]}</span></a>" for k, lbl in tabs) + "</nav>")

    shown = [e for e in entries if (
        filtre == "" or
        (filtre == "ozet" and e[2]["ozet"]) or
        (filtre == "makale" and e[2]["makaleler"]) or
        (filtre == "kartlar" and e[2]["kartlar"]["tekrar_bekleyen"]) or
        (filtre == "tekrar" and e[2]["durum"] == "tekrar")
    )]

    if not entries:
        content = ("<div class='raised'><p>Henüz kişisel Feynman özeti, kart değerlendirmesi, öğrenme işareti veya makale notu eklemediniz. "
                   "Bir günün raporunu okuyup kendi cümlelerinizle özet yazarak veya bir kaynağa not düşerek başlayabilirsiniz.</p>"
                   f"<div class='actions'><a class='btn primary' href='{esc(cta_href)}'>{esc(cta_lbl)}</a></div></div>")
    elif not shown:
        content = ("<p class='empty'>Bu filtrede kayıt yok. <a href='/defter'>Tüm kayıtları göster</a>.</p>"
                   f"<div class='actions'><a class='btn primary' href='{esc(cta_href)}'>{esc(cta_lbl)}</a>"
                   "<a class='btn' href='/defter/indir'>Defteri Markdown indir</a></div>")
    else:
        cards = []
        for r, dnum, data in shown:
            st_badge = (badge("✓ Okundu", "ok") if data["durum"] == "okudum"
                        else badge("↻ Tekrar edilecek", "warn") if data["durum"] == "tekrar" else "")
            cs = data["kartlar"]
            kart_html = ""
            if cs["toplam_puanli"]:
                drill_href = (f"/?gun={r['id']}&gorunum=alistirma&kart={'tekrar' if cs['tekrar_bekleyen'] else ''}&kart_gorunum=tek#bilgi-kartlari")
                drill_lbl = "Tekrar oturumunu başlat →" if cs["tekrar_bekleyen"] else "Kartları çalış →"
                kart_html = (
                    "<div class='nb-cards-row'><span>Bilgi kartları: "
                    f"<strong>{cs['bildim']}</strong> biliyorum · <strong>{cs['tekrar_bekleyen']}</strong> tekrar bekliyor "
                    f"({cs['toplam_puanli']} puanlandı)</span>"
                    f"<a class='resume-cta' href='{esc(drill_href)}'>{drill_lbl}</a></div>"
                )
            oz_html = ""
            if data["ozet"]:
                oz = data["ozet"]
                oz_html = (f"<div class='nb-ozet'><p><strong>Feynman özeti</strong> "
                           f"<span class='small muted'>({local_time(oz.get('guncelleme'))})</span></p>"
                           f"<p>{esc(oz.get('metin', ''))}</p>"
                           f"<a class='link-more' href='/?gun={r['id']}#feynman-ozet'>Özeti düzenle</a></div>")
            art_html = ""
            if data["makaleler"]:
                lis = "".join(
                    f"<li><div class='nba-head'><span class='bib-code'>{esc(a.get('aday_no'))}</span>"
                    f"<strong>{esc(a.get('makale') or a.get('aday_no'))}</strong>"
                    f"<a class='link-more' href='/kaynaklar/{r['id']}/{esc(a.get('aday_no'))}#not'>Notu aç</a></div>"
                    f"<p>{esc(a.get('metin', ''))}</p></li>" for a in data["makaleler"]
                )
                art_html = f"<ul class='nb-articles'>{lis}</ul>"
            cards.append(
                f"<article class='nb-card'><div class='nb-head'><div>"
                f"<span class='badge ok'>{dnum}. Gün</span> <span class='small muted'>{esc(tr_date(r['run_date']))}</span>"
                f"<h2><a href='/?gun={r['id']}'>{esc(r['title'])}</a></h2></div>{st_badge}</div>"
                f"{kart_html}{oz_html}{art_html}</article>"
            )
        content = (f"<div class='actions' style='margin:0 0 var(--s4)'>"
                   f"<a class='btn primary' href='{esc(cta_href)}'>{esc(cta_lbl)}</a>"
                   "<a class='btn' href='/defter/indir'>Defteri Markdown indir</a></div>"
                   f"<div class='nb-list'>{''.join(cards)}</div>")
    body = quick + f"<p class='result' role='status'><strong>{len(shown)}</strong> gün gösteriliyor.</p>" + content
    return layout("Çalışma defterim", body, "defter",
                  "Tüm günlerde aldığınız kişisel Feynman özetleri, kart pekiştirmeleri, makale notları ve tekrar işaretleri. Yalnız panel_notlari/ klasöründen okunur.",
                  None, st)


# ------------------------------------------------------------------ kaynaklar
QUICK = (("onayli", "Onaylılar"), ("pdf", "Yerel PDF"), ("notlu", "Notlular"), ("tumu", "Tümü"))
PAGE_SIZE = 50


def list_state(get) -> dict:
    """Kaynak listesi durumu (URL'de taşınır): hızlı filtre g, arama q, ayrıntılı karar/erişim. Yalnız bilinen değerler."""
    g, k, e = get("g"), get("karar"), get("erisim")
    g = g or {"onayli": "onayli"}.get(k, "") or {"yerel_pdf": "pdf"}.get(e, "")   # eski bağlantılar
    sp = get("s")
    return {"g": g if g in dict(QUICK) else "", "q": get("q")[:100].strip(),
            "karar": k if k in srcmod.KARAR_TR else "", "erisim": e if e in srcmod.ERISIM_TR else "",
            "s": sp if re.fullmatch(r"[0-9]{1,4}", sp) and int(sp) > 1 else ""}


def list_qs(state: dict | None, **extra) -> str:
    pairs = [(k, v) for k, v in {**(state or {}), **extra}.items() if v]
    return ("?" + urlencode(pairs)) if pairs else ""


def apply_list(recs: list[dict], state: dict, noted: set[str]) -> tuple[str, list[dict]]:
    """Hızlı filtre (varsayılan: onaylı kaynak varsa Onaylılar, yoksa Tümü) + arama + ayrıntılı filtre."""
    g = state.get("g") or ("onayli" if any(r["onay"] == "kullanildi" for r in recs) else "tumu")
    base = {"onayli": [r for r in recs if r["onay"] == "kullanildi"], "pdf": [r for r in recs if r["pdf"].get("uygun")],
            "notlu": [r for r in recs if r["aday_no"] in noted], "tumu": recs}[g]
    return g, srcmod.filtered(base, state.get("q", ""), state.get("karar", ""), state.get("erisim", ""))


def _decision_badge(r: dict) -> str:
    if r.get("onay") == "kullanildi":
        return badge("Onaylandı", "ok")
    if r.get("onay"):
        return badge(srcmod.ONAY_TR.get(r["onay"], r["onay"]))
    k = r.get("karar")
    return badge("Eleme: " + srcmod.KARAR_TR[k], {"dahil": "ok", "insana_sor": "warn"}.get(k, "")) if k in srcmod.KARAR_TR \
        else badge("Eleme kararı yok")


def _karar_badge(r: dict) -> str:
    """Okuyucu: eleme kararı ve onay ayrı ayrı."""
    k = r.get("karar")
    out = badge("Eleme: " + srcmod.KARAR_TR[k], {"dahil": "ok", "insana_sor": "warn"}.get(k, "")) if k in srcmod.KARAR_TR \
        else badge("Eleme kararı yok")
    if r.get("onay"):
        out += badge("Onaylandı", "ok") if r["onay"] == "kullanildi" else badge(srcmod.ONAY_TR.get(r["onay"], r["onay"]))
    return out


def _erisim_badge(r: dict) -> str:
    e = r.get("erisim")
    if e == "tam_metin":
        if r["pdf"].get("uygun"):
            return badge("Yerel PDF", "ok")
        if r.get("kaynak_kaydi"):
            return badge("Tam metin, PDF doğrulanamadı", "warn")
        return badge("Tam metin bağlantısı")
    return badge(srcmod.ERISIM_TR.get(e, "Erişim belirtilmemiş"))


def _hakem_badge(r: dict) -> str:
    h = r.get("hakem_durum")
    return badge(srcmod.HAKEM_TR.get(h, "Hakemlik belirtilmemiş"), {"dogrulandi": "ok", "belirsiz": "warn", "hayir": "warn"}.get(h, ""))


def _authors(r: dict, n: int = 3) -> str:
    a = r.get("yazarlar") or []
    return (", ".join(a[:n]) + (" vd." if len(a) > n else "")) if a else "Yazar belirtilmemiş"


def _short_cite(r: dict) -> str:
    a = r.get("yazarlar") or []
    who = (a[0].split()[-1] + (" vd." if len(a) > 2 else f" ve {a[1].split()[-1]}" if len(a) == 2 else "")) if a else "Yazar yok"
    return f"{who} ({r.get('yil') or 't.y.'}), {r.get('dergi') or 'yayın yeri belirtilmemiş'}"


def _run_or_404(st: Store, run_id: int):
    run = st.run(run_id)
    d = st.run_dir(run) if run else None
    return run, d


def run_picker(st: Store, run) -> str:
    """Tek satırlık koşu seçici (betiksiz açılır liste); koşu değişince filtreler sıfırlanır."""
    runs = st.runs() or []
    items = "".join(f"<li><a href='/kaynaklar/{r['id']}'" + (" aria-current='page'" if r["id"] == run["id"] else "")
                    + f">Koşu #{r['id']}, {esc(tr_date(r['run_date']))}<span>{esc(r['title'])}</span></a></li>" for r in runs)
    return (f"<details class='runpick'><summary><span class='sr-only'>Koşu seç: </span>Koşu #{run['id']}, "
            f"{esc(tr_date(run['run_date']))}</summary><ul>{items}</ul></details>")


def view_sources(st: Store, run_id: int, state: dict | None = None) -> tuple[int, bytes]:
    state = {"g": "", "q": "", "karar": "", "erisim": "", "s": "", **(state or {})}
    run, d = _run_or_404(st, run_id)
    if not run or not d:
        return 404, layout("Kaynaklar", "<p class='empty'>Bu koşu veya koşu klasörü bulunamadı.</p>"
                                        "<p><a href='/kaynaklar'>Güncel koşunun kaynaklarına git</a></p>", "kaynaklar", st=st)
    data = srcmod.load(d, st.raw, stage=run["stage"])
    recs = data["kayitlar"]
    noted = st.notes.has(run_id)
    g, shown = apply_list(recs, state, noted)
    pages = max(1, -(-len(shown) // PAGE_SIZE))
    page = min(int(state["s"] or 1), pages)
    cur = {**state, "g": g, "s": str(page) if page > 1 else ""}
    page_items = shown[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    counts = {"onayli": sum(r["onay"] == "kullanildi" for r in recs), "pdf": sum(bool(r["pdf"].get("uygun")) for r in recs),
              "notlu": sum(r["aday_no"] in noted for r in recs), "tumu": len(recs)}
    base = f"/kaynaklar/{run_id}"
    quick = ("<nav class='quick' aria-label='Hızlı filtre'>" + "".join(
        f"<a href='{base}{esc(list_qs({**state, 'g': k, 's': ''}))}'" + (" aria-current='true'" if k == g else "")
        + f">{v}<span>{counts[k]}</span></a>" for k, v in QUICK) + "</nav>")
    k_opts = "".join(f"<option value='{k}'" + (" selected" if k == state["karar"] else "") + f">{v}</option>"
                     for k, v in srcmod.KARAR_TR.items())
    e_opts = "".join(f"<option value='{k}'" + (" selected" if k == state["erisim"] else "") + f">{v}</option>"
                     for k, v in srcmod.ERISIM_TR.items())
    more_open = " open" if state["karar"] or state["erisim"] else ""
    form = (f"<form class='find' method='get' action='{base}' role='search' aria-label='Kaynaklarda ara'>"
            f"<input type='hidden' name='g' value='{g}'>"
            "<div class='find-row'><label class='sr-only' for='q'>Ara</label>"
            f"<input type='search' id='q' name='q' value='{esc(state['q'])}' maxlength='100' placeholder='Başlık, yazar, dergi, DOI veya A01'>"
            "<button class='btn' type='submit'>Ara</button></div>"
            f"<details class='more'{more_open}><summary>Ayrıntılı filtre</summary><div class='more-body'>"
            f"<div><label for='karar'>Eleme kararı</label><select id='karar' name='karar'><option value=''>Tümü</option>{k_opts}</select></div>"
            f"<div><label for='erisim'>Erişim</label><select id='erisim' name='erisim'><option value=''>Tümü</option>{e_opts}</select></div>"
            "<div><button class='btn' type='submit'>Uygula</button></div></div></details></form>")
    items = []
    for r in page_items:
        link = f"{base}/{r['aday_no']}{esc(list_qs(cur))}"
        pdf = (f"<a class='btn' href='{base}/{r['aday_no']}/pdf' target='_blank' rel='noopener' "
               f"aria-label='{r['aday_no']} PDF dosyasını yeni sekmede aç'>PDF</a>") if r["pdf"].get("uygun") else ""
        flags = _decision_badge(r) + _erisim_badge(r) + (badge("Notunuz var", "ok") if r["aday_no"] in noted else "")
        items.append(f"<li><span class='code'>{r['aday_no']}</span><div><h2><a href='{link}'>{esc(r['baslik'])}</a></h2>"
                     f"<span class='by'>{esc(_short_cite(r))}</span>"
                     + (f"<p class='why'>{esc(r['gerekce'])}</p>" if r.get("gerekce") else "")
                     + f"<span class='flags'>{flags}</span></div>" + (f"<div class='actions'>{pdf}</div>" if pdf else "") + "</li>")
    label = dict(QUICK)[g]
    narrowed = bool(state["q"] or state["karar"] or state["erisim"])
    if not recs:
        lst = ("<p class='empty'>Bu koşuda henüz kaynak listesi yok. Liste tarama ve eleme sonrasında oluşur.</p>")
    elif not shown:
        hint = {"notlu": "Henüz not aldığınız kaynak yok. Bir makaleyi açıp not ekleyince burada görünür.",
                "pdf": "Bu koşuda doğrulanmış yerel PDF yok.", "onayli": "Bu koşuda onaylanmış kaynak yok."}.get(g, "")
        lst = (f"<p class='empty'>{esc(hint if not narrowed and hint else 'Bu filtrede kaynak yok.')} "
               + (f"<a href='{base}{esc(list_qs({'g': g}))}'>Aramayı temizle</a> veya " if narrowed else "")
               + f"<a href='{base}?g=tumu'>tüm {len(recs)} kaynağı gösterin</a>.</p>")
    else:
        start = (page - 1) * PAGE_SIZE + 1
        lst = f"<ol class='sources' start='{start}' aria-label='{esc(label)}'>{''.join(items)}</ol>"
        if pages > 1:
            def plink(n: int, txt: str) -> str:
                return f"<a class='btn' href='{base}{esc(list_qs({**cur, 's': str(n) if n > 1 else ''}))}'>{txt}</a>"
            prev_l = plink(page - 1, "← Önceki sayfa") if page > 1 else "<span></span>"
            next_l = plink(page + 1, "Sonraki sayfa →") if page < pages else "<span></span>"
            lst += (f"<nav class='pager' aria-label='Kaynak listesi sayfaları'>{prev_l}"
                    f"<span class='pos'>Sayfa {page} / {pages} · {start}–{start + len(page_items) - 1} / {len(shown)}</span>"
                    f"{next_l}</nav>")
    warn = ""
    if data["eksik"]:
        warn = ("<div class='note warn'><p><strong>Kaynak listesi eksik olabilir.</strong> Okunamayan dosyalar: "
                + esc(", ".join(data["eksik"])) + ".</p></div>")
    elif data.get("kaynaklar_bekleniyor"):
        warn = "<div class='note'><p>Onaylı kaynak listesi onaydan sonra oluşacak.</p></div>"
    result = (f"<p class='result' role='status'><strong>{esc(label)}</strong>: {len(shown)} kaynak"
              + (f", “{esc(state['q'])}” araması" if state["q"] else "") + (", ayrıntılı filtre açık" if state["karar"] or state["erisim"] else "")
              + (f" <a href='{base}{esc(list_qs({'g': g}))}'>Temizle</a>" if narrowed else "") + "</p>")
    body = (f"<div class='toolbar'>{run_picker(st, run)}{quick}</div>{form}{warn}{result}{lst}")
    return 200, layout("Kaynaklar", body, "kaynaklar", esc(run["title"]), None, st)


def _doi_url(doi: str) -> str | None:
    return f"https://doi.org/{quote(doi, safe='/:;()._-<>')}" if re.fullmatch(r"10\.\d{4,9}/\S{1,200}", doi or "") else None


def note_panel(run_id: int, r: dict, note: dict | None, text: str | None = None, error: str = "", saved: bool = False,
               rev: int | None = None, qs: str = "") -> str:
    """rev verilirse (gönderilen formun revizyonu) korunur: yeniden gönderim normal revizyon kontrolünden geçer."""
    rev = int((note or {}).get("revizyon", 0)) if rev is None else rev
    value = text if text is not None else (note or {}).get("metin", "")
    if error:
        state = (f"<div class='note err' role='alert' id='not-durum'><p><strong>Not kaydedilemedi.</strong> {esc(error)} "
                 "Metniniz aşağıda duruyor.</p></div>")
    elif saved and note:
        state = (f"<div class='access ok' role='status' id='not-durum'><p><strong>Not kaydedildi.</strong> "
                 f"{local_time(note.get('guncelleme'))}, revizyon {rev}.</p></div>")
    elif note:
        state = f"<p class='save-state' id='not-durum'>Son kayıt {local_time(note.get('guncelleme'))}</p>"
    else:
        state = "<p class='save-state' id='not-durum'>Bu makale için henüz not yok.</p>"
    inv = " aria-invalid='true'" if error else ""
    if error and note and rev != int(note.get("revizyon", 0)):
        state += ("<details class='verify'><summary>Kayıtlı sürümü göster</summary>"
                  f"<p class='small muted'>Revizyon {esc(note.get('revizyon'))}, {local_time(note.get('guncelleme'))}. Bu formdaki metin "
                  "onun üzerine yazılmaz; birleştirmek için sayfayı yenileyip metninizi yeniden ekleyin.</p>"
                  f"<pre tabindex='0'>{esc(note.get('metin', ''))}</pre></details>")
    return (f"<aside class='notes' id='not' aria-labelledby='h-not'>"
            "<p class='only-narrow' style='margin:0 0 var(--s2)'><a class='link-more' href='#makale'>Makaleye dön</a></p>"
            f"<h2 id='h-not'>Kişisel not</h2>{state}"
            f"<form method='post' action='/kaynaklar/{run_id}/{r['aday_no']}/not{esc(qs)}'>{csrf_field()}"
            f"<input type='hidden' name='rev' value='{rev}'>"
            f"<label class='small muted' for='not-metin'>{esc(r['aday_no'])} için notunuz. Kaydetmeden sayfadan çıkarsanız metin kaybolur.</label>"
            f"<textarea id='not-metin' name='metin' maxlength='{20000}' aria-describedby='not-durum not-yer'{inv}>{esc(value)}</textarea>"
            "<div class='actions' style='margin:0'><button class='btn primary' type='submit'>Notu kaydet</button></div>"
            f"<details class='verify' id='not-yer'><summary>Not nerede saklanır?</summary><p class='small muted'>Yalnız bu bilgisayarda "
            f"<code>panel_notlari/kosu-{run_id}/{esc(r['aday_no'])}.json</code> dosyasına yazılır. Araştırma kayıtlarını, raporları ve "
            "wiki’yi değiştirmez.</p></details></form></aside>")


def view_source(st: Store, run_id: int, aday: str, text: str | None = None, error: str = "", saved: bool = False,
                rev: int | None = None, code: int | None = None, state: dict | None = None) -> tuple[int, bytes]:
    state = state or {"g": "", "q": "", "karar": "", "erisim": ""}
    run, d = _run_or_404(st, run_id)
    recs = srcmod.load(d, st.raw)["kayitlar"] if d else []
    r = next((x for x in recs if x["aday_no"] == aday), None)
    if not run or r is None:
        return 404, layout("Kaynak bulunamadı", "<p class='empty'>Bu koşuda bu aday kimliği yok.</p>"
                                                f"<p><a href='/kaynaklar/{run_id}'>Kaynak listesine dön</a></p>", "kaynaklar", st=st)
    try:
        note = st.notes.get(run_id, aday)
    except NoteError as exc:
        note, error = None, error or str(exc)
    g, shown = apply_list(recs, state, st.notes.has(run_id))
    cur = {**state, "g": g}
    if not any(x["aday_no"] == aday for x in shown):          # liste dışı açıldıysa: tüm kaynaklarda gezin
        cur, shown = {"g": "tumu", "q": "", "karar": "", "erisim": ""}, recs
    i = next(n for n, x in enumerate(shown) if x["aday_no"] == aday)
    page = i // PAGE_SIZE + 1                                  # dönüş bağlantısı makalenin bulunduğu liste sayfasına
    cur = {**cur, "s": str(page) if page > 1 else ""}
    qs = list_qs(cur)
    base = f"/kaynaklar/{run_id}/{aday}"
    pdf = r["pdf"]
    doi_url = _doi_url(r["doi"])
    pub = doi_url or r.get("landing")
    pub_link = (f"<a class='btn' href='{esc(pub)}' target='_blank' rel='noopener noreferrer'>Yayıncı sayfasını aç (yeni sekme)</a>") if pub else ""
    if pdf.get("uygun"):
        access = ("<div class='access ok compact'><p><strong>Tam metin: doğrulanmış yerel açık erişim PDF'si.</strong></p>"
                  "<details class='verify'><summary>Doğrulama ayrıntıları</summary><ul class='small'>"
                  "<li>Dosyanın SHA-256'sı kaynak kaydıyla eşleşiyor; PDF kimliği doğrulandı.</li>"
                  + (f"<li>Lisans: <code>{esc(pdf.get('lisans'))}</code></li>" if pdf.get("lisans") else "")
                  + (f"<li>Sürüm: {esc(r['surum'])}</li>" if r.get("surum") else "")
                  + "<li>Sayfa etiketleri PDF sırasıdır; basılı sayfa numarası değildir.</li></ul></details></div>"
                  f"<div class='actions' style='margin:0 0 var(--s3)'><a class='btn' href='{base}/pdf' target='_blank' rel='noopener'>"
                  f"PDF'yi yeni sekmede aç</a><a class='btn' href='{base}/pdf?indir=1'>PDF'yi indir</a>{pub_link}</div>"
                  f"<iframe class='pdf-frame' src='{base}/pdf' title='{esc(aday)} tam metin PDF'></iframe>"
                  "<p class='small muted'>PDF burada görünmüyorsa yukarıdaki bağlantıyla yeni sekmede açın.</p>")
    elif r["erisim"] == "tam_metin":
        why = pdf.get("neden") if r.get("kaynak_kaydi") else "Bu aday onaylı kaynak listesinde değil; yerel dosya alınmadı."
        access = (f"<div class='access warn'><p><strong>Tam metin kaydı var, yerel PDF panelde açılmıyor.</strong> {esc(why)}</p>"
                  "<p class='small'>Tam metin iddiası bu panelde doğrulanmış sayılmaz.</p></div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    elif r["erisim"] == "yalnizca_ozet":
        access = ("<div class='access compact'><p><strong>Yalnız özet.</strong> Tam metin okunmadı; yöntem ayrıntısı ve sayfa numarası "
                  "bu kayıttan türetilemez.</p>"
                  + (f"<details class='verify'><summary>Erişim kaydı</summary><p class='small'>{esc(r['erisim_not'])}</p></details>"
                     if r.get("erisim_not") else "") + "</div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    else:
        access = ("<div class='access'><p><strong>" + esc(srcmod.ERISIM_TR.get(r["erisim"], "Erişim düzeyi belirtilmemiş"))
                  + ".</strong> Özet veya tam metin kayıtlı değil.</p></div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    abstract = (f"<h2>Özet</h2><p class='abstract'>{esc(r['ozet'])}</p>" if r.get("ozet")
                else "<h2>Özet</h2><p class='empty'>Özet kayıtlı değil.</p>")
    extract = ""
    tp = srcmod.text_path(d, r)
    if tp:
        if r["erisim"] == "yalnizca_ozet":
            ex_lbl, ex_open = "Çıkarılmış metin (yalnız özet)", ""
        elif pdf.get("uygun"):
            ex_lbl, ex_open = "PDF'den çıkarılmış metin", ""
        else:
            ex_lbl, ex_open = "PDF'den çıkarılmış metin", " open"
        extract = (f"<details class='tech'{ex_open}><summary>{ex_lbl}</summary>"
                   f"<pre class='extract' tabindex='0'>{esc(tp.read_text(encoding='utf-8', errors='replace'))}</pre></details>")
    cite = ", ".join(x for x in (f"{r['dergi']}" if r["dergi"] else "", f"cilt {r['cilt']}" if r.get("cilt") else "",
                                  f"sayı {r['sayi']}" if r.get("sayi") else "", f"s. {r['sayfa']}" if r.get("sayfa") else "") if x)
    doi_html = (f"<a href='{esc(doi_url)}' target='_blank' rel='noopener noreferrer'>{esc(r['doi'])}</a>" if doi_url
                else esc(r["doi"] or "Yok"))
    facts = (f"<dl class='facts'><dt>Yazarlar</dt><dd>{esc(', '.join(r['yazarlar']) or 'Belirtilmemiş')}</dd>"
             f"<dt>Yıl</dt><dd>{esc(r['yil'] or 'Belirtilmemiş')}</dd><dt>Yayın</dt><dd>{esc(cite or 'Belirtilmemiş')}</dd>"
             f"<dt>DOI</dt><dd>{doi_html}</dd></dl>")
    hakem = ("<h2>Hakemlik dayanağı</h2>" + f"<p>{_hakem_badge(r)}</p>"
             + ("<ul class='small'>" + "".join(f"<li>{esc(x)}</li>" for x in r["hakem_dayanak"]) + "</ul>" if r["hakem_dayanak"]
                else "<p class='small'>Kayıtlı dayanak bulunamadı.</p>")
             + (f"<p class='small muted'>{esc(r['hakem_belirsizlik'])}</p>" if r.get("hakem_belirsizlik") else ""))
    screening = ("<h2>Eleme</h2>" + f"<p>{_karar_badge(r)}</p>"
                 + (f"<p class='small'>{esc(r['gerekce'])}</p>" if r.get("gerekce") else "<p class='small'>Gerekçe kayıtlı değil.</p>")
                 + (f"<p class='small muted'>Kural {esc(r['kural'])}</p>" if r.get("kural") else ""))
    prev_r, next_r = (shown[i - 1] if i > 0 else None), (shown[i + 1] if i + 1 < len(shown) else None)
    label = dict(QUICK)[cur["g"]]

    def pager(where: str) -> str:
        return (f"<nav class='pager' aria-label='{esc(label)} içinde gezin ({where})'>"
                + (f"<a class='link-more' href='/kaynaklar/{run_id}/{prev_r['aday_no']}{esc(qs)}'>Önceki: {prev_r['aday_no']}</a>"
                   if prev_r else "<span></span>")
                + f"<span class='pos'>{i + 1}/{len(shown)}</span>"
                + (f"<a class='link-more' href='/kaynaklar/{run_id}/{next_r['aday_no']}{esc(qs)}'>Sonraki: {next_r['aday_no']}</a>"
                   if next_r else "<span></span>") + "</nav>")
    back = (f"<div class='readbar'><a class='link-more back' href='/kaynaklar/{run_id}{esc(qs)}'>Kaynaklara dön ({esc(label)})</a>"
            "<a class='link-more only-narrow' href='#not'>Nota geç</a>" f"{pager('üst')}</div>")
    to_note = ("<p class='only-narrow' style='margin:0 0 var(--s3)'><a class='link-more' href='#not'>Nota geç</a></p>"
               if pdf.get("uygun") else "")                 # uzun PDF çerçevesinden sonra ikinci geçiş
    article = (f"<article class='paper' id='makale' aria-labelledby='h-erisim'><h2 id='h-erisim' class='sr-only'>Metne erişim</h2>"
               f"{access}{to_note}{abstract}{extract}<h2>Künye</h2>{facts}{hakem}{screening}{pager('alt')}</article>")
    body = back + f"<div class='study'>{article}{note_panel(run_id, r, note, text, error, saved, rev, qs)}</div>"
    desc = f"{esc(aday)}: {esc(_authors(r))} ({esc(r['yil'] or 't.y.')}). {esc(r['dergi'] or '')}"
    code = code or (200 if not error else (409 if "değişti" in error else 400))
    return code, layout(r["baslik"], body, "kaynaklar", desc, None, st, None)


def new_period_form(value: str = "", error: str = "") -> str:
    err = f"<span class='error' id='ad-err'>{esc(error)}</span>" if error else ""
    inv = " aria-invalid='true' aria-describedby='ad-err'" if error else ""
    return ("<details class='tech'" + (" open" if error else "") + "><summary>Yeni taslak dönem oluştur</summary>"
            f"<form class='stack' method='post' action='/donem/yeni'>{csrf_field()}"
            "<p class='small'>Boş bir taslak dönem açar. Konular elle eklenir; otomatik konu üretimi bağlı değil.</p>"
            f"<div class='field'><label for='ad'>Dönem adı</label><input type='text' id='ad' name='ad' maxlength='60' required "
            f"value='{esc(value)}'{inv}>{err}</div><div><button class='btn' type='submit'>Taslak dönemi oluştur</button></div></form></details>")


def _kuram_html(kuram) -> str:
    if not isinstance(kuram, dict):
        return ""
    ad = (kuram.get("ad") or "").strip()
    kaynaklar = kuram.get("temel_kaynaklar") if isinstance(kuram.get("temel_kaynaklar"), list) else []
    onerme = (kuram.get("temel_onerme") or "").strip()
    kullanim = (kuram.get("sentezde_kullanim") or "").strip()
    if not (ad or kaynaklar or onerme or kullanim):
        return ""
    parts = []
    if ad:
        parts.append(f"<dt>Kuram</dt><dd><strong>{esc(ad)}</strong></dd>")
    if onerme:
        parts.append(f"<dt>Temel önerme</dt><dd>{esc(onerme)}</dd>")
    if kullanim:
        parts.append(f"<dt>Sentezde kullanım</dt><dd>{esc(kullanim)}</dd>")
    if kaynaklar:
        parts.append(f"<dt>Temel kaynaklar</dt><dd>{_lst(kaynaklar)}</dd>")
    return f"<h3>Dayanak kuram</h3><dl class='facts'>{''.join(parts)}</dl>"


def _topic_form_payload(form: dict) -> dict:
    """Konu formundan planstore.validate_topic'in beklediği sözlüğü hazırlar (isteğe bağlı kuram dahil)."""
    payload = dict(form)
    k_raw = {
        "ad": form.get("kuram_ad", ""),
        "temel_kaynaklar": form.get("kuram_temel_kaynaklar", ""),
        "temel_onerme": form.get("kuram_temel_onerme", ""),
        "sentezde_kullanim": form.get("kuram_sentezde_kullanim", ""),
    }
    if any(str(v).strip() for v in k_raw.values()):
        payload["kuram"] = k_raw
    elif isinstance(form.get("kuram"), str):
        if form["kuram"].strip():
            payload["kuram"] = {"ad": form["kuram"]}
        else:
            payload.pop("kuram", None)
    elif "kuram" in payload and not isinstance(payload["kuram"], dict):
        payload.pop("kuram", None)
    return payload


def view_plan(st: Store, pid: str | None, flash: str | None = None) -> bytes:
    ps = st.planstore
    periods = ps.periods()
    desc = "Konu dönemleri. Gün sırası listedeki konumdur; konu kimliği sıradan ve tarihten bağımsızdır."
    if not periods:
        return layout("Konu planı", "<p class='empty'>Henüz dönem yok.</p>" + new_period_form(), "plan", desc, None, st, flash)
    cur = ps.current()
    period = next((d for d in periods if d["id"] == pid), None) or cur or periods[-1]
    tabs = "".join(f"<a href='/plan?donem={d['id']}'" + (" aria-current='page'" if d["id"] == period["id"] else "")
                   + f">{esc(d['ad'])}<span>{PERIOD_STATE_TR[d['durum']]}</span></a>" for d in periods)
    ks = period["konular"]
    editable = period["durum"] != "tamamlandi"
    status = [badge(PERIOD_STATE_TR[period["durum"]], "ok" if period["durum"] == "onaylandi" else ""), badge(f"{len(ks)} konu"),
              badge("Tarih atanmadı" if not period.get("baslangic_tarihi") else f"Başlangıç {period['baslangic_tarihi']}")]
    lits = {k.get("literatur_durumu") for k in ks}
    common = next(iter(lits)) if len(lits) == 1 else None
    common_html = (f"<div class='note'><p><strong>Tüm konular: {esc(common)}.</strong> Hiçbir konu için literatür taranmadı; "
                   "kaynak bulunduğu iddia edilmez.</p></div>") if common and "bekliyor" in common else ""
    waiting = [n for n, k in enumerate(ks) if k.get("durum") == "bekliyor"]
    rows = []
    for n, k in enumerate(ks):
        flags = []
        if k.get("durum") != "bekliyor":
            flags.append(badge(TOPIC_STATE_TR.get(k.get("durum"), k.get("durum")), "ok" if k.get("durum") == "tamamlandi" else ""))
        kuram = k.get("kuram") if isinstance(k.get("kuram"), dict) else None
        kuram_ad = (kuram.get("ad") or "").strip() if kuram else ""
        if kuram_ad:
            flags.append(badge(kuram_ad))
        if not common and k.get("literatur_durumu"):
            flags.append(badge(k["literatur_durumu"]))
        if k.get("gecmis"):
            flags.append(badge(f"{len(k['gecmis'])} düzenleme"))
        if k.get("kaynak") == "panel":
            flags.append(badge("Panelden eklendi"))
        prev = f"<dt>Değiştirdiği konu</dt><dd><code>{esc(k['onceki_id'])}</code></dd>" if k.get("onceki_id") else ""
        can_edit = editable and k.get("durum") == "bekliyor"
        actions = (f"<div class='actions'><a class='btn' href='/donem/{period['id']}/konu/{quote(k['id'])}/duzenle'>Konuyu düzenle</a></div>"
                   if can_edit else "")
        order = ""
        if can_edit:
            i = waiting.index(n)

            def mv(direction: str, label: str, sym: str, enabled: bool) -> str:
                return (f"<form method='post' action='/donem/{period['id']}/konu/{quote(k['id'])}/tasi'>{csrf_field()}"
                        f"<input type='hidden' name='rev' value='{period['revizyon']}'><input type='hidden' name='yon' value='{direction}'>"
                        f"<button class='btn icon' type='submit' aria-label='Gün {n + 1}, {esc(k['baslik'])}: {label}'"
                        + ("" if enabled else " disabled") + f"><span aria-hidden='true'>{sym}</span></button></form>")
            order = f"<div class='order'>{mv('yukari', 'yukarı taşı', '↑', i > 0)}{mv('asagi', 'aşağı taşı', '↓', i < len(waiting) - 1)}</div>"
        rows.append(
            f"<li><details class='topic' id='{esc(k['id'])}'><summary><span class='day'><small>Gün</small>{n + 1}</span>"
            f"<span><span class='title'>{esc(k['baslik'])}</span><span class='area'>{esc(k.get('alan'))}</span>"
            + (f"<span class='flags'>{''.join(flags)}</span>" if flags else "") + "<span class='chev'>Ayrıntılar</span></span></summary>"
            f"<div class='body'><h3>Araştırma sorusu</h3><p class='q'>{esc(k.get('arastirma_sorusu'))}</p>"
            f"<div class='scope'><div><h3>Dahil etme</h3>{_lst(k.get('dahil'))}</div><div><h3>Dışlama</h3>{_lst(k.get('haric'))}</div></div>"
            + (f"<h3>YBS açısından katkı</h3><p class='small'>{esc(k['ybs_katkisi'])}</p>" if k.get("ybs_katkisi") else "")
            + _kuram_html(kuram)
            + f"{actions}<details class='tech'><summary>Anahtar kelimeler ve kimlik</summary><dl class='facts'>"
            f"<dt>Türkçe</dt><dd>{esc(', '.join(k.get('anahtar_tr') or []))}</dd><dt>İngilizce</dt><dd>{esc(', '.join(k.get('anahtar_en') or []))}</dd>"
            f"<dt>Konu kimliği</dt><dd><code>{esc(k['id'])}</code></dd>{prev}<dt>Durum</dt><dd>{esc(TOPIC_STATE_TR.get(k.get('durum'), '—'))}</dd></dl>"
            f"</details></div></details>{order}</li>")
    lst = f"<ol class='topics'>{''.join(rows)}</ol>" if rows else "<p class='empty'>Bu dönemde henüz konu yok. Konu ekleyerek başlayın.</p>"
    top_actions = (f"<div class='actions' style='margin:0 0 var(--s4)'><a class='btn primary' href='/donem/{period['id']}/konu/yeni'>Konu ekle</a>"
                   "<span class='small muted'>Kaydetme araştırma başlatmaz.</span></div>") if editable else ""
    approve = ""
    if period["durum"] == "taslak" and ks:
        approve = (f"<details class='tech'><summary>Dönem onayı</summary><form class='stack' method='post' action='/donem/{period['id']}/onayla'>"
                   f"{csrf_field()}<input type='hidden' name='rev' value='{period['revizyon']}'>"
                   f"<p class='small'>Onay, dönemi araştırma kuyruğuna alınabilir olarak işaretler; panel doğrudan araştırma başlatmaz. "
                   f"{esc(_schedule_summary(st))} Başlamamış konular onaydan sonra da düzenlenebilir ve sıralanabilir.</p>"
                   "<label class='check'><input type='checkbox' name='onay' value='evet' required> Konuları inceledim; dönemi onaylıyorum.</label>"
                   "<div><button class='btn' type='submit'>Dönemi onayla</button></div></form></details>")
    kapanis = period.get("kapanis")
    kapanis_html = ""
    if isinstance(kapanis, dict) and (kapanis.get("not") or kapanis.get("zaman")):
        k_bits = [esc(kapanis["not"])] if kapanis.get("not") else []
        if kapanis.get("zaman"):
            k_bits.append(f"<span class='small muted'>({local_time(kapanis['zaman'])})</span>")
        kapanis_html = f"<dt>Kapanış notu</dt><dd>{' '.join(k_bits)}</dd>"
    elif isinstance(kapanis, str) and kapanis.strip():
        kapanis_html = f"<dt>Kapanış notu</dt><dd>{esc(kapanis.strip())}</dd>"
    tech = (f"<details class='tech'><summary>Dönem ayrıntıları</summary><dl class='facts'><dt>Kimlik</dt><dd><code>{period['id']}</code></dd>"
            f"<dt>Kaynak</dt><dd>{esc(period.get('kaynak'))}</dd><dt>Revizyon</dt><dd>{period.get('revizyon')}</dd>"
            f"<dt>Son güncelleme</dt><dd>{local_time(period.get('guncelleme'))}</dd>{kapanis_html}"
            f"<dt>Ana kaynak türü</dt><dd>{esc((period.get('ortak_olcutler') or {}).get('ana_kaynak_turu', '—'))}</dd>"
            f"<dt>Dosya</dt><dd><a href='/p/donemler/{period['id']}.json'>plans/donemler/{period['id']}.json</a></dd>"
            "<dt>İlk plan</dt><dd><a href='/p/plan_15gun.toml'>plan_15gun.toml (değiştirilmez)</a>, <a href='/p/surumler/'>önceki sürümler</a></dd></dl></details>")
    has_next = bool(ps.next_period_status().get("sonraki"))
    nxt = (f"<section class='section' aria-labelledby='h-sonraki'><div class='section-head'><h2 id='h-sonraki'>Sonraki dönem</h2></div>"
           f"{next_period_html(st)}{'' if has_next else new_period_form()}</section>")
    body = (f"<nav class='periods' aria-label='Dönemler'>{tabs}</nav>{common_html}{top_actions}"
            f"<section class='section' aria-label='{esc(period['ad'])} konuları'>{lst}</section>{approve}{tech}{nxt}")
    return layout("Konu planı", body, "plan", desc, status, st, flash)


def view_topic_form(st: Store, pid: str, tid: str | None, values: dict | None = None, errors: dict | None = None,
                    message: str | None = None) -> bytes:
    period = st.planstore.get(pid)
    k = next((x for x in period["konular"] if x["id"] == tid), None) if tid else None
    if tid and (k is None or k.get("durum") != "bekliyor"):
        return layout("Konu düzenlenemez", "<p>Yalnız başlamamış konular düzenlenebilir.</p><p><a href='/plan'>Konu planına dön</a></p>",
                      "plan", st=st)
    fields = ("baslik", "arastirma_sorusu", "alan", "anahtar_tr", "anahtar_en", "dahil", "haric", "ybs_katkisi")
    if values is not None:
        v = dict(values)
        kv = v.get("kuram")
        if isinstance(kv, dict):
            v.setdefault("kuram_ad", kv.get("ad", ""))
            v.setdefault("kuram_temel_kaynaklar", kv.get("temel_kaynaklar", ""))
            v.setdefault("kuram_temel_onerme", kv.get("temel_onerme", ""))
            v.setdefault("kuram_sentezde_kullanim", kv.get("sentezde_kullanim", ""))
        elif isinstance(kv, str):
            v.setdefault("kuram_ad", kv)
    elif k:
        v = {f: k.get(f) for f in fields}
        kv = k.get("kuram") if isinstance(k.get("kuram"), dict) else {}
        v["kuram_ad"] = kv.get("ad", "")
        v["kuram_temel_kaynaklar"] = kv.get("temel_kaynaklar", [])
        v["kuram_temel_onerme"] = kv.get("temel_onerme", "")
        v["kuram_sentezde_kullanim"] = kv.get("sentezde_kullanim", "")
    else:
        v = {}
    errors = errors or {}
    areas = st.profile_areas()
    if k and k.get("alan") and k["alan"] not in areas:
        areas = [k["alan"], *areas]

    def joined(x, sep):
        return sep.join(x) if isinstance(x, list) else (x or "")

    def aria(name, e, hint=True):
        ids = " ".join(x for x in ((f"{name}-hint" if hint else ""), (f"{name}-err" if e else "")) if x)
        return (" aria-invalid='true'" if e else "") + (f" aria-describedby='{ids}'" if ids else "")

    def field(name, label, hint, ctrl):
        e = errors.get(name)
        return (f"<div class='field'><label for='{name}'>{label}</label>" + (f"<span class='hint' id='{name}-hint'>{hint}</span>" if hint else "")
                + ctrl(name, e, bool(hint)) + (f"<span class='error' id='{name}-err'>{esc(e)}</span>" if e else "") + "</div>")

    def text(name, e, h, required=True):
        req = " required" if required else ""
        return f"<input type='text' id='{name}' name='{name}' maxlength='200'{req} value='{esc(v.get(name, ''))}'{aria(name, e, h)}>"

    def area(sep="\n", rows=3):
        return lambda name, e, h: f"<textarea id='{name}' name='{name}' rows='{rows}'{aria(name, e, h)}>{esc(joined(v.get(name), sep))}</textarea>"

    def select(name, e, h):
        opts = "".join(f"<option value='{esc(a)}'" + (" selected" if a == v.get("alan") else "") + f">{esc(a)}</option>" for a in areas)
        return f"<select id='{name}' name='{name}' required{aria(name, e, h)}><option value=''>Alan seçin</option>{opts}</select>"

    kuram_err = errors.get("kuram")
    kuram_err_html = f"<span class='error' id='kuram-err'>{esc(kuram_err)}</span>" if kuram_err else ""
    kuram_ad_aria = (" aria-invalid='true' aria-describedby='kuram_ad-hint kuram-err'"
                     if kuram_err else " aria-describedby='kuram_ad-hint'")
    kuram_fieldset = (
        "<fieldset class='group' id='kuram'><legend>Dayanak kuram (isteğe bağlı)</legend>"
        + (f"<div class='field'>{kuram_err_html}</div>" if kuram_err_html else "")
        + "<div class='field'><label for='kuram_ad'>Kuram adı</label>"
          "<span class='hint' id='kuram_ad-hint'>Kuram alanı doldurulursa 3–200 karakter olmalı; tümü boş bırakılırsa kuram eklenmez.</span>"
          f"<input type='text' id='kuram_ad' name='kuram_ad' maxlength='200' value='{esc(v.get('kuram_ad', ''))}'{kuram_ad_aria}></div>"
        + field("kuram_temel_kaynaklar", "Temel kaynaklar", "Her kaynak ayrı satıra; en çok 6 satır, her biri en fazla 400 karakter.", area("\n", 3))
        + field("kuram_temel_onerme", "Temel önerme", "En fazla 600 karakter.", area(rows=2))
        + field("kuram_sentezde_kullanim", "Sentezde kullanım", "En fazla 600 karakter.", area(rows=2))
        + "</fieldset>"
    )

    summary = ""
    if errors:
        items = "".join(f"<li><a href='#{f}'>{esc(m)}</a></li>" for f, m in errors.items())
        summary = (f"<div class='note err' role='alert' id='hata-ozeti'><p><strong>{esc(message or 'Form kaydedilmedi.')}</strong></p>"
                   f"<ul>{items}</ul></div>")
    elif message:
        summary = f"<div class='note err' role='alert'><p><strong>{esc(message)}</strong></p></div>"
    action = f"/donem/{pid}/konu/{quote(tid)}/duzenle" if tid else f"/donem/{pid}/konu/ekle"
    form = (f"{summary}<form class='stack' method='post' action='{action}' novalidate>{csrf_field()}"
            f"<input type='hidden' name='rev' value='{period['revizyon']}'>"
            + field("baslik", "Başlık", "", text)
            + field("arastirma_sorusu", "Araştırma sorusu", "Tek, sınırları belli bir soru; soru işaretiyle bitsin.", area(rows=3))
            + field("alan", "Araştırma alanı", "", select)
            + field("anahtar_tr", "Anahtar kelimeler (Türkçe)", "Virgül veya satır sonuyla ayırın; 1–12 öğe.", area(", ", 2))
            + field("anahtar_en", "Anahtar kelimeler (İngilizce)", "Virgül veya satır sonuyla ayırın; 1–12 öğe.", area(", ", 2))
            + field("dahil", "Dahil etme ölçütleri", "Her ölçüt ayrı satıra; 1–10 satır.", area("\n", 4))
            + field("haric", "Dışlama ölçütleri", "Her ölçüt ayrı satıra; 1–10 satır.", area("\n", 4))
            + field("ybs_katkisi", "YBS açısından katkı (isteğe bağlı)", "En fazla 600 karakter.", area(rows=3))
            + kuram_fieldset
            + "<p class='small muted'>Kaydetme araştırma başlatmaz. Konu kimliği kayıtta bir kez verilir ve değişmez.</p>"
            f"<div class='actions'><button class='btn primary' type='submit'>{'Değişiklikleri kaydet' if tid else 'Konuyu kaydet'}</button>"
            f"<a class='link-more' href='/plan?donem={pid}'>Vazgeç</a></div></form>")
    desc = esc(period["ad"]) + (f", konu kimliği <code>{esc(tid)}</code>" if tid else "")
    return layout("Konuyu düzenle" if tid else "Konu ekle", form, "plan", desc, None, st)


def _archive_snippet(st: Store, g: dict, q: str) -> str:
    """Arşiv aramasında rapor içeriğinde eşleşen bağlam parçasını <mark> ile vurgular."""
    if not q or len(q.strip()) < 2:
        return ""
    cur = g.get("guncel")
    if not cur or not cur.get("var"):
        return ""
    try:
        f = archive.resolve(st.work, st.reports, cur)
        txt = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    clean = re.sub(r"(?m)^#{1,6}\s+", "", txt)
    clean = re.sub(r"[*_`]+", "", clean)
    ql = q.strip().casefold()
    pos = clean.casefold().find(ql)
    if pos < 0:
        return ""
    start = max(0, pos - 90)
    end = min(len(clean), pos + len(q.strip()) + 130)
    raw_snip = " ".join(clean[start:end].split())
    escaped = esc(raw_snip)
    pat = re.compile(re.escape(esc(q.strip())), re.I)
    hi = pat.sub(lambda m: f"<mark>{m.group(0)}</mark>", escaped, count=3)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(clean) else ""
    return f"<p class='arch-snippet'>{prefix}{hi}{suffix}</p>"


def view_archive(st: Store, q: str = "", tur: str = "") -> bytes:
    groups = st.archive()
    snippets: dict[str, str] = {}
    if q.strip():
        base = archive.filtered(groups, "", tur)
        title_hits = {g["anahtar"] for g in archive.filtered(groups, q, tur)}
        shown = []
        for g in base:
            sn = _archive_snippet(st, g, q)
            if sn:
                snippets[g["anahtar"]] = sn
            if g["anahtar"] in title_hits or sn:
                shown.append(g)
    else:
        shown = archive.filtered(groups, q, tur)
    opts = "".join(f"<option value='{k}'" + (" selected" if k == tur else "") + f">{v}</option>" for k, v in archive.KINDS.items())
    filters = (f"<form class='filters' method='get' action='/arsiv' role='search' aria-label='Raporları filtrele'>"
               f"<div><label for='q'>Ara (başlık ve tam metin)</label><input type='text' id='q' name='q' value='{esc(q)}' maxlength='100' placeholder='Kavram, yöntem veya başlık'></div>"
               f"<div><label for='tur'>Tür</label><select id='tur' name='tur'><option value=''>Tümü</option>{opts}</select></div>"
               "<div><button class='btn' type='submit'>Filtrele</button></div>"
               + ("<div><a class='link-more' href='/arsiv'>Filtreyi temizle</a></div>" if q or tur else "") + "</form>")
    items = []
    for g in shown:
        cur = g.get("guncel")
        meta = [badge(archive.KINDS.get(g["tur"], g["tur"])), badge(g["tarih"])]
        if g.get("kosu_id"):
            meta.append(badge(f"Koşu {g['kosu_id']}"))
        if g.get("hata"):
            meta.append(badge("Kayıt hatası", "err"))
        vlist = []
        for v in g["surumler"]:
            read = f"/rapor/{quote(g['anahtar'])}?surum={quote(v['surum'])}"
            dl = f"/indir/{v['kaynak']}/{quote(v['yol'])}"
            tags = (badge("Güncel", "ok") if v is cur else "") + ("" if v.get("var") else badge("Dosya yok", "err"))
            vlist.append(f"<li><div><span class='v'>{esc(v['surum'])}</span> {tags}<span class='d'>{esc(v.get('durum', ''))}"
                         + (f". {esc(v['denetim'])}" if v.get("denetim") else "") + "</span></div><div class='actions' style='margin:0'>"
                         + (f"<a class='btn{' primary' if v is cur else ''}' href='{read}'>{esc(v['surum'])} sürümünü oku</a>"
                            f"<a class='link-more' href='{dl}'>Markdown indir</a>" if v.get("var") else "") + "</div></li>")
        items.append(f"<li><h2>{esc(g['baslik'])}</h2><div class='meta'>{''.join(meta)}</div>"
                     + snippets.get(g["anahtar"], "")
                     + (f"<p class='small'>{esc(g['aciklama'])}</p>" if g.get("aciklama") else "")
                     + (f"<p class='small muted'>{esc(g['denetim_ozeti'])}</p>" if g.get("denetim_ozeti") else "")
                     + (f"<p class='small'>{esc(g['hata'])}</p>" if g.get("hata") else "")
                     + f"<ul class='versions' aria-label='Sürümler'>{''.join(vlist)}</ul></li>")
    if not groups:
        lst = "<p class='empty'>Henüz rapor yok. Raporlar, koşu klasöründe sürüm kaydı veya reports/ altında yayın oluştuğunda listelenir.</p>"
    elif not shown:
        lst = "<p class='empty'>Filtreye uyan rapor yok.</p>"
    else:
        lst = f"<ol class='archive'>{''.join(items)}</ol>"
    counts = [badge(f"{len(groups)} araştırma")] + [badge(f"{v}: {sum(1 for g in groups if g['tur'] == k)}") for k, v in archive.KINDS.items()]
    body = filters + f"<p class='small muted' role='status'>{len(shown)} kayıt gösteriliyor.</p>" + lst
    return layout("Rapor arşivi", body, "arsiv", "Pilot, taslak ve tamamlanmış raporlar. Düzeltmeler aynı araştırmanın sürümleri "
                  "olarak listelenir; yeni sürüm eskisinin üzerine yazılmaz.", counts, st)


def view_reader(st: Store, key: str | None, surum: str | None, ozet_saved: bool = False,
                gorunum: str = "", kart: str = "", odak: bool = False,
                kart_gorunum: str = "", kart_no: int = 1, tur_bitti: bool = False,
                bolum: str = "") -> bytes:
    groups = st.archive()
    if not key:
        g0 = next((g for g in groups if g.get("guncel")), None)
        if not g0:
            return layout("Rapor okuyucu", "<p class='empty'>Okunacak rapor yok.</p>", "arsiv", "", None, st)
        key = g0["anahtar"]
    found = archive.find(st.work, st.reports, key, surum)
    if not found:
        return layout("Rapor okuyucu", "<p class='empty'>Bu kayıt veya sürüm bulunamadı.</p><p><a href='/arsiv'>Rapor arşivine dön</a></p>",
                      "arsiv", "", None, st)
    g, v = found
    f = archive.resolve(st.work, st.reports, v)
    runs = st.runs()
    run = _run_for_key(runs, key)
    ordered_runs = sorted(runs or (), key=lambda r: (r["run_date"], r["id"]))
    day_num = next((i for i, r in enumerate(ordered_runs, 1) if run and r["id"] == run["id"]), None)
    strip_html = _day_strip_html(st, runs, groups, run["id"] if run else None, "rapor") if runs else ""
    is_cur = v.get("surum") == (g.get("guncel") or {}).get("surum")
    status = [badge(archive.KINDS.get(g["tur"], g["tur"])), badge("Sürüm " + v["surum"]),
              badge("Güncel sürüm", "ok") if is_cur
              else badge("Taslak; güncel sürüm yayımlanmış rapordur", "warn") if (g.get("guncel") or {}).get("yayin") and not v.get("yayin")
              else badge("Eski sürüm", "warn")]
    stat_items = []
    if g.get("aciklama"):
        stat_items.append(f"<div><dt>Durum</dt><dd>{esc(g['aciklama'])}</dd></div>")
    if g.get("denetim_ozeti"):
        stat_items.append(f"<div><dt>Denetim</dt><dd>{esc(g['denetim_ozeti'])}</dd></div>")
    if v.get("denetim"):
        stat_items.append(f"<div><dt>Bu sürüm</dt><dd>{esc(v['denetim'])}</dd></div>")
    doc_status = f"<dl class='doc-status'>{''.join(stat_items)}</dl>" if stat_items else ""
    rel = [f"<a href='/w/{quote(f.parent.name)}/{quote(name)}'>{esc(name)}</a>" for name in (v.get("ilgili") or [])
           if v["kaynak"] == "w" and (f.parent / name).is_file()]
    ret_url = f"/rapor/{quote(key)}" + (f"?surum={quote(surum)}" if surum else "")
    studio_body = _studio_html(st, run, g, v, day_num, primary_download=False, primary_read=True, ozet_saved=ozet_saved,
                               return_to=ret_url, view_mode=gorunum, card_filter=kart, focus_mode=odak,
                               card_mode=kart_gorunum, card_idx=kart_no, drill_done=tur_bitti,
                               active_section=bolum)
    body = (strip_html + doc_status + studio_body
            + "<p class='small' style='margin-top:var(--s4)'><a class='link-more' href='/arsiv'>Arşive dön</a></p>"
            "<details class='tech'><summary>Dosya ayrıntıları</summary><dl class='facts'>"
            f"<dt>Kayıt</dt><dd><code>{esc(key)}</code></dd><dt>Dosya</dt><dd><code>{esc(v['yol'])}</code></dd>"
            + (f"<dt>Sürüm kaydı</dt><dd>{esc(g['teknik_not'])}</dd>" if g.get("teknik_not") else "")
            + f"<dt>Sürüm durumu</dt><dd>{esc(v.get('durum') or '—')}</dd>"
            f"<dt>Son değişiklik</dt><dd>{local_time(datetime.fromtimestamp(f.stat().st_mtime, timezone.utc))}</dd>"
            + (f"<dt>İlgili dosyalar</dt><dd>{', '.join(rel)}</dd>" if rel else "") + "</dl></details>")
    return layout("Rapor okuyucu", body, "arsiv", esc(g["baslik"]), status, st, focus=odak)


class Handler(BaseHTTPRequestHandler):
    reports: Path
    work: Path
    plans: Path
    db_path: Path
    raw: Path | None = None
    notes: Path | None = None
    port: int = 8765
    log_path: Path | None = None
    bind_host: str = "127.0.0.1"
    _head_only = False
    _headers_sent = False

    def _cookie_value(self, name: str) -> str:
        raw = self.headers.get("Cookie", "")
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return ""

    def _cookie_palette(self) -> str:
        v = self._cookie_value("ybs_tema")
        return v if v in PALETTE_IDS else "odak"

    def _cookie_text_size(self) -> str:
        v = self._cookie_value("ybs_yazi")
        return v if v in TEXT_SIZES else "normal"

    def _cookie_last_read(self) -> tuple[int, str] | None:
        v = self._cookie_value("ybs_son_okuma")
        if not v:
            return None
        rid_s, _, mode = v.partition(":")
        if rid_s.isdigit() and mode in VIEW_LABELS:
            return int(rid_s), mode
        return None

    def _cookie_comfort(self) -> dict:
        v = self._cookie_value("ybs_konfor")
        parts = v.split(":") if v else []
        font = parts[0] if len(parts) > 0 and parts[0] in FONT_MODES else "sans"
        meas = parts[1] if len(parts) > 1 and parts[1] in MEASURE_MODES else "standart"
        lh = parts[2] if len(parts) > 2 and parts[2] in LH_MODES else "rahat"
        return {"font": font, "measure": meas, "lh": lh}

    def _cookie_theme_mode(self) -> str:
        v = self._cookie_value("ybs_mod")
        return v if v in THEME_MODE_IDS else "sistem"

    def _cookie_last_section(self) -> tuple[int, str] | None:
        v = self._cookie_value("ybs_son_bolum")
        if not v:
            return None
        rid_s, _, sec = v.partition(":")
        if rid_s.isdigit() and re.fullmatch(r"[a-z0-9-]{1,80}", sec):
            return int(rid_s), sec
        return None

    def _cookie_banner_closed(self) -> bool:
        return self._cookie_value("ybs_band_kapali") == "1"

    @property
    def store(self) -> Store:
        return Store(self.reports, self.work, self.plans, self.db_path, self.raw, self.notes,
                     palette=self._cookie_palette(), req_path=self.path,
                     text_size=self._cookie_text_size(), last_read=self._cookie_last_read(),
                     comfort=self._cookie_comfort(), theme_mode=self._cookie_theme_mode(),
                     last_section=self._cookie_last_section(),
                     banner_closed=self._cookie_banner_closed())

    def _send(self, code: int, content: bytes, ctype: str = "text/html; charset=utf-8", extra: dict | None = None,
              csp: str | None = None) -> None:
        self._headers_sent = True
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Content-Security-Policy", csp or ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; "
                                                           "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-YBS-Panel", f"surum={PANEL_VERSION}; baslangic={STARTED.isoformat(timespec='seconds')}; pid={os.getpid()}")
        for k, v in (extra or {}).items():
            if isinstance(v, (list, tuple)):
                for item in v:
                    self.send_header(k, item)
            else:
                self.send_header(k, v)
        self.end_headers()
        if not self._head_only:
            self.wfile.write(content)

    @staticmethod
    def _safe_loc(geri: str) -> str:
        if (geri and geri.startswith("/") and not geri.startswith("//")
                and not geri.startswith("/\\") and "\r" not in geri and "\n" not in geri):
            return geri
        return "/"

    def _redirect(self, location: str) -> None:
        self._send(303, b"", extra={"Location": location})

    def _allowed_hosts(self) -> set[str]:
        hosts = {"127.0.0.1", "localhost", "[::1]"}
        b = self.bind_host or ""
        hosts.add(f"[{b}]" if ":" in b else b)
        return {f"{h}:{self.port}" for h in hosts if h}

    def _log_error(self, where: str) -> bool:
        """Beklenmeyen hatayı panel günlüğüne yazar (günlük yolu yoksa stderr). Dosyaya yazıldıysa True."""
        line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {where} {self.path}\n{traceback.format_exc()}\n"
        try:
            if self.log_path:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                with self.log_path.open("a", encoding="utf-8") as fh:
                    fh.write(line)
                return True
            sys.stderr.write(line)
        except (OSError, ValueError):
            pass
        return False

    def _guarded(self, fn, where: str) -> None:
        """İşleyiciyi çalıştırır; beklenmeyen hatada günlüğe yazar ve (başlık gitmediyse) 500 sayfası döner."""
        try:
            fn()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            logged = self._log_error(where)
            if not self._headers_sent:
                try:
                    effect = ("Bu bir okuma isteğiydi; kayıtlı veriler değiştirilmedi." if where == "GET" else
                              "İşlemin kaydedilip kaydedilmediği doğrulanamadı; ilgili sayfayı yenileyip kontrol edin.")
                    trace = (f"Ayrıntı panel günlüğüne yazıldı (<code>{esc(self.log_path.name)}</code>)." if logged
                             else "Ayrıntı günlük dosyasına yazılamadı.")
                    body = ("<div class='note err' role='alert'><p><strong>Beklenmeyen bir hata oluştu.</strong> "
                            f"{effect} {trace}</p></div><p><a href='/'>Ana ekrana dön</a></p>")
                    self._send(500, layout("Hata", body))
                except Exception:
                    pass

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self._allowed_hosts()

    def do_GET(self) -> None:  # noqa: N802
        # DNS yeniden bağlama: yalnız yerel panel adresiyle gelen okuma isteklerine yanıt ver.
        if not self._host_ok():
            return self._send(421, "Host başlığı yerel panel adresi değil.".encode("utf-8"), "text/plain; charset=utf-8")
        self._guarded(self._do_get, "GET")

    def do_HEAD(self) -> None:  # noqa: N802
        self._head_only = True
        self.do_GET()

    def do_POST(self) -> None:  # noqa: N802
        self._guarded(self._do_post, "POST")

    def _do_get(self) -> None:
        u = urlparse(self.path)
        path, qs = unquote(u.path), parse_qs(u.query)

        def one(k: str) -> str:
            return (qs.get(k) or [""])[0][:200]
        flash = one("mesaj") or None
        st = self.store
        st.planstore.ensure_initial()
        try:
            if path == "/":
                graw = one("gun")
                gun_id = int(graw) if graw.isdigit() else None
                gor = one("gorunum") if one("gorunum") in VIEW_LABELS else ""
                kno = one("kart_no")
                bolum_raw = one("bolum")
                bolum = bolum_raw if re.fullmatch(r"[a-z0-9-]{1,80}", bolum_raw) else ""
                cookies: list[str] = []
                cookie_rid = None
                if gun_id is not None:
                    tr = st.run(gun_id)
                    if tr and _published_for_run(tr, st.archive()):
                        cookie_rid = gun_id
                elif gor or bolum:
                    runs_all = sorted(st.runs() or (), key=lambda r: (r["run_date"], r["id"]))
                    arch_all = st.archive()
                    for r in reversed(runs_all):
                        if _published_for_run(r, arch_all):
                            cookie_rid = r["id"]
                            break
                if cookie_rid is not None:
                    cookies.append(f"ybs_son_okuma={cookie_rid}:{gor}; Path=/; SameSite=Lax; HttpOnly; Max-Age=2592000")
                    if bolum:
                        cookies.append(f"ybs_son_bolum={cookie_rid}:{bolum}; Path=/; SameSite=Lax; HttpOnly; Max-Age=2592000")
                extra = {"Set-Cookie": cookies if len(cookies) > 1 else cookies[0]} if cookies else None
                return self._send(200, view_today(st, flash=flash, gun=gun_id, ozet_saved=one("ozet") == "kaydedildi",
                                                  gorunum=gor, kart=one("kart"), odak=one("odak") == "1",
                                                  kart_gorunum=one("kart_gorunum"),
                                                  kart_no=int(kno) if kno.isdigit() else 1,
                                                  tur_bitti=one("tur_bitti") == "1",
                                                  bolum=bolum), extra=extra)
            if path == "/band-kapat":
                loc = self._safe_loc(one("geri"))
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": "ybs_band_kapali=1; Path=/; SameSite=Lax; HttpOnly; Max-Age=86400",
                })
            if path == "/tema":
                pal = one("palet") if one("palet") in PALETTE_IDS else "odak"
                loc = self._safe_loc(one("geri"))
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": f"ybs_tema={pal}; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                })
            if path == "/mod":
                tm = one("mod") if one("mod") in THEME_MODE_IDS else "sistem"
                loc = self._safe_loc(one("geri"))
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": f"ybs_mod={tm}; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                })
            if path == "/yazi":
                sz = one("boyut") if one("boyut") in TEXT_SIZES else "normal"
                loc = self._safe_loc(one("geri"))
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": f"ybs_yazi={sz}; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                })
            if path == "/konfor":
                loc = self._safe_loc(one("geri"))
                if one("sifirla") == "1":
                    return self._send(303, b"", extra={
                        "Location": loc,
                        "Set-Cookie": [
                            "ybs_konfor=sans:standart:rahat; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                            "ybs_yazi=normal; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                        ],
                    })
                cur = dict(st.comfort)
                if one("font") in FONT_MODES:
                    cur["font"] = one("font")
                if one("genislik") in MEASURE_MODES:
                    cur["measure"] = one("genislik")
                if one("aralik") in LH_MODES:
                    cur["lh"] = one("aralik")
                val = f"{cur['font']}:{cur['measure']}:{cur['lh']}"
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": f"ybs_konfor={val}; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                })
            m = re.fullmatch(r"/kartlar/indir/(\d{1,6})", path)
            if m:
                run_id = int(m.group(1))
                run = st.run(run_id)
                pub = _published_for_run(run, st.archive()) if run else None
                if not run or not pub:
                    return self._send(404, layout("Bulunamadı", "<p class='empty'>Bu koşuya ait yayımlanmış rapor yok.</p>", "home", st=st))
                f = archive.resolve(st.work, st.reports, pub[1])
                d = st.run_dir(run)
                recs = srcmod.load(d, st.raw, check_pdf=False)["kayitlar"] if d else []
                tsv = study.export_cards_tsv(f.read_text(encoding="utf-8", errors="replace"), recs, run_id).encode("utf-8")
                return self._send(200, tsv, "text/tab-separated-values; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="ybs-kartlar-kosu-{run_id}.tsv"'})
            if path in ("/bugun", "/bugun/"):                 # eski bağlantı: tek günlük görünüme
                return self._redirect("/")
            if path in ("/defter", "/defter/"):
                return self._send(200, view_notebook(st, one("f")))
            if path == "/defter/indir":
                md_bytes = _notebook_markdown(st).encode("utf-8")
                return self._send(200, md_bytes, "text/markdown; charset=utf-8",
                                  {"Content-Disposition": 'attachment; filename="ybs-calisma-defterim.md"'})
            if path in ("/kaynaklar", "/kaynaklar/"):
                return self._sources_index(st)
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/?", path)
            if m:
                return self._send(*view_sources(st, int(m.group(1)), list_state(one)))
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})", path)
            if m:
                code, page = view_source(st, int(m.group(1)), m.group(2), saved=one("not") == "kaydedildi",
                                         state=list_state(one))
                return self._send(code, page, csp=READER_CSP)
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/pdf", path)
            if m:
                return self._pdf(st, int(m.group(1)), m.group(2), one("indir") == "1")
            if path in ("/plan", "/plan/"):
                return self._send(200, view_plan(st, one("donem") or None, flash))
            if path in ("/arsiv", "/arsiv/"):
                return self._send(200, view_archive(st, one("q"), one("tur") if one("tur") in archive.KINDS else ""))
            if path == "/rapor" or path.startswith("/rapor/"):
                key = path[len("/rapor/"):].strip("/") if path.startswith("/rapor/") else ""
                kno = one("kart_no")
                gor = one("gorunum") if one("gorunum") in VIEW_LABELS else ""
                bolum_raw = one("bolum")
                bolum = bolum_raw if re.fullmatch(r"[a-z0-9-]{1,80}", bolum_raw) else ""
                cookies_r: list[str] = []
                code = 200
                if key:
                    if not archive.find(st.work, st.reports, key, one("surum") or None):
                        code = 404
                    rr = _run_for_key(st.runs(), key) if code == 200 else None
                    if rr:
                        cookies_r.append(f"ybs_son_okuma={rr['id']}:{gor}; Path=/; SameSite=Lax; HttpOnly; Max-Age=2592000")
                        if bolum:
                            cookies_r.append(f"ybs_son_bolum={rr['id']}:{bolum}; Path=/; SameSite=Lax; HttpOnly; Max-Age=2592000")
                extra = {"Set-Cookie": cookies_r if len(cookies_r) > 1 else cookies_r[0]} if cookies_r else None
                return self._send(code, view_reader(st, key or None, one("surum") or None, ozet_saved=one("ozet") == "kaydedildi",
                                                   gorunum=gor, kart=one("kart"), odak=one("odak") == "1",
                                                   kart_gorunum=one("kart_gorunum"),
                                                   kart_no=int(kno) if kno.isdigit() else 1,
                                                   tur_bitti=one("tur_bitti") == "1",
                                                   bolum=bolum), extra=extra)
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/yeni", path)
            if m:
                return self._send(200, view_topic_form(st, m.group(1), None))
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/duzenle", path)
            if m:
                return self._send(200, view_topic_form(st, m.group(1), m.group(2)))
        except StoreError as exc:
            return self._send(404, layout("Bulunamadı", f"<p>{esc(exc)}</p><p><a href='/plan'>Konu planına dön</a></p>", st=st))
        if path.startswith("/indir/"):
            return self._download(path[len("/indir/"):])
        for prefix, base in (("/r/", self.reports), ("/w/", self.work), ("/p/", self.plans)):
            if path.startswith(prefix):
                return self._browse(prefix, base, path[len(prefix):])
        self._send(404, layout("Bulunamadı", "<p>Bu adreste sayfa yok. <a href='/'>Ana ekrana dönün.</a></p>", st=st))

    def _check_post(self) -> tuple[dict | None, str | None]:
        """Yerel istek denetimleri. Yalnız CSRF belirteci geçersizse form yine döner (hata ile): çağıran hiçbir şey yazmaz,
        yalnız kullanıcının metnini korumak için kullanabilir."""
        if self.headers.get("Host", "") not in self._allowed_hosts():
            return None, "Host başlığı yerel panel adresi değil."
        allowed_origins = {f"http://{h}" for h in self._allowed_hosts()}
        origin = self.headers.get("Origin")
        if origin:
            if origin not in allowed_origins:
                return None, "İstek başka bir kökenden geldi."
        else:
            ref = self.headers.get("Referer", "")
            if not any(ref.startswith(o + "/") for o in allowed_origins):
                return None, "İsteğin kökeni doğrulanamadı (Origin ve Referer yok)."
        if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/x-www-form-urlencoded":
            return None, "Desteklenmeyen form biçimi."
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "Geçersiz istek boyutu."
        if n < 0 or n > MAX_BODY:
            return None, "Form çok büyük."
        raw = self.rfile.read(n).decode("utf-8", errors="replace")
        form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
        if not hmac.compare_digest(form.get("csrf", ""), csrf_token()):
            return form, CSRF_ERROR
        return form, None

    def _sources_index(self, st: Store) -> None:
        runs = st.runs()
        if runs:
            sel = st.selection(today_ist())
            today_r = _today_run(runs, sel if sel and "hata" not in sel else None, today_ist())
            run = (today_r if today_r and not _is_cancelled_run(today_r)
                   else next((r for r in runs if not _is_cancelled_run(r)), runs[0]))
            return self._redirect(f"/kaynaklar/{run['id']}")
        msg = ("Koşu kayıtları okunamadı, veritabanı yok veya açılamadı." if runs is None
               else "Henüz kayıtlı koşu yok. Kaynak listesi bir koşu tarandıktan sonra burada görünür.")
        return self._send(200, layout("Kaynaklar", f"<p class='empty'>{msg}</p>", "kaynaklar", st=st))

    def _pdf(self, st: Store, run_id: int, aday: str, download: bool) -> None:
        """Yalnız sources.pdf_status ile doğrulanmış tek PDF; yol URL'den değil kaynak kaydından gelir."""
        run, d = _run_or_404(st, run_id)
        rec = next((r for r in srcmod.load(d, st.raw)["kayitlar"] if r["aday_no"] == aday), None) if d else None
        pdf = (rec or {}).get("pdf") or {}
        if not pdf.get("uygun") or not pdf.get("yol"):
            reason = pdf.get("neden") or "Bu koşuda bu aday yok."
            return self._send(404, layout("PDF açılamıyor", f"<div class='note err' role='alert'><p><strong>PDF açılamıyor.</strong> "
                                                            f"{esc(reason)}</p></div><p><a href='/kaynaklar/{run_id}/{esc(aday)}'>"
                                                            "Makale sayfasına dön</a></p>", "kaynaklar", st=st))
        data = pdf["yol"].read_bytes()
        doi = re.sub(r"[^A-Za-z0-9._-]+", "_", rec.get("doi") or "")[:60]
        name = f"kosu{run_id}_{aday}" + (f"_{doi}" if doi else "") + ".pdf"
        disp = ("attachment" if download else "inline") + f"; filename=\"{name}\""
        self._send(200, data, "application/pdf", {"Content-Disposition": disp, "X-Frame-Options": "SAMEORIGIN"},
                   csp="default-src 'none'; frame-ancestors 'self'")

    def _list_state(self) -> dict:
        """POST adresindeki liste durumu (geri dönüş ve önceki/sonraki aynı filtrede kalsın)."""
        q = parse_qs(urlparse(self.path).query)
        return list_state(lambda k: (q.get(k) or [""])[0][:200])

    def _post_note(self, st: Store, run_id: int, aday: str, form: dict) -> None:
        run, d = _run_or_404(st, run_id)
        rec = next((r for r in srcmod.load(d, st.raw, check_pdf=False)["kayitlar"] if r["aday_no"] == aday), None) if d else None
        if not run or not rec:
            return self._send(404, layout("Kaynak bulunamadı", "<p class='empty'>Bu koşuda bu aday kimliği yok; not kaydedilmedi.</p>",
                                          "kaynaklar", st=st))
        text = form.get("metin", "")
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        try:
            st.notes.save(run_id, aday, text, rev, rec["baslik"])
        except (NoteError, OSError) as exc:
            msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
            code, page = view_source(st, run_id, aday, text=text, error=msg, rev=rev, state=self._list_state())
            return self._send(code if isinstance(exc, NoteError) else 500, page, csp=READER_CSP)
        return self._redirect(f"/kaynaklar/{run_id}/{aday}{list_qs(self._list_state(), **{'not': 'kaydedildi'})}#not")

    def _note_csrf_recovery(self, st: Store, run_id: int, aday: str, form: dict) -> None:
        """Eskimiş belirteçli not formu: hiçbir dosyaya yazmadan aynı makale sayfasını 403 ile, gönderilen metin, gönderilen
        revizyon ve yeni belirteçle yeniden çizer. Yeniden gönderim normal doğrulama ve revizyon kontrolünden geçer."""
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        code, page = view_source(st, run_id, aday, text=form.get("metin", ""), rev=rev, code=403, state=self._list_state(),
                                 error="Form belirteci eskimiş (panel yeniden başlatılmış olabilir); hiçbir şey kaydedilmedi. "
                                       "Kaydetmek için Notu kaydet düğmesine yeniden basın.")
        return self._send(code, page, csp=READER_CSP)

    def _ozet_recovery(self, st: Store, run_id: int, form: dict, error: str, code: int) -> None:
        """Eskimiş belirteç veya kayıt hatasında kullanıcının özet metnini koruyarak yeniden gönderim formu sunar."""
        text = form.get("metin", "")
        geri = self._safe_loc(form.get("geri", "/"))
        try:
            rev = int(form.get("rev", "0"))
        except ValueError:
            rev = 0
        body = (
            f"<div class='note err' role='alert'><p><strong>{esc(error)}</strong></p></div>"
            f"<form method='post' action='/ozet/{run_id}' class='card'>"
            f"{csrf_field()}"
            f"<input type='hidden' name='rev' value='{rev}'>"
            f"<input type='hidden' name='geri' value='{esc(geri)}'>"
            "<label for='ozet-kurtar'>Kendi sözlerimle özet</label>"
            f"<textarea id='ozet-kurtar' name='metin' rows='8' maxlength='{MAX_NOTE}'>{esc(text)}</textarea>"
            "<div class='actions' style='margin-top:var(--s3)'>"
            "<button class='btn primary' type='submit'>Özeti kaydet</button>"
            f"<a class='btn' href='{esc(geri)}'>Geri dön</a></div></form>"
        )
        return self._send(code, layout("Özet kaydedilmedi", body, "home", st=st))

    def _do_post(self) -> None:
        path = unquote(urlparse(self.path).path)
        form, err = self._check_post()
        st = self.store
        m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/not", path)
        if m and err == CSRF_ERROR and form is not None:
            return self._note_csrf_recovery(st, int(m.group(1)), m.group(2), form)
        m = re.fullmatch(r"/ozet/(\d{1,6})", path)
        if m and err == CSRF_ERROR and form is not None:
            return self._ozet_recovery(
                st, int(m.group(1)), form,
                "Form belirteci eskimiş (panel yeniden başlatılmış olabilir); özetiniz kaydedilmedi. "
                "Kaydetmek için Özeti kaydet düğmesine yeniden basın.",
                403,
            )
        if err:
            back_href, back_lbl = ("/plan", "Konu planına dön") if path.startswith("/donem/") else ("/", "Ana ekrana dön")
            return self._send(403, layout("İstek reddedildi", f"<div class='note err' role='alert'><p><strong>{esc(err)}</strong></p></div>"
                                                              f"<p><a href='{back_href}'>{back_lbl}</a></p>", st=st))
        m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/not", path)
        if m:
            return self._post_note(st, int(m.group(1)), m.group(2), form)
        m = re.fullmatch(r"/ozet/(\d{1,6})", path)
        if m:
            run_id = int(m.group(1))
            run = st.run(run_id)
            if not run:
                return self._send(404, layout("Koşu bulunamadı", "<p class='empty'>Bu koşu bulunamadı; özet kaydedilmedi.</p>", "home", st=st))
            text = form.get("metin", "")
            try:
                rev = int(form.get("rev", "-1"))
            except ValueError:
                rev = -1
            try:
                st.notes.save(run_id, "OZET", text, rev, run["title"])
            except (NoteError, OSError) as exc:
                msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
                code = 409 if "değişti" in msg else (400 if isinstance(exc, NoteError) else 500)
                return self._ozet_recovery(st, run_id, form, msg, code)
            loc = self._safe_loc(form.get("geri", "/"))
            sep = "&" if "?" in loc else "?"
            return self._redirect(f"{loc}{sep}ozet=kaydedildi#feynman-ozet")
        m = re.fullmatch(r"/durum/(\d{1,6})", path)
        if m:
            run_id = int(m.group(1))
            run = st.run(run_id)
            if not run:
                return self._send(404, layout("Koşu bulunamadı", "<p class='empty'>Bu koşu bulunamadı.</p>", "home", st=st))
            durum = form.get("durum", "")
            if durum not in ("", "okudum", "tekrar"):
                return self._send(400, layout("Geçersiz durum", "<p class='empty'>Geçersiz öğrenme durumu.</p>", "home", st=st))
            try:
                rev = int(form.get("rev", "-1"))
            except ValueError:
                rev = -1
            try:
                st.notes.save(run_id, "DURUM", durum, rev, run["title"])
            except (NoteError, OSError) as exc:
                msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
                code = 409 if "değişti" in msg else (400 if isinstance(exc, NoteError) else 500)
                return self._send(code, layout("Durum kaydedilemedi", f"<div class='note err' role='alert'><p><strong>{esc(msg)}</strong></p></div>"
                                                                      "<p><a href='/'>Bugüne dön</a></p>", "home", st=st))
            loc = self._safe_loc(form.get("geri", "/"))
            return self._redirect(loc)
        m = re.fullmatch(r"/kart-puan/(\d{1,6})", path)
        if m:
            run_id = int(m.group(1))
            run = st.run(run_id)
            if not run:
                return self._send(404, layout("Koşu bulunamadı", "<p class='empty'>Bu koşu bulunamadı.</p>", "home", st=st))
            puan = form.get("puan", "")
            kart_key = form.get("kart_key", "")
            if puan not in GRADES:
                return self._send(400, layout("Geçersiz puan", "<p class='empty'>Geçersiz kart değerlendirmesi.</p>", "home", st=st))
            try:
                st.notes.rate_card(run_id, kart_key, puan, today_ist().isoformat())
            except (NoteError, OSError) as exc:
                msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
                code = 409 if "değişti" in msg else (400 if isinstance(exc, NoteError) else 500)
                return self._send(code, layout("Değerlendirme kaydedilemedi",
                                               f"<div class='note err' role='alert'><p><strong>{esc(msg)}</strong></p></div>"
                                               "<p><a href='/'>Bugüne dön</a></p>", "home", st=st))
            loc = self._safe_loc(form.get("geri", "/"))
            return self._redirect(loc)
        areas = st.profile_areas()
        ps = st.planstore
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        try:
            if path == "/donem/yeni":
                d = ps.create_period(form.get("ad", ""))
                return self._redirect(f"/plan?donem={d['id']}&mesaj=donem")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/ekle", path)
            if m:
                payload = _topic_form_payload(form)
                try:
                    k = ps.add_topic(m.group(1), payload, areas, rev)
                except StoreError as exc:
                    if not exc.fields:
                        raise
                    return self._send(400, view_topic_form(st, m.group(1), None, payload, exc.fields, str(exc)))
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=eklendi#{quote(k['id'])}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/duzenle", path)
            if m:
                payload = _topic_form_payload(form)
                try:
                    ps.update_topic(m.group(1), m.group(2), payload, areas, rev)
                except StoreError as exc:
                    return self._send(400, view_topic_form(st, m.group(1), m.group(2), payload, exc.fields, str(exc)))
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=guncellendi#{quote(m.group(2))}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/tasi", path)
            if m:
                ps.move_topic(m.group(1), m.group(2), form.get("yon", ""), rev)
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=tasindi#{quote(m.group(2))}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/onayla", path)
            if m:
                ps.approve(m.group(1), rev, form.get("onay") == "evet")
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=onay")
        except StoreError as exc:
            if path == "/donem/yeni" and exc.fields:
                return self._send(400, layout("Konu planı", new_period_form(form.get("ad", ""), exc.fields.get("ad", "")),
                                              "plan", "", None, st))
            return self._send(409 if "değişti" in str(exc) else 400,
                              layout("Kaydedilmedi", f"<div class='note err' role='alert'><p><strong>{esc(exc)}</strong></p></div>"
                                                     "<p><a href='/plan'>Konu planına dön</a></p>", "plan", st=st))
        self._send(404, layout("Bulunamadı", "<p>Bu adreste işlem yok.</p>", st=st))

    def _download(self, rel: str) -> None:
        kind, _, rest = rel.partition("/")
        if kind == "r":
            base, rel = self.reports, rest
        elif kind == "w":
            base, rel = self.work, rest
        else:
            base = self.work  # eski biçim: /indir/<koşu>/<dosya>
        target = (base / rel).resolve()
        if not target.is_relative_to(base.resolve()) or target.suffix != ".md" or not target.is_file():
            return self._send(404, layout("Bulunamadı", "<p>İndirilecek dosya yok.</p>", st=self.store))
        self._send(200, target.read_bytes(), "text/markdown; charset=utf-8",
                   {"Content-Disposition": f"attachment; filename=\"{target.name}\""})

    def _browse(self, prefix: str, base: Path, rel: str) -> None:
        target = (base / rel).resolve()
        st = self.store
        if not target.is_relative_to(base.resolve()):
            return self._send(403, layout("Erişim yok", "<p>Bu yol panel klasörlerinin dışında.</p>", st=st))
        active = {"/w/": "files"}.get(prefix, "")
        if target.is_dir():
            up_li = ""
            if target != base.resolve():
                parent_rel = target.parent.relative_to(base.resolve()).as_posix()
                up_href = prefix if parent_rel == "." else f"{prefix}{quote(parent_rel)}"
                up_li = f"<li><a href='{up_href}'><span class='f-ico' aria-hidden='true'>↑</span><span>Üst klasör</span></a></li>"
            rows = []
            for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.casefold())):
                if not (p.is_dir() or p.suffix in TEXT_SUFFIXES) or p.name.startswith("."):
                    continue
                ico = "▸" if p.is_dir() else "▪"
                meta = "Klasör" if p.is_dir() else f"{max(1, p.stat().st_size // 1024)} KB"
                rows.append(
                    f"<li><a href='{prefix}{quote(p.relative_to(base).as_posix())}'>"
                    f"<span class='f-ico' aria-hidden='true'>{ico}</span>"
                    f"<span>{esc(p.name)}{'/' if p.is_dir() else ''}</span>"
                    f"<span class='f-meta'>{meta}</span></a></li>"
                )
            items = up_li + "".join(rows)
            return self._send(200, layout(target.name, f"<ul class='files'>{items or '<li class=empty>Klasör boş.</li>'}</ul>",
                                          active, f"Klasör: <code>{esc(prefix)}{esc(rel)}</code>", None, st))
        if target.is_file() and target.suffix in TEXT_SUFFIXES:
            text = target.read_text(encoding="utf-8", errors="replace")
            body = (f"<article class='doc'>{render_markdown(text)[0]}</article>" if target.suffix == ".md"
                    else f"<pre>{esc(text)}</pre>")
            return self._send(200, layout(target.name, body, active, f"Dosya: <code>{esc(prefix)}{esc(rel)}</code>", None, st))
        self._send(404, layout("Bulunamadı", "<p>Bu adreste dosya yok.</p>", st=st))

    def log_message(self, fmt, *args):  # sessiz
        pass


class ExclusiveServer(ThreadingHTTPServer):
    """Port paylaşımını kapatır (Windows'ta SO_REUSEADDR ikinci sürecin aynı porta bağlanmasına izin verir)."""
    allow_reuse_address = False

    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    root = _root()
    cfg = _settings(root)
    panel = cfg.get("panel", {})
    paths = cfg.get("paths", {})
    ap = argparse.ArgumentParser(prog="ybs-panel")
    ap.add_argument("--host", default=panel.get("host", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("YBS_PANEL_PORT") or panel.get("port", 8765)))
    args = ap.parse_args(argv)
    if not is_loopback(args.host):
        print(f"Panel yalnız yerel arayüzde çalışır (127.0.0.1, ::1, localhost). İstenen: {args.host}")
        return 2
    Handler.reports = root / paths.get("reports", "reports")
    Handler.work = root / paths.get("work", "work")
    Handler.plans = root / paths.get("plans", "plans")
    Handler.db_path = root / paths.get("state_db", "state/ybs.sqlite3")
    Handler.raw = root / paths.get("raw", "raw")
    Handler.notes = root / panel.get("notes", "panel_notlari")
    log_dir = root / paths.get("logs", "logs")
    protected = [Handler.raw, Handler.reports, Handler.work, Handler.plans, root / paths.get("wiki", "wiki"), Handler.db_path.parent]
    if any(Handler.notes.resolve().is_relative_to(p.resolve()) or p.resolve().is_relative_to(Handler.notes.resolve())
           for p in protected):
        print(f"Not klasörü araştırma klasörleriyle çakışıyor: {Handler.notes}. [panel] notes ayarını değiştirin.")
        return 2
    if any(log_dir.resolve().is_relative_to(p.resolve()) or p.resolve().is_relative_to(log_dir.resolve())
           for p in protected + [Handler.notes]):
        print(f"Günlük klasörü korunan klasörlerle çakışıyor: {log_dir}. [paths] logs ayarını değiştirin.")
        return 2
    Handler.log_path = log_dir / "panel.log"
    Handler.bind_host = args.host
    Handler.port = args.port
    try:
        srv = ExclusiveServer((args.host, args.port), Handler)
    except OSError as exc:
        print(f"Port {args.port} kullanımda ({exc}). Muhtemelen başka bir panel açık: onu kapatın veya --port ile başka port seçin.")
        return 1
    created = PlanStore(Handler.plans).ensure_initial()
    if created:
        print(f"İlk dönem oluşturuldu: plans/donemler/{created['id']}.json (kaynak: plan_15gun.toml, değiştirilmedi)")
    print(f"Panel sürümü {PANEL_VERSION}: http://{args.host}:{args.port}  (proje: {root}; Ctrl+C ile durdur)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
