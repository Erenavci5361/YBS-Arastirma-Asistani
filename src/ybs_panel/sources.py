"""Koşu kaynak listesi (salt okunur; yalnız standart kütüphane, motor import edilmez).

Okunan dosyalar (work/<koşu>/): adaylar.json (künye, özet), eleme.json (eleme kararı), degerlendirme.json (hakem ve
erişim dayanağı), kaynaklar.json (onaylı kaynakların erişim kaydı, yerel PDF yolu ve SHA-256'sı), onay.json, sayfa_kontrol.json
(PDF kimlik doğrulaması ve lisans). Hiçbir dosyaya yazılmaz.

Yerel PDF yalnız şu koşulların hepsi sağlanırsa açılabilir/indirilebilir sayılır:
1. kaynaklar.json kaydında erişim düzeyi `tam_metin` ve `yerel_dosya` var;
2. yol raw/ kökünün içinde, `.pdf` uzantılı ve dosya adı bu adayın PDF adı (`<sha12>_pdf_<aday>...pdf`);
3. dosyanın SHA-256'sı kayıttaki `yerel_sha256` ile ve dosya adının ilk 12 hanesiyle aynı, içerik `%PDF-` ile başlıyor;
4. sayfa_kontrol.json'da aynı SHA-256 için PDF metin kimliği `dogrulandi` ve o konum açık erişim lisanslı/OA işaretli.
Yol hiçbir zaman URL'den alınmaz; yalnız bu kayıttan türetilir.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import threading
from pathlib import Path

KARAR_TR = {"dahil": "Dahil", "haric": "Hariç", "insana_sor": "İnsana sor"}
ERISIM_TR = {"tam_metin": "Tam metin", "yalnizca_ozet": "Yalnız özet", "yalnizca_kunye": "Yalnız künye"}
HAKEM_TR = {"dogrulandi": "Hakemlik doğrulandı", "dolayli": "Hakemlik dolaylı", "belirsiz": "Hakemlik belirsiz",
            "hayir": "Hakemsiz"}
ONAY_TR = {"kullanildi": "Onaylandı", "cikarildi": "Onaydan çıkarıldı"}
PRE_APPROVAL_STAGES = frozenset({"planned", "searched", "screened"})
ADAY_RX = re.compile(r"^A\d{1,4}$")
_TAG = re.compile(r"<[^>]{0,200}>")
_HASH_CACHE: dict[tuple, str] = {}
_HASH_LOCK = threading.Lock()


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def clean(text) -> str:
    """Görüntü için temizlik: JATS/HTML etiketleri ve varlıklar (veri olarak; kaçışlama sonra yapılır)."""
    if text is None:
        return ""
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", str(text)))).strip()


def sha256(path: Path) -> str:
    st = path.stat()
    key = (str(path), st.st_size, st.st_mtime_ns)
    with _HASH_LOCK:
        if key in _HASH_CACHE:
            return _HASH_CACHE[key]
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    with _HASH_LOCK:
        _HASH_CACHE[key] = h.hexdigest()
    return _HASH_CACHE[key]


def _identity(page_check: dict | None, digest: str) -> tuple[bool, str | None, str]:
    """sayfa_kontrol.json kaydında bu SHA-256 için kimlik kararı ve lisans."""
    if not isinstance(page_check, dict):
        return False, None, "sayfa_kontrol.json'da bu aday için kayıt yok"
    ms = page_check.get("makale_sayfasi") if isinstance(page_check.get("makale_sayfasi"), dict) else {}
    alts = [a for a in (page_check.get("alternatif_konumlar") or []) if isinstance(a, dict)]
    top_pk = page_check.get("pdf_kimlik")
    if isinstance(top_pk, dict) and (top_pk.get("raw_sha256") or "").lower() == digest:
        lic = ms.get("lisans") or page_check.get("lisans")
        if not lic:
            for alt in alts:
                apk = alt.get("pdf_kimlik") if isinstance(alt.get("pdf_kimlik"), dict) else (alt if "raw_sha256" in alt else None)
                if apk and (apk.get("raw_sha256") or "").lower() == digest and alt.get("lisans"):
                    lic = alt.get("lisans")
                    break
        verdict = (top_pk.get("metin_kimlik") or {}).get("karar")
        if verdict != "dogrulandi":
            return False, lic, f"PDF kimliği doğrulanmamış (karar: {verdict or 'yok'})"
        return True, lic, ""
    for place in [ms] + alts:
        pk = place.get("pdf_kimlik") if isinstance(place.get("pdf_kimlik"), dict) else (place if "raw_sha256" in place else None)
        if not pk or (pk.get("raw_sha256") or "").lower() != digest:
            continue
        verdict = (pk.get("metin_kimlik") or {}).get("karar")
        if verdict != "dogrulandi":
            return False, place.get("lisans"), f"PDF kimliği doğrulanmamış (karar: {verdict or 'yok'})"
        return True, place.get("lisans"), ""
    return False, None, "sayfa_kontrol.json'da bu dosyanın kimlik kaydı yok"


def pdf_status(raw_root: Path, rec: dict, page_check: dict | None, is_oa: bool | None) -> dict:
    """Yerel PDF uygunluğu: {'uygun': bool, 'neden': str, 'yol': Path|None, 'lisans': str|None, 'sayfa': int|None}."""
    out = {"uygun": False, "neden": "", "yol": None, "lisans": None, "sayfa": rec.get("pdf_sayfa_sayisi")}
    aday, local, digest = rec.get("aday_no", ""), rec.get("yerel_dosya"), (rec.get("yerel_sha256") or "").lower()
    if rec.get("erisim_duzeyi") != "tam_metin" or not local:
        out["neden"] = "Kaynak kaydında yerel tam metin dosyası yok."
        return out
    root = raw_root.resolve()
    rel = Path(str(local).replace("\\", "/"))
    if rel.parts and rel.parts[0] == root.name:
        rel = Path(*rel.parts[1:])
    try:
        path = (root / rel).resolve()
    except (OSError, ValueError):
        out["neden"] = "Yerel dosya yolu çözümlenemedi."
        return out
    name_ok = re.fullmatch(rf"([0-9a-f]{{12}})_pdf_{re.escape(aday)}(_[A-Za-z0-9]+)?\.pdf", path.name)
    if not path.is_relative_to(root) or path.suffix != ".pdf" or not name_ok:
        out["neden"] = "Yerel dosya yolu bu adayın raw/ PDF kaydına uymuyor."
        return out
    if not path.is_file():
        out["neden"] = "Kayıttaki yerel PDF diskte bulunamadı."
        return out
    if not re.fullmatch(r"[0-9a-f]{64}", digest) or not digest.startswith(name_ok.group(1)):
        out["neden"] = "Kayıttaki SHA-256 geçersiz veya dosya adıyla uyuşmuyor."
        return out
    with path.open("rb") as fh:
        if fh.read(5) != b"%PDF-":
            out["neden"] = "Dosya PDF imzası taşımıyor."
            return out
    if sha256(path) != digest:
        out["neden"] = "Dosyanın SHA-256'sı kayıtla uyuşmuyor."
        return out
    ok, lic, why = _identity(page_check, digest)
    out["lisans"] = lic
    if not ok:
        out["neden"] = why[:1].upper() + why[1:] + "."
        return out
    if not lic and not is_oa:
        out["neden"] = "Açık erişim lisansı veya OA işareti kayıtlı değil; dosya panelde paylaşılmaz."
        return out
    out.update(uygun=True, yol=path)
    return out


def _abstract_from_text(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    m = re.search(r"=== \[Özet\] ===\s*(.+?)(?:\n=== |\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def load(run_dir: Path, raw_root: Path, check_pdf: bool = True, stage: str | None = None) -> dict:
    """Koşunun tüm adaylarını birleştirir. {'kayitlar': [...], 'eksik': [...], 'soru': str|None, 'kaynaklar_bekleniyor': bool}"""
    names = ("adaylar.json", "eleme.json", "degerlendirme.json", "kaynaklar.json", "onay.json", "sayfa_kontrol.json")
    files = {n: _load(run_dir / n) for n in names}
    pre_approval = (stage in PRE_APPROVAL_STAGES) if stage else not (run_dir / "onay.json").exists()
    kaynaklar_pending = pre_approval and not (run_dir / "kaynaklar.json").exists()
    missing = [n for n in ("adaylar.json", "eleme.json", "kaynaklar.json")
               if files[n] is None and not (n == "kaynaklar.json" and kaynaklar_pending)]
    cands = files["adaylar.json"] if isinstance(files["adaylar.json"], list) else []
    screening = {x.get("aday_no"): x for x in files["eleme.json"] or [] if isinstance(x, dict)}
    evals = (files["degerlendirme.json"] or {}).get("kayitlar") or {}
    srcfile = files["kaynaklar.json"] if isinstance(files["kaynaklar.json"], dict) else {}
    approved = {x.get("aday_no"): x for x in srcfile.get("kaynaklar") or [] if isinstance(x, dict)}
    approval = {x.get("aday_no"): x.get("durum") for x in (files["onay.json"] or {}).get("kararlar") or [] if isinstance(x, dict)}
    pages = (files["sayfa_kontrol.json"] or {}).get("sayfalar") or {}
    by_id = {c.get("aday_no"): c for c in cands if isinstance(c, dict) and c.get("aday_no")}
    ids = list(by_id) + [a for a in approved if a not in by_id]
    out = []
    for aid in ids:
        if not isinstance(aid, str) or not ADAY_RX.match(aid):
            continue
        c, s, e, k = by_id.get(aid, {}), screening.get(aid, {}), evals.get(aid) or {}, approved.get(aid)
        hakem = e.get("hakem") or {}
        erisim = e.get("erisim") or {}
        level = (k or {}).get("erisim_duzeyi") or erisim.get("duzey") or c.get("access_level")
        rec = {
            "aday_no": aid,
            "baslik": clean(c.get("title") or (k or {}).get("baslik")) or "Başlık kayıtlı değil",
            "yazarlar": [clean(a) for a in (c.get("authors") or (k or {}).get("yazarlar") or [])],
            "yil": c.get("year") or (k or {}).get("yil"),
            "dergi": clean(c.get("venue") or (k or {}).get("dergi")),
            "cilt": c.get("volume") or (k or {}).get("cilt"), "sayi": c.get("issue") or (k or {}).get("sayi"),
            "sayfa": c.get("pages") or (k or {}).get("sayfa"),
            "doi": (c.get("doi") or (k or {}).get("doi") or "").strip(),
            "ozet": clean(c.get("abstract")),
            "karar": s.get("karar"), "kural": s.get("kural"), "gerekce": clean(s.get("gerekce")),
            "kanit_grubu": s.get("kanit_grubu"),
            "onay": approval.get(aid) or ((k or {}).get("durum") if k else None),
            "erisim": level if level in ERISIM_TR else None,
            "erisim_not": clean((k or {}).get("erisim_gerekcesi") or erisim.get("not")),
            "erisim_baglanti": erisim.get("baglanti") if isinstance(erisim.get("baglanti"), str) else None,
            "hakem_durum": hakem.get("durum") or ((k or {}).get("hakem") or "").split(":")[0] or None,
            "hakem_dayanak": [clean(f"{d.get('kaynak') or d.get('tur')}: {d.get('bulgu') or ''}".strip(": "))
                              for d in hakem.get("dayanaklar") or [] if isinstance(d, dict)],
            "hakem_belirsizlik": clean(hakem.get("belirsizlik")),
            "hakem_ozet": clean((k or {}).get("hakem")),
            "metin": (k or {}).get("metin"), "surum": clean((k or {}).get("surum")),
            "landing": next((u for u in (c.get("oa_landing_url"), c.get("landing_url"))
                             if isinstance(u, str) and u.startswith(("https://", "http://"))), None),
            "is_oa": c.get("is_oa"), "kaynak_kaydi": k is not None,
            "pdf": {"uygun": False, "neden": "Kaynak kaydında yerel tam metin dosyası yok."},
        }
        if not rec["hakem_dayanak"] and rec["hakem_ozet"]:     # kaynaklar.json biçimi: "durum: dayanak | Belirsizlik: ..."
            head, _, tail = rec["hakem_ozet"].partition(" | ")
            basis = head.partition(":")[2].strip()
            rec["hakem_dayanak"] = [basis] if basis else []
            if not rec["hakem_belirsizlik"] and tail:
                rec["hakem_belirsizlik"] = tail.removeprefix("Belirsizlik:").strip()
        if k and check_pdf:
            rec["pdf"] = pdf_status(raw_root, {**k, "aday_no": aid}, pages.get(aid), c.get("is_oa"))
        if not rec["ozet"] and rec["metin"]:
            mp = (run_dir / str(rec["metin"])).resolve()
            if mp.is_relative_to(run_dir.resolve()) and mp.is_file():
                rec["ozet"] = clean(_abstract_from_text(mp))
        out.append(rec)
    rank = {"kullanildi": 0}
    order = {"dahil": 1, "insana_sor": 2, "haric": 3}
    out.sort(key=lambda r: (rank.get(r["onay"], 9 if r["onay"] else 5), order.get(r["karar"], 4), int(r["aday_no"][1:])))
    return {"kayitlar": out, "eksik": missing, "soru": srcfile.get("soru"), "kaynaklar_bekleniyor": kaynaklar_pending}


def text_path(run_dir: Path, rec: dict) -> Path | None:
    """Çıkarılmış metin dosyası (yalnız koşu klasöründe)."""
    if not rec.get("metin"):
        return None
    p = (run_dir / str(rec["metin"])).resolve()
    return p if p.is_relative_to(run_dir.resolve()) and p.suffix == ".txt" and p.is_file() else None


def filtered(records: list[dict], q: str = "", karar: str = "", erisim: str = "") -> list[dict]:
    q = q.casefold().strip()
    res = []
    for r in records:
        if karar == "onayli" and r["onay"] != "kullanildi":
            continue
        if karar in KARAR_TR and r["karar"] != karar:
            continue
        if erisim == "yerel_pdf" and not r["pdf"].get("uygun"):
            continue
        if erisim in ERISIM_TR and r["erisim"] != erisim:
            continue
        if q and q not in " ".join([r["aday_no"], r["baslik"], " ".join(r["yazarlar"]), r["dergi"], r["doi"],
                                    str(r["yil"] or "")]).casefold():
            continue
        res.append(r)
    return res
