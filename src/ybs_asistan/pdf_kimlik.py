"""PDF kimlik kararı — check-pages/assess ve fetch-extract'ın ORTAK kuralı (ağsız).

Aynı PDF baytları + aynı künye -> aynı karar. Kanıt, pypdf ile çıkarılan ilk sayfa metnidir:
- dogrulandi : (makalenin DOI'si ilk sayfada VEYA başlığın tamamı ilk sayfada) VE en az bir bağımsız künye öğesi
               daha (başlık, ilk yazar soyadı, dergi adı veya ISSN) ilk sayfada. Satır sonu/boşluk/noktalama
               farkı yok sayılır; satıra bölünmüş başlık eşleşir.
- uyusmuyor  : ilk sayfada başka bir DOI var ve başlık yok (başka makale).
- belirsiz   : kanıt yetersiz (ör. künye öğeleri yok; DOI yalnız sonraki sayfalarda/kaynakçada).
HTTP 200, %PDF- imzası, ayrıştırıcının açabilmesi veya metin çıkarılabilmesi tek başına kimlik DEĞİLDİR.
DOI yalnız sonraki sayfalarda geçiyorsa (kaynakça) makalenin kendi DOI'si sayılmaz.

Eski kayıtlar: PDF okunamıyorsa saklı `metin_kimlik` kullanılır; o da yoksa eski ham-bayt bayrakları
(`doi_pdfde` / `baslik_kelimeleri_pdfde`) eski kural olarak geçerlidir ve gerekçede "eski kayıt" diye belirtilir.
"""
from __future__ import annotations

import html
import io
import re
from dataclasses import dataclass
from pathlib import Path

from . import rawstore

SURUM = 1
DOGRULANDI, BELIRSIZ, UYUSMUYOR = "dogrulandi", "belirsiz", "uyusmuyor"
_DOI_RX = re.compile(r"10\.\d{4,9}/[^\s\"'<>\]\)]+", re.I)


def _norm(text: str | None) -> str:
    t = html.unescape(text or "").lower()
    return " " + re.sub(r"[^0-9a-zçğıöşüâîû]+", " ", t).strip() + " "


