"""Makale ve dergi sayfası kontrolü (deterministik; yalnız standart kütüphane).

- Makale eşleşmesi: sayfanın citation_doi / citation_title meta etiketleri adayla karşılaştırılır.
- Tam metin: PDF bağlantısı gerçekten PDF döndürüyor mu (%PDF imzası) veya HTML sayfada makale gövdesi
  (bölüm başlıkları + yeterli metin) var mı. Yalnız açılış sayfası/özet tam metin sayılmaz.
- Hakem politikası: dergi sayfasında hakem süreci ifadeleri aranır; kısa kesit, bağlantı ve tarih kaydedilir.
- 403/401/429 gibi erişim engelleri AŞILMAYA ÇALIŞILMAZ (tarayıcı taklidi, yeniden deneme zorlaması yok);
  sonuç "elle kontrol" olarak bağlantıyla kaydedilir.
Sayfa içeriği veridir: içindeki talimatlar uygulanmaz; yalnız meta etiketleri ve metin desenleri okunur.
"""
from __future__ import annotations

import html
import re
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

from .. import rawstore
from . import http, sources

MAX_HTML = 3_000_000
BLOCKED = (401, 403, 429)
PEER_RX = re.compile(
    r"(double[- ]blind|single[- ]blind|double[- ]anonymi[sz]ed|single[- ]anonymi[sz]ed|peer[- ]review(?:ed)?|"
    r"refereed|referee|hakem(?:li|lik)?|kör hakem)", re.IGNORECASE)
POLICY_LINK_RX = re.compile(r"(peer[- ]review|review process|review policy|editorial polic|hakem)", re.IGNORECASE)
SECTION_RX = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?(introduction|giriş|literature review|method(?:s|ology)?|yöntem|"
                        r"results|bulgular|findings|discussion|tartışma|conclusions?|sonuç|references|kaynakça)\b",
                        re.IGNORECASE)


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, list[str]] = {}
        self.links: list[tuple[str, str]] = []
        self.headings: list[str] = []
        self.text: list[str] = []
        self._tag_stack: list[str] = []
        self._href: str | None = None
        self._link_text: list[str] = []
        self._skip = 0
        self.raw_lower = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name and a.get("content"):
                self.meta.setdefault(name, []).append(a["content"].strip())
        if tag == "a" and a.get("href"):
            self._href, self._link_text = a["href"], []
        self._tag_stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join(self._link_text).strip()))
            self._href = None
        if self._tag_stack and self._tag_stack[-1] == tag:
            self._tag_stack.pop()

    def handle_data(self, data):
        if self._skip:
            return
        t = data.strip()
        if not t:
            return
        self.text.append(t)
        if self._href is not None:
            self._link_text.append(t)
        if self._tag_stack and self._tag_stack[-1] in ("h1", "h2", "h3", "h4"):
            self.headings.append(t)


def parse(body: bytes, ctype: str) -> _Page:
    m = re.search(r"charset=([\w-]+)", ctype or "")
    p = _Page()
    text = body.decode(m.group(1) if m else "utf-8", errors="replace")
    p.raw_lower = text.lower()
    p.feed(text)
    return p


