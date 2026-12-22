"""Web of Science / Scopus dışa aktarma dosyalarından YALNIZ künye okuma (ağ yok, yazma yok).

Kullanıcı kendi üniversite erişimiyle aramayı yapar ve sonuçları elle dışa aktarır; dosyalar `iceaktarim/` altında
durur ve Git'e girmez (lisans: güvenli ağ dışına dağıtım yok). Bu modül dosyadan yalnız başlık, yazarlar, yıl,
dergi, cilt, sayı, sayfa ve DOI alır. Özet (AB/N2/Abstract), anahtar kelime ve atıf alanları BİLEREK okunmaz:
özet ve diğer üst veri DOI üzerinden açık kaynaklardan (OpenAlex) çekilir.

Desteklenen biçimler: RIS (.ris), BibTeX (.bib), Scopus CSV (.csv), WoS düz metin ve sekmeli metin (.txt).
Dosya içeriği güvenilmeyen VERİDİR; hiçbir talimatı uygulanmaz.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from pathlib import Path

from .sources import norm_doi

MAX_BAYT = 20 * 1024 * 1024
MAX_KAYIT = 3000
KUNYE_ALANLARI = ("title", "authors", "year", "venue", "volume", "issue", "pages", "doi")


class IceaktarmaHatasi(ValueError):
    pass


def _metin(veri: bytes) -> str:
    if veri.startswith((b"\xff\xfe", b"\xfe\xff")):
        return veri.decode("utf-16")
    for kod in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return veri.decode(kod)
        except UnicodeDecodeError:
            continue
    raise IceaktarmaHatasi("Dosya metin olarak okunamadı.")


def _yil(x) -> int | None:
    m = re.search(r"(19|20)\d{2}", str(x or ""))
    return int(m.group(0)) if m else None


def _temiz(x) -> str | None:
    t = re.sub(r"\s+", " ", str(x or "")).strip().strip("{}").strip()
    return t or None


def _sayfa(bas, son) -> str | None:
    bas, son = _temiz(bas), _temiz(son)
    return "-".join(p for p in (bas, son) if p) or None


def _kayit(title, authors, year, venue, volume, issue, pages, doi) -> dict:
    return {"title": _temiz(title), "authors": [a for a in (_temiz(x) for x in authors or []) if a],
            "year": _yil(year), "venue": _temiz(venue), "volume": _temiz(volume), "issue": _temiz(issue),
            "pages": pages, "doi": norm_doi(_temiz(doi))}


# ------------------------------------------------------------------ RIS
_RIS_RX = re.compile(r"^([A-Z][A-Z0-9])  -(?: (.*))?$")


def ris(metin: str) -> list[dict]:
    out, cur = [], {}
    for satir in metin.splitlines():
        m = _RIS_RX.match(satir.rstrip())
        if not m:
            continue
        etiket, deger = m.group(1), (m.group(2) or "").strip()
        if etiket == "TY":
            cur = {}
        elif etiket == "ER":
            if cur:
                out.append(_kayit(cur.get("TI") or cur.get("T1"), cur.get("AU") or cur.get("A1"),
                                  cur.get("PY") or cur.get("Y1") or cur.get("DA"),
                                  cur.get("T2") or cur.get("JO") or cur.get("JF") or cur.get("JA"),
                                  cur.get("VL"), cur.get("IS"), _sayfa(cur.get("SP"), cur.get("EP")), cur.get("DO")))
            cur = {}
        elif etiket in ("AU", "A1"):
            cur.setdefault(etiket, []).append(deger)
        elif etiket in ("TI", "T1", "PY", "Y1", "DA", "T2", "JO", "JF", "JA", "VL", "IS", "SP", "EP", "DO"):
            cur.setdefault(etiket, deger)
    return out


# ------------------------------------------------------------------ BibTeX
def _bib_alanlar(govde: str) -> dict:
    alan, i, n = {}, 0, len(govde)
    while i < n:
        m = re.compile(r"\s*,?\s*([A-Za-z_-]+)\s*=\s*").match(govde, i)
        if not m:
            break
        ad, i = m.group(1).lower(), m.end()
        if i < n and govde[i] == "{":
            derin, j = 0, i
            while j < n:
                if govde[j] == "{":
                    derin += 1
                elif govde[j] == "}":
                    derin -= 1
                    if derin == 0:
                        break
                j += 1
            alan[ad], i = govde[i + 1:j], j + 1
        elif i < n and govde[i] == '"':
            j = govde.find('"', i + 1)
            j = n if j < 0 else j
            alan[ad], i = govde[i + 1:j], j + 1
        else:
            m2 = re.compile(r"[^,}]*").match(govde, i)
            alan[ad], i = m2.group(0), m2.end()
    return alan


def bibtex(metin: str) -> list[dict]:
    out = []
    for m in re.finditer(r"@\s*\w+\s*\{", metin):
        bas, derin, j = m.end(), 1, m.end()
        while j < len(metin) and derin:
            derin += {"{": 1, "}": -1}.get(metin[j], 0)
            j += 1
        govde = metin[bas:j - 1]
        virgul = govde.find(",")
        a = _bib_alanlar(govde[virgul + 1:] if virgul >= 0 else "")
        yazarlar = [x for x in re.split(r"\s+and\s+", a.get("author", "")) if x.strip()]
        out.append(_kayit(a.get("title"), yazarlar, a.get("year"), a.get("journal") or a.get("booktitle"),
                          a.get("volume"), a.get("number"), _temiz(a.get("pages", "").replace("--", "-")),
                          a.get("doi")))
    return out


# ------------------------------------------------------------------ Scopus CSV
def scopus_csv(metin: str) -> list[dict]:
    okuyucu = csv.DictReader(io.StringIO(metin))
    sut = {(c or "").strip().lstrip("﻿").lower(): c for c in (okuyucu.fieldnames or [])}
    if "title" not in sut:
        raise IceaktarmaHatasi("CSV'de 'Title' sütunu yok; Scopus CSV dışa aktarımı bekleniyor.")

    def al(sat, *adlar):
        for ad in adlar:
            if ad in sut and sat.get(sut[ad]):
                return sat[sut[ad]]
        return None
    out = []
    for sat in okuyucu:
        yazar = al(sat, "authors", "author full names") or ""
        parcalar = yazar.split(";") if ";" in yazar else re.split(r"(?<=\.),\s+", yazar)
        out.append(_kayit(al(sat, "title"), [x for x in parcalar if x.strip()],
                          al(sat, "year"), al(sat, "source title"), al(sat, "volume"), al(sat, "issue"),
                          _sayfa(al(sat, "page start"), al(sat, "page end")) or _temiz(al(sat, "page count")),
                          al(sat, "doi")))
    return out


# ------------------------------------------------------------------ Web of Science
def wos_sekmeli(metin: str) -> list[dict]:
    satirlar = metin.splitlines()
    basliklar = [x.strip().lstrip("﻿") for x in satirlar[0].split("\t")]
    out = []
    for satir in satirlar[1:]:
        if not satir.strip():
            continue
        d = dict(zip(basliklar, satir.split("\t")))
        out.append(_kayit(d.get("TI"), (d.get("AU") or "").split(";"), d.get("PY"), d.get("SO"), d.get("VL"),
                          d.get("IS"), _sayfa(d.get("BP"), d.get("EP")), d.get("DI")))
    return out


def wos_duz(metin: str) -> list[dict]:
    out, cur, son = [], {}, None
    for satir in metin.splitlines():
        if satir.startswith("ER"):
            if cur:
                out.append(_kayit(" ".join(cur.get("TI", [])), cur.get("AU", []), (cur.get("PY") or [""])[0],
                                  " ".join(cur.get("SO", [])), (cur.get("VL") or [None])[0],
                                  (cur.get("IS") or [None])[0],
                                  _sayfa((cur.get("BP") or [None])[0], (cur.get("EP") or [None])[0]),
                                  (cur.get("DI") or [None])[0]))
            cur, son = {}, None
        elif re.match(r"^[A-Z][A-Z0-9] ", satir):
            son = satir[:2]
            cur.setdefault(son, []).append(satir[3:].strip())
        elif satir.startswith("   ") and son:
            cur[son].append(satir.strip())
    return out


# ------------------------------------------------------------------ giriş
def bicim_bul(yol: Path, metin: str) -> str:
    ext = yol.suffix.lower()
    bas = metin.lstrip("﻿")[:2000]
    if ext == ".ris" or re.search(r"(?m)^TY  - ", bas):
        return "ris"
    if ext == ".bib" or re.search(r"@\s*(article|inproceedings|book|misc)\s*\{", bas, re.I):
        return "bibtex"
    if ext == ".csv":
        return "scopus_csv"
    ilk = bas.splitlines()[0] if bas.splitlines() else ""
    if "\t" in ilk and "TI" in ilk.split("\t"):
        return "wos_sekmeli"
    if re.search(r"(?m)^(FN|PT) ", bas):
        return "wos_duz"
    raise IceaktarmaHatasi(f"{yol.name}: biçim tanınmadı (RIS, BibTeX, Scopus CSV veya WoS .txt bekleniyor).")


def oku(yol: Path) -> dict:
    """Döner: {bicim, sha256, kayitlar (yalnız künye), doi_sayisi, yil_araligi}. Yazma ve ağ çağrısı yok."""
    yol = Path(yol)
    if not yol.is_file():
        raise IceaktarmaHatasi(f"Dosya yok: {yol}")
    veri = yol.read_bytes()
    if len(veri) > MAX_BAYT:
        raise IceaktarmaHatasi(f"{yol.name} {MAX_BAYT // (1024 * 1024)} MB sınırını aşıyor.")
    metin = _metin(veri)
    bicim = bicim_bul(yol, metin)
    kayitlar = {"ris": ris, "bibtex": bibtex, "scopus_csv": scopus_csv, "wos_sekmeli": wos_sekmeli,
                "wos_duz": wos_duz}[bicim](metin)
    kayitlar = [k for k in kayitlar if k["title"] or k["doi"]]
    if not kayitlar:
        raise IceaktarmaHatasi(f"{yol.name}: hiç kayıt okunamadı.")
    if len(kayitlar) > MAX_KAYIT:
        raise IceaktarmaHatasi(f"{yol.name}: {len(kayitlar)} kayıt; en çok {MAX_KAYIT} (aramayı daraltın).")
    yillar = [k["year"] for k in kayitlar if k["year"]]
    return {"bicim": bicim, "sha256": hashlib.sha256(veri).hexdigest(), "kayitlar": kayitlar,
            "doi_sayisi": sum(1 for k in kayitlar if k["doi"]),
            "yil_araligi": [min(yillar), max(yillar)] if yillar else None}
