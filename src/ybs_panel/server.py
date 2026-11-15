"""Salt okunur yerel panel (yalnız standart kütüphane).

- reports/ altındaki tarihli klasörleri ve Markdown dosyalarını listeler/gösterir.
- SQLite'ı mode=ro ile açar; hiçbir şey yazmaz, motoru import etmez.
- Varsayılan olarak yalnız 127.0.0.1'e bağlanır. VPS'de bir ters vekil + kimlik doğrulama arkasında çalıştırın.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import sqlite3
import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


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


def _inline(text: str) -> str:
    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    # yalnız http(s) bağlantıları; kaynak verisi güvenilmez kabul edilir (kaçışlı)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"<a href='\2' rel='noopener noreferrer'>\1</a>", t)


def _md_table_html(md: str) -> str:
    """Çok küçük Markdown görüntüleyici: başlık, liste, tablo. Her metin HTML-kaçışlıdır."""
    out, table = [], []

    def flush():
        if table:
            rows = [r for r in table if not re.fullmatch(r"\|?[\s:|-]+\|?", r)]
            cells = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]
                     for r in rows]
            head, *body = cells
            out.append("<table><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</table>")
            table.clear()
    for line in md.splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        flush()
        m = re.match(r"(#{1,4})\s+(.*)", line)
        if m:
            n = len(m.group(1)) + 1
            out.append(f"<h{n}>{_inline(m.group(2))}</h{n}>")
        elif line.startswith("- "):
            out.append(f"<li>{_inline(line[2:])}</li>")
        elif line.strip():
            out.append(f"<p>{_inline(line)}</p>")
    flush()
    return "\n".join(out)


def _page(title: str, body: str) -> bytes:
    return (
        "<!doctype html><html lang='tr'><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.5}"
        "pre{white-space:pre-wrap;background:#f6f6f6;padding:1rem;border-radius:6px}"
        "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.3rem .6rem;text-align:left}</style>"
        f"<p><a href='/'>Panel</a></p><h1>{html.escape(title)}</h1>{body}</html>"
    ).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    reports: Path
    work: Path
    db_path: Path

    def _send(self, code: int, content: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path == "/":
            return self._send(200, self._index())
        for prefix, base in (("/r/", self.reports), ("/w/", self.work)):
            if path.startswith(prefix):
                return self._browse(prefix, base, path[len(prefix):])
        self._send(404, _page("Bulunamadı", "<p>Sayfa yok.</p>"))

    def _browse(self, prefix: str, base: Path, rel: str) -> None:
        target = (base / rel).resolve()
        if not target.is_relative_to(base.resolve()):
            return self._send(403, _page("Yasak", "<p>Geçersiz yol.</p>"))
        if target.is_dir():
            items = "".join(
                f"<li><a href='{prefix}{html.escape(p.relative_to(base).as_posix())}'>{html.escape(p.name)}</a></li>"
                for p in sorted(target.iterdir()) if p.is_dir() or p.suffix in {".md", ".json", ".txt", ".toml"}
            )
            return self._send(200, _page(target.name, f"<ul>{items}</ul>"))
        if target.is_file() and target.suffix in {".md", ".json", ".txt", ".toml"}:
            text = target.read_text(encoding="utf-8", errors="replace")
            body = _md_table_html(text) if target.suffix == ".md" else f"<pre>{html.escape(text)}</pre>"
            return self._send(200, _page(target.name, body))
        self._send(404, _page("Bulunamadı", "<p>Sayfa yok.</p>"))

    def _index(self) -> bytes:
        days = sorted((p for p in self.reports.glob("*") if p.is_dir()), reverse=True) if self.reports.exists() else []
        day_html = "".join(f"<li><a href='/r/{d.name}'>{d.name}</a></li>" for d in days) or "<li>Henüz rapor yok.</li>"
        runs_html = "<p>Veritabanı yok.</p>"
        if self.db_path.exists():
            try:
                con = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)
                rows = con.execute(
                    "SELECT r.id, r.run_date, r.status, r.stage, t.title FROM runs r "
                    "JOIN topics t ON t.id=r.topic_id ORDER BY r.run_date DESC LIMIT 30"
                ).fetchall()
                con.close()
                runs_html = "<table><tr><th>#</th><th>Tarih</th><th>Durum</th><th>Son aşama</th><th>Konu</th></tr>" + "".join(
                    "<tr>" + "".join(f"<td>{html.escape(str(v or '-'))}</td>" for v in r) + "</tr>" for r in rows
                ) + "</table>"
            except sqlite3.Error as exc:
                runs_html = f"<p>Veritabanı okunamadı: {html.escape(str(exc))}</p>"
        works = sorted((p for p in self.work.glob("*") if p.is_dir()), reverse=True) if self.work.exists() else []
        work_html = "".join(
            f"<li><a href='/w/{w.name}/adaylar.md'>{w.name} — aday listesi</a> · "
            f"<a href='/w/{w.name}/tarama_kaydi.md'>tarama kaydı</a> · <a href='/w/{w.name}'>tüm dosyalar</a></li>"
            for w in works) or "<li>Çalışma klasörü yok.</li>"
        return _page("YBS Araştırma Paneli", f"<h2>Koşular</h2>{runs_html}<h2>Çalışmadaki koşular (taslak, denetlenmemiş)</h2>"
                     f"<ul>{work_html}</ul><h2>Yayımlanmış raporlar</h2><ul>{day_html}</ul>")

    def log_message(self, fmt, *args):  # sessiz
        pass


def main(argv: list[str] | None = None) -> int:
    root = _root()
    cfg = _settings(root)
    panel = cfg.get("panel", {})
    paths = cfg.get("paths", {})
    ap = argparse.ArgumentParser(prog="ybs-panel")
    ap.add_argument("--host", default=panel.get("host", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=panel.get("port", 8765))
    args = ap.parse_args(argv)
    Handler.reports = root / paths.get("reports", "reports")
    Handler.work = root / paths.get("work", "work")
    Handler.db_path = root / paths.get("state_db", "state/ybs.sqlite3")
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Panel: http://{args.host}:{args.port}  (Ctrl+C ile durdur)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