def _norm_doi(x: str | None) -> str:
    x = (x or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", x)


def _compact(text: str) -> str:
    """DOI araması için: küçük harf, boşluksuz (satıra bölünmüş DOI da eşleşir)."""
    return re.sub(r"\s+", "", (text or "").lower())


def _surname(author) -> str:
    a = author if isinstance(author, str) else (author or {}).get("family") or (author or {}).get("name") or ""
    a = a.split(",")[0] if "," in a else (a.split() or [""])[-1]
    return _norm(a).strip()


def page_texts(body: bytes) -> list[str] | None:
    """pypdf ile sayfa metinleri; ayrıştırılamazsa None (karar verilemez, kimlik kanıtı sayılmaz)."""
    try:
        import pypdf
        return [(pg.extract_text() or "") for pg in pypdf.PdfReader(io.BytesIO(body), strict=False).pages]
    except Exception:  # ayrıştırıcı yok/hata: kimlik kanıtı üretilemez
        return None


def text_identity(pages: list[str], rec: dict) -> dict:
    """İlk sayfa metnini künyeyle karşılaştırır. Dönen sözlük `metin_kimlik` olarak saklanabilir."""
    first = pages[0] if pages else ""
    rest = "\n".join(pages[1:])
    variants = {_norm(first), _norm(re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", first))}   # satır sonu tirelemesi
    doi = _norm_doi(rec.get("doi"))
    doi_first = bool(doi) and doi in _compact(first)
    doi_rest = bool(doi) and not doi_first and doi in _compact(rest)
    title = _norm(rec.get("title"))
    title_first = len(title.split()) >= 3 and any(title in v for v in variants)
    authors = rec.get("authors") or []
    sn = _surname(authors[0]) if authors else ""
    author_first = len(sn) >= 3 and any(f" {sn} " in v for v in variants)
    venue = _norm(rec.get("venue"))
    venue_first = len(venue.split()) >= 2 and any(venue in v for v in variants)
    issn_first = any(re.search(re.escape(i[:4]) + r"\s*-?\s*" + re.escape(i[-4:]), first, re.I)
                     for i in (rec.get("issn") or []) if isinstance(i, str) and len(i) >= 8)
    others = sorted({_norm_doi(m.group(0)).rstrip(".,;") for m in _DOI_RX.finditer(first)} - {doi, ""})

    dayanak = [lbl for ok, lbl in ((doi_first, "makalenin DOI'si ilk sayfada"), (title_first, "başlık ilk sayfada"),
                                   (author_first, "ilk yazar soyadı ilk sayfada"),
                                   (venue_first, "dergi adı ilk sayfada"), (issn_first, "ISSN ilk sayfada")) if ok]
    support = sum((title_first, author_first, venue_first or issn_first))
    if (doi_first and support >= 1) or (title_first and support >= 2):
        karar = DOGRULANDI
    elif others and not title_first:
        karar = UYUSMUYOR
    else:
        karar = BELIRSIZ
    notlar = []
    if doi_rest:
        notlar.append("DOI yalnız sonraki sayfalarda (kaynakça olabilir); makalenin kendi DOI'si sayılmadı")
    if others:
        notlar.append(f"ilk sayfada başka DOI: {', '.join(others[:3])}")
    return {"surum": SURUM, "karar": karar, "dayanak": dayanak, "notlar": notlar, "kanit": "pypdf ilk sayfa metni"}


@dataclass
class Verdict:
    ok: bool
    gerekce: str
    kanit: dict | None = None


def _describe(ev: dict, prefix: str = "") -> str:
    base = {DOGRULANDI: "PDF kimliği doğrulandı", UYUSMUYOR: "PDF kimliği doğrulanmadı: künyeyle uyuşmuyor",
            BELIRSIZ: "PDF kimliği doğrulanmadı: künye kanıtı yetersiz"}[ev.get("karar", BELIRSIZ)]
    det = "; ".join((ev.get("dayanak") or []) + (ev.get("notlar") or []))
    return f"{prefix}{base}" + (f" ({det})" if det else "")


def local_pdf(pk: dict, raw_root: Path | None) -> tuple[bytes | None, str | None]:
    """Kaydın yerel PDF'i gerçekten kullanılabilir mi? (gövde, None) ya da (None, neden).
    Kimlik kanıtından AYRIDIR: saklı `metin_kimlik` veya bayraklar dosyanın varlığını kanıtlamaz.
    Koşullar fetch-extract ile aynıdır: raw_path + raw_sha256, yol raw/ içinde, dosya var, SHA-256 tutuyor."""
    if raw_root is None:
        return None, "raw/ kökü verilmedi"
    if not pk.get("raw_path") or not pk.get("raw_sha256"):
        return None, "kayıtta raw_path yok"
    root = Path(raw_root).resolve()
    p = Path(pk["raw_path"])
    p = (p if p.is_absolute() else root.parent / p).resolve()
    if not p.is_relative_to(root):
        return None, "kayıtlı yol raw/ dışında"
    if not p.is_file():
        return None, "yerel dosya yok"
    body = p.read_bytes()
    if rawstore.sha256_bytes(body) != pk["raw_sha256"]:
        return None, "SHA-256 uyuşmuyor"
    if body[:5] != b"%PDF-":
        return None, "PDF imzası yok"
    return body, None


def load_verified(pk: dict, raw_root: Path | None) -> bytes | None:
    """Kayıtlı ham PDF'i raw/ içinden okur; kullanılamıyorsa None (bkz. local_pdf)."""
    return local_pdf(pk, raw_root)[0]


def decide(pk: dict, rec: dict, body: bytes | None = None, pages: list[str] | None = None) -> Verdict:
    """Tek kimlik kuralı. PDF baytı (veya ondan çıkarılmış sayfalar) varsa karar her zaman dosyadan hesaplanır;
    saklı kayıt dosyayla çelişemez."""
    if pages is None and body is not None:
        pages = page_texts(body)
    if pages is not None and any(p.strip() for p in pages):
        ev = text_identity(pages, rec)
        return Verdict(ev["karar"] == DOGRULANDI, _describe(ev), ev)
    ev = pk.get("metin_kimlik")
    if isinstance(ev, dict) and ev.get("karar"):
        return Verdict(ev["karar"] == DOGRULANDI, _describe(ev, "saklı kanıt: "), ev)
    if pk.get("doi_pdfde") or pk.get("baslik_kelimeleri_pdfde"):
        what = "DOI" if pk.get("doi_pdfde") else "başlık kelimeleri"
        return Verdict(True, f"eski kayıt: PDF içinde {what} bulundu (ham bayt araması; konum ayrımı yok)")
    return Verdict(False, "PDF kimliği doğrulanmadı: PDF içinde DOI/başlık bulunamadı (eşleşme kanıtlanmadı)")
