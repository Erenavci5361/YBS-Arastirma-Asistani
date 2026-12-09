"""Rapor arşivi: work/<koşu>/rapor_kaydi.json (sürüm kaydı) + reports/<tarih>/<slug>/[surum-N/]rapor.md (yayımlanmış).

Hiçbir kayıt üretilmez veya değiştirilmez; yalnız diskteki dosyalar okunur. Kaydı olmayan ama sentez.md içeren
koşu klasörleri "kayıtsız taslak" olarak listelenir. Okuyucu ve indirme yalnız bu listedeki dosyalara izin verir.

Güncel sürüm: koşunun yayımlanmış (reports/) sürümü varsa en yeni yayın; yoksa kayıttaki `guncel` işaretli sürüm,
o da yoksa en yeni sürüm. Taslaklar sürüm listesinde kalır. Kayıt eksikliği gibi teknik notlar `teknik_not` alanındadır
(kullanıcıya dönük `aciklama` değildir).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

KINDS = {"pilot": "Pilot", "taslak": "Taslak", "tamamlanmis": "Tamamlanmış"}


def _version_key(v: str) -> tuple:
    m = re.match(r"v(\d+)", v or "")
    return (int(m.group(1)) if m else 0, v or "")


def _first_h1(path: Path) -> str | None:
    try:
        m = re.search(r"^#\s+(.+)$", path.read_text(encoding="utf-8", errors="replace"), re.M)
    except OSError:
        return None
    return m.group(1).strip() if m else None


def entries(work: Path, reports: Path) -> list[dict]:
    groups: dict[str, dict] = {}
    if work.exists():
        for run in sorted(p for p in work.iterdir() if p.is_dir()):
            man = run / "rapor_kaydi.json"
            if man.exists():
                try:
                    data = json.loads(man.read_text(encoding="utf-8"))
                except ValueError:
                    groups[run.name] = {"anahtar": run.name, "hata": "rapor_kaydi.json okunamadı (geçersiz JSON).",
                                        "surumler": [], "tarih": run.name[:10], "baslik": run.name, "tur": "taslak"}
                    continue
                vers = []
                for v in data.get("surumler", []):
                    f = (run / v.get("dosya", "")).resolve()
                    if f.parent != run.resolve() or f.suffix != ".md":
                        continue
                    vers.append({**v, "kaynak": "w", "yol": f"{run.name}/{f.name}", "var": f.is_file()})
                vers.sort(key=lambda v: _version_key(v.get("surum")), reverse=True)
                groups[run.name] = {"anahtar": run.name, "baslik": data.get("baslik") or run.name,
                                    "tarih": data.get("tarih") or run.name[:10], "tur": data.get("tur", "taslak"),
                                    "aciklama": data.get("aciklama"), "denetim_ozeti": data.get("denetim_ozeti"),
                                    "kosu_id": data.get("kosu_id"), "surumler": vers}
            elif (run / "sentez.md").exists():
                f = run / "sentez.md"
                groups[run.name] = {"anahtar": run.name, "baslik": _first_h1(f) or run.name, "tarih": run.name[:10],
                                    "tur": "taslak", "teknik_not": "Sürüm kaydı yok (rapor_kaydi.json eksik).",
                                    "surumler": [{"surum": "v1", "dosya": "sentez.md", "kaynak": "w", "var": True,
                                                  "yol": f"{run.name}/sentez.md", "durum": "kayıtsız taslak"}]}
    if reports.exists():
        for f in sorted(reports.glob("*/*/rapor.md")) + sorted(reports.glob("*/*/surum-*/rapor.md")):
            rel = f.relative_to(reports).as_posix()
            parts = rel.split("/")
            date, slug_ = parts[0], parts[1]
            key = f"{date}_{slug_}"
            g = groups.setdefault(key, {"anahtar": key, "baslik": _first_h1(f) or slug_, "tarih": date,
                                        "tur": "tamamlanmis", "surumler": []})
            g["tur"] = "tamamlanmis"
            n = int(parts[2].split("-")[1]) if len(parts) == 4 and parts[2].split("-")[1].isdigit() else 1
            g["surumler"].append({"surum": f"yayın-{n}", "dosya": "rapor.md", "kaynak": "r", "yol": rel, "var": True,
                                  "durum": "yayımlandı (denetimden geçti)", "yayin": True})
        for g in groups.values():
            g["surumler"].sort(key=lambda v: (v.get("yayin", False), _version_key(v.get("surum", "").replace("yayın-", "v"))),
                               reverse=True)
    out = list(groups.values())
    for g in out:
        published = [v for v in g["surumler"] if v.get("yayin") and v.get("var")]   # sıralı: en yeni yayın önce
        cur = (published[0] if published else None)             or next((v for v in g["surumler"] if v.get("guncel")), None) or (g["surumler"][0] if g["surumler"] else None)
        g["guncel"] = cur
    out.sort(key=lambda g: (g["tarih"], g["anahtar"]), reverse=True)
    return out


def find(work: Path, reports: Path, key: str, surum: str | None) -> tuple[dict, dict] | None:
    g = next((x for x in entries(work, reports) if x["anahtar"] == key), None)
    if not g or not g["surumler"]:
        return None
    v = next((x for x in g["surumler"] if x.get("surum") == surum), None) if surum else g["guncel"]
    return (g, v) if v and v.get("var") else None


def resolve(work: Path, reports: Path, v: dict) -> Path:
    base = work if v["kaynak"] == "w" else reports
    p = (base / v["yol"]).resolve()
    if not p.is_relative_to(base.resolve()):
        raise ValueError("geçersiz yol")
    return p


def filtered(groups: list[dict], q: str = "", tur: str = "") -> list[dict]:
    ql = q.casefold().strip()
    res = []
    for g in groups:
        if tur and g.get("tur") != tur:
            continue
        hay = " ".join([g.get("baslik", ""), g.get("anahtar", ""), g.get("aciklama") or ""]).casefold()
        if ql and ql not in hay:
            continue
        res.append(g)
    return res