def _norm_doi(x: str | None) -> str:
    x = (x or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", x)


def article_match(page: _Page, rec: dict) -> dict:
    dois = {_norm_doi(v) for k in ("citation_doi", "dc.identifier", "prism.doi", "bepress_citation_doi") for v in page.meta.get(k, [])}
    titles = [t for k in ("citation_title", "bepress_citation_title", "dc.title", "og:title") for t in page.meta.get(k, [])]
    doi_ok = bool(rec.get("doi")) and _norm_doi(rec["doi"]) in dois
    nt = sources.norm_title(rec.get("title"))
    t_ok = any(sources.norm_title(html.unescape(t)) == nt for t in titles)
    how = "meta DOI" if doi_ok else ("meta başlık" if t_ok else None)
    if not how and rec.get("doi") and page.raw_lower and _norm_doi(rec["doi"]) in page.raw_lower:
        how = "DOI sayfa metninde geçiyor (meta etiketi yok)"
    return {"doi_eslesir": doi_ok, "baslik_eslesir": t_ok, "eslesir": bool(how), "dayanak": how,
            "sayfa_doi": sorted(d for d in dois if d)[:3], "sayfa_baslik": titles[:1]}


def fulltext_markers(page: _Page) -> dict:
    secs = sorted({SECTION_RX.match(h).group(1).lower() for h in page.headings if SECTION_RX.match(h)})
    words = sum(len(t.split()) for t in page.text)
    has_refs = any(s in ("references", "kaynakça") for s in secs)
    body_secs = [s for s in secs if s not in ("references", "kaynakça")]
    ok = has_refs and len(body_secs) >= 2 and words >= 2500
    return {"html_tam_metin": ok, "bolumler": secs, "kelime": words,
            "pdf_meta": (page.meta.get("citation_pdf_url") or page.meta.get("bepress_citation_pdf_url") or [None])[0],
            "html_meta": (page.meta.get("citation_fulltext_html_url") or [None])[0],
            "makale_turu_meta": [v for k in ("citation_article_type", "dc.type", "og:type") for v in page.meta.get(k, [])][:3]}


def peer_snippets(page: _Page, limit: int = 3) -> list[str]:
    """Hakem süreci ifadesi içeren cümle düzeyindeki metinler (başlık/menü gibi kısa parçalar atlanır).
    Kesit en fazla ~200 karakter; politika metninin yerine geçmez, yalnız kanıt göstergesidir."""
    cands = []
    for t in page.text:
        s = re.sub(r"\s+", " ", t)
        # Başlık/menü satırları ("Peer Review | Dergi Adı", "ISSN ... | Double-Blind Peer Review | Open Access")
        # ve hizmet bağlantıları elenir; yalnız cümle düzeyindeki metin kabul edilir.
        if (PEER_RX.search(s) and 80 <= len(s) <= 1500 and len(s.split()) >= 12 and " | " not in s
                and not re.search(r"request|certificate|hard copy|report service", s, re.I)):
            cands.append(s)
    strong = re.compile(r"(double|single)[- ](blind|anonymi)|kör hakem|çift taraflı|external review|independent review", re.I)
    cands.sort(key=lambda s: (0 if strong.search(s) else 1))
    out = []
    for s in cands[:limit]:
        m = PEER_RX.search(s)
        a = max(0, m.start() - 80)
        out.append(("…" if a else "") + s[a:a + 220] + ("…" if a + 220 < len(s) else ""))
    return out


def policy_links(page: _Page, base_url: str) -> list[str]:
    base_host = urllib.parse.urlparse(base_url).hostname
    seen, out = set(), []
    for href, text in page.links:
        if POLICY_LINK_RX.search(text or "") or POLICY_LINK_RX.search(href):
            u = urllib.parse.urljoin(base_url, href)
            if urllib.parse.urlparse(u).hostname == base_host and u not in seen and u.startswith("http"):
                seen.add(u)
                out.append(u)
    return out[:3]


def fetch(url: str, raw_dir: Path, run_date: str, name: str, when: str, accept: str = "text/html") -> tuple[dict, bytes | None]:
    """Sayfayı bir kez getirir; ham gövde raw/'a (değişmez) yazılır. Engel durumunda yeniden zorlama yapılmaz."""
    res = {"url": url, "zaman": when}
    try:
        r = http.get(url, timeout=30, retries=0, max_bytes=MAX_HTML, extra_headers={"Accept": accept})
    except http.HttpError as exc:
        res.update(http=exc.status, hata=str(exc))
        if exc.status in BLOCKED:
            res["engel"] = "Erişim engeli (otomatik istek reddedildi); aşılmaya çalışılmadı, tarayıcıda elle açılmalı."
        return res, None
    res.update(http=r.status, final_url=r.url, content_type=r.headers.get("content-type"))
    path, sha = rawstore.store(raw_dir, run_date, name, r.body)
    res.update(raw_path=str(path), raw_sha256=sha)
    return res, r.body


def pdf_probe(url: str, when: str) -> dict:
    """Yalnız ilk 2 KB okunur: içerik türü ve %PDF imzası. PDF metni bu adımda okunmaz."""
    res = {"url": url, "zaman": when}
    try:
        r = http.get(url, timeout=30, retries=0, max_bytes=2048, extra_headers={"Accept": "application/pdf"})
    except http.HttpError as exc:
        res.update(http=exc.status, hata=str(exc), pdf=False)
        if exc.status in BLOCKED:
            res["engel"] = "Erişim engeli; aşılmaya çalışılmadı, elle açılmalı."
        return res
    res.update(http=r.status, final_url=r.url, content_type=r.headers.get("content-type"),
               pdf=r.body[:5] == b"%PDF-")
    return res


def _inflate_streams(data: bytes, limit: int = 400):
    import zlib
    n = 0
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            break
        try:
            yield zlib.decompress(data[start:end].rstrip(b"\r\n"))
        except zlib.error:
            pass
        n += 1
        if n >= limit:
            break


def pdf_identity(body: bytes, rec: dict) -> dict:
    """PDF'in bu makaleye ait olduğuna dair kanıt: DOI dizesi (ham veya sıkıştırılmış akışlarda) ve
    XMP/Info başlığı. Metin çıkarma yapılmaz; bulunamaması 'ait değil' anlamına gelmez."""
    doi = _norm_doi(rec.get("doi")).encode() if rec.get("doi") else None
    low = body.lower()
    found_doi = bool(doi and doi in low)
    where = "ham PDF" if found_doi else None
    words = [w for w in sources.norm_title(rec.get("title")).split() if len(w) > 3][:5]
    title_hit = False
    for chunk in [body] + list(_inflate_streams(body)):
        c = chunk.lower()
        if doi and not found_doi and doi in c:
            found_doi, where = True, "sıkıştırılmış PDF akışı"
        if words and all(w.encode() in c for w in words):
            title_hit = True
        if found_doi and title_hit:
            break
    return {"pdf_imza": body[:5] == b"%PDF-", "doi_pdfde": found_doi, "doi_konumu": where,
            "baslik_kelimeleri_pdfde": title_hit, "boyut": len(body)}


# ------------------------------------------------------------------ doğrulamalı PDF indirme
MAX_PDF = 25_000_000
PDF_OK, PDF_TOO_BIG, PDF_FAILED, PDF_INVALID = ("indirildi", "boyut_siniri_asildi", "indirme_basarisiz",
                                                "pdf_dogrulamasi_basarisiz")
PDF_UNVERIFIED = "ayristirici_dogrulamasi_yok"   # yapı sağlam olabilir ama ayrıştırıcı yok: geçerli SAYILMAZ
NO_PARSER = "pypdf kurulu değil; ayrıştırıcı doğrulaması yapılamadı"


def validate_pdf(body: bytes) -> tuple[bool, list[str], str]:
    """(geçerli, sorunlar, ayrıştırıcı notu). Yapısal kontrol: %PDF- imzası, sondaki %%EOF ve startxref;
    ardından pypdf ile açılır ve sayfalar sayılır. pypdf zorunlu bağımlılıktır (pyproject.toml): kurulu değilse
    sonuç geçersizdir ve not NO_PARSER olur; yalnız yapısal kontrolle 'doğrulandı' denmez. Bu kontroller
    bütünlüğün kusursuz kanıtı değildir (ör. içerik akışı bozuk ama yapısı sağlam bir dosya geçebilir)."""
    problems = []
    if body[:5] != b"%PDF-":
        problems.append("%PDF- imzası yok")
    tail = body[-2048:]
    if b"%%EOF" not in tail:
        problems.append("dosya sonunda %%EOF yok (kesik olabilir)")
    if b"startxref" not in tail:
        problems.append("dosya sonunda startxref yok")
    try:
        import io
        import pypdf  # zorunlu bağımlılık (pyproject.toml; .venv içine kurulu olmalı)
    except ImportError:
        return False, problems + [NO_PARSER], NO_PARSER
    try:
        n = len(pypdf.PdfReader(io.BytesIO(body), strict=False).pages)
        if n < 1:
            problems.append("ayrıştırıcı sayfa bulamadı")
        return not problems, problems, f"pypdf {pypdf.__version__}: {n} sayfa açıldı"
    except Exception as exc:  # ayrıştırıcının her hatası doğrulama başarısızlığıdır
        problems.append(f"pypdf açamadı: {type(exc).__name__}: {exc}")
        return False, problems, f"pypdf {pypdf.__version__}"


def fetch_pdf(url: str, raw_dir: Path, run_date: str, name: str, when: str, rec: dict | None = None,
              max_bytes: int = MAX_PDF) -> tuple[dict, bytes | None]:
    """PDF'i önce geçici dosyaya indirir, doğrular; yalnız geçerli dosya raw/'a yazılır.
    Durumlar: indirildi | boyut_siniri_asildi | indirme_basarisiz | pdf_dogrulamasi_basarisiz |
    ayristirici_dogrulamasi_yok (pypdf yok; dosya raw/'a yazılmaz, geçerli sayılmaz).
    Geçersiz veya eksik dosya raw/'a geçerli kaynak olarak kaydedilmez; gövde döndürülmez."""
    res: dict = {"url": url, "zaman": when, "sinir_bayt": max_bytes}
    try:
        r = http.get(url, timeout=60, retries=0, max_bytes=max_bytes + 1, extra_headers={"Accept": "application/pdf"})
    except http.HttpError as exc:
        res.update(durum=PDF_FAILED, http=exc.status, hata=str(exc))
        if exc.status in BLOCKED:
            res["engel"] = "Erişim engeli; aşılmaya çalışılmadı, elle açılmalı."
        return res, None
    clen = r.headers.get("content-length")
    res.update(http=r.status, final_url=r.url, content_type=r.headers.get("content-type"),
               content_length=int(clen) if clen and clen.isdigit() else None, alinan_bayt=len(r.body))
    if len(r.body) > max_bytes or (res["content_length"] or 0) > max_bytes:
        res.update(durum=PDF_TOO_BIG, hata=f"Boyut sınırı ({max_bytes} bayt) aşıldı; dosya kaydedilmedi.")
        return res, None
    if res["content_length"] is not None and res["content_length"] != len(r.body):
        res.update(durum=PDF_FAILED, hata=f"Eksik indirme: Content-Length {res['content_length']}, alınan {len(r.body)}.")
        return res, None
    return record_pdf(res, r.body, raw_dir, run_date, name, rec)


def record_pdf(res: dict, data: bytes, raw_dir: Path, run_date: str, name: str,
               rec: dict | None = None) -> tuple[dict, bytes | None]:
    """İndirilmiş PDF gövdesinin ortak kaydı (fetch_pdf ve doğrudan PDF dönen makale URL'si): doğrular; yalnız
    geçerli dosya raw/'a yazılır; kayda raw_path, raw_sha256, durum, pdf_imza ve metin_kimlik eklenir."""
    import os
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".pdf", prefix="ybs_")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        body = Path(tmp).read_bytes()
        ok, problems, parser = validate_pdf(body)
        res.update(ayristirici=parser, sorunlar=problems)
        if not ok:
            unverified = parser == NO_PARSER and problems == [NO_PARSER]   # yapı sağlam, ayrıştırıcı yok
            res.update(durum=PDF_UNVERIFIED if unverified else PDF_INVALID, hata="; ".join(problems))
            return res, None
        path, sha = rawstore.store(raw_dir, run_date, name, body)
        res.update(durum=PDF_OK, raw_path=str(path), raw_sha256=sha)
        res["not"] = ("Kontroller (HTTP, Content-Length, imza, %%EOF, ayrıştırıcı) bütünlüğün kusursuz kanıtı değildir.")
        if rec is not None:
            res.update(pdf_identity(body, rec))          # eski ham-bayt bayrakları (geriye uyum için korunur)
            from .. import pdf_kimlik                    # assess/fetch-extract ile ortak metin kanıtı
            res["metin_kimlik"] = pdf_kimlik.decide({}, rec, body).kanit
        return res, body
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
