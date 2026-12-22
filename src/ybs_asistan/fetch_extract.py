"""Ağsız fetch-extract: onaylı kaynakların raw/ altındaki yerel PDF'lerinden sentez paketi üretir.

Girdi (salt okunur): work/<run>/onay.json (yalnız approval.load_approval ile), adaylar.json (künye + özet),
sayfa_kontrol.json (`pdf_kimlik.raw_path` + `raw_sha256`; üst düzeyde veya `alternatif_konumlar[]` içinde).
Çıktı: YENİ bir dizine kaynaklar.json + metin/<KİMLİK>.txt + cikarim_raporu.md (build_synthesis_task sözleşmesi).

Kurallar: ağ çağrısı yok; raw/ yalnız okunur. Çıkarmadan önce SHA-256 doğrulanır. Kayıtlı PDF eksik/bozuksa
veya hash uyuşmazsa HATA (sessiz düşürme yok). PDF yalnız kimliği assess ile AYNI kuralla (pdf_kimlik.decide)
doğrulanırsa tam_metin olur; SHA-256 ve metin çıkarılabilmesi kimlik sayılmaz. Kimliği doğrulanmış PDF'i olmayan
kaynak özet varsa yalnizca_ozet, yoksa yalnizca_kunye olur ve nedeni yazılır. Metin kesilmez; sayfalar PDF sayfa
SIRASIYLA işaretlenir (basılı sayfa numarası DEĞİLDİR). Paket önce geçici dizinde kurulur,
build_synthesis_task ile doğrulanır, sonra tek adımda hedef ada taşınır; hata olursa geçici dizin silinir,
hedef hiç oluşmaz.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import tomllib
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from . import pdf_kimlik, rawstore
from .approval import load_approval
from .synthesis import PacketError, build_synthesis_task

PAGE_NOTE = "PDF sayfa sırası; makalenin basılı sayfa numarası değildir (eşleme yapılmadı)"


class ExtractError(RuntimeError):
    """Eksik, bozuk veya tutarsız girdi; paket üretilmedi."""


@dataclass
class Outcome:
    out_dir: Path
    entries: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _load(path: Path, label: str):
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        raise ExtractError(f"{label} yok.") from None
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExtractError(f"{label} okunamadı: {exc.__class__.__name__}") from None


def _pdf_records(page_rec: dict) -> list[tuple[dict, str | None]]:
    """(pdf_kimlik kaydı, konum sürümü) — yalnız raw_path + raw_sha256 taşıyan, başarısız olmayan kayıtlar."""
    out = []
    cands = [(page_rec.get("pdf_kimlik"), None)]
    for loc in page_rec.get("alternatif_konumlar") or []:
        if isinstance(loc, dict):
            cands.append((loc.get("pdf_kimlik"), loc.get("surum")))
    for rec, surum in cands:
        if isinstance(rec, dict) and rec.get("raw_path") and rec.get("raw_sha256") \
                and rec.get("durum") in (None, "indirildi"):
            out.append((rec, surum))
    return out


def _choose_pdf(sid: str, recs, pick: str | None):
    by_sha: dict[str, tuple[dict, str | None]] = {}
    for rec, surum in recs:
        by_sha.setdefault(rec["raw_sha256"], (rec, surum))
    if pick:
        hits = [h for h in by_sha if h.startswith(pick.lower())]
        if len(hits) != 1:
            raise ExtractError(f"{sid}: --pdf seçimi '{pick}' kayıtlı PDF'lerden tam olarak birine uymuyor "
                               f"(adaylar: {', '.join(h[:12] for h in by_sha) or 'yok'}).")
        return by_sha[hits[0]]
    if len(by_sha) > 1:
        raise ExtractError(f"{sid}: birden çok farklı yerel PDF var ({', '.join(h[:12] for h in by_sha)}); "
                           f"tahmin edilmez, --pdf {sid}=<sha önek> ile seçin.")
    return next(iter(by_sha.values()))


def _resolve_raw(sid: str, raw_path: str, raw_root: Path) -> Path:
    p = Path(raw_path)
    p = (p if p.is_absolute() else raw_root.parent / p).resolve()
    if not p.is_relative_to(raw_root.resolve()):
        raise ExtractError(f"{sid}: kayıtlı PDF yolu raw/ dışında: {raw_path}")
    if not p.is_file():
        raise ExtractError(f"{sid}: kayıtlı ham PDF bulunamadı: {raw_path}")
    return p


def _extract_pages(sid: str, body: bytes) -> tuple[list[str], str]:
    try:
        import pypdf
    except ImportError:
        raise ExtractError("pypdf kurulu değil; metin çıkarılamaz.") from None
    if body[:5] != b"%PDF-":
        raise ExtractError(f"{sid}: PDF imzası yok (bozuk dosya).")
    try:
        reader = pypdf.PdfReader(io.BytesIO(body), strict=False)
        pages = [(pg.extract_text() or "") for pg in reader.pages]
    except Exception as exc:  # ayrıştırıcının her hatası bozuk PDF sayılır
        raise ExtractError(f"{sid}: PDF ayrıştırılamadı: {type(exc).__name__}: {exc}") from None
    if not pages:
        raise ExtractError(f"{sid}: PDF'te sayfa yok.")
    if not any(p.strip() for p in pages):
        raise ExtractError(f"{sid}: PDF'ten metin çıkarılamadı (boş çıkarım; taranmış görüntü olabilir).")
    return pages, f"pypdf {pypdf.__version__}"


def _rel_raw(p: Path, raw_root: Path) -> str:
    return (Path(raw_root.name) / p.relative_to(raw_root.resolve())).as_posix()


def _base_entry(sid: str, durum: str, c: dict) -> dict:
    e = {"aday_no": sid, "durum": durum, "yazarlar": c.get("authors") or None, "yil": c.get("year"),
         "baslik": c.get("title"), "dergi": c.get("venue"), "cilt": c.get("volume"), "sayi": c.get("issue"),
         "sayfa": c.get("pages"), "doi": c.get("doi")}
    if c.get("peer_review_status"):
        e["hakem"] = f"{c['peer_review_status']}: {c.get('peer_review_evidence') or 'kanıt belirtilmemiş'}"
    return e


def _kosu_kurami(run: Path) -> str | None:
    """kosu.toml içindeki [kuram].ad (D02'den itibaren plan konusundan gelir). Yoksa/okunamazsa None."""
    try:
        with (run / "kosu.toml").open("rb") as fh:
            ad = tomllib.load(fh).get("kuram", {}).get("ad")
    except (OSError, tomllib.TOMLDecodeError, AttributeError):
        return None
    return ad.strip() if isinstance(ad, str) and ad.strip() else None


def build_package(run_dir: Path, out_dir: Path, raw_root: Path, picks: dict[str, str] | None = None,
                  soru: str | None = None) -> Outcome:
    run, out, raw_root = Path(run_dir).resolve(), Path(out_dir).resolve(), Path(raw_root).resolve()
    picks = dict(picks or {})
    if out.exists():
        raise ExtractError(f"Çıktı dizini zaten var; üzerine yazılmaz: {out}")
    if not out.parent.is_dir():
        raise ExtractError(f"Çıktı dizininin üst klasörü yok: {out.parent}")
    if out.is_relative_to(raw_root) or out.is_relative_to(run) or run.is_relative_to(out):
        raise ExtractError("Çıktı dizini raw/ veya koşu klasörü içinde/üstünde olamaz.")
    try:
        approval = load_approval(run)
    except ValueError as exc:
        raise ExtractError(f"onay.json: {exc}") from None
    approved = approval.approved
    stray = set(picks) - set(approved)
    if stray:
        raise ExtractError(f"--pdf seçimi onaylı olmayan kaynak için: {', '.join(sorted(stray))}")
    cands = {c.get("aday_no"): c for c in _load(run / "adaylar.json", "adaylar.json") if isinstance(c, dict)}
    sk = _load(run / "sayfa_kontrol.json", "sayfa_kontrol.json")
    pages_db = sk.get("sayfalar") if isinstance(sk, dict) else None
    if not isinstance(pages_db, dict):
        raise ExtractError("sayfa_kontrol.json içinde 'sayfalar' nesnesi yok.")

    res = Outcome(out)
    files: dict[str, str] = {}
    for sid, durum in approved.items():
        c = cands[sid]                                   # load_approval adaylar.json'da varlığı doğruladı
        e = _base_entry(sid, durum, c)
        recs, rejected, found = [], [], {}
        for rec, surum in _pdf_records(pages_db.get(sid) or {}):
            path = _resolve_raw(sid, rec["raw_path"], raw_root)
            body = path.read_bytes()
            if rawstore.sha256_bytes(body) != rec["raw_sha256"]:
                raise ExtractError(f"{sid}: SHA-256 uyuşmuyor ({path.name}); ham dosya değişmiş olabilir.")
            pages, parser = _extract_pages(sid, body)    # bozuk/metinsiz kayıtlı PDF: HATA (sessiz düşürme yok)
            v = pdf_kimlik.decide(rec, c, pages=pages)   # assess ile aynı kural, aynı PDF + aynı künye
            found[rec["raw_sha256"]] = (path, pages, parser, v)
            (recs if v.ok else rejected).append((rec, surum))
        pick = (picks.get(sid) or "").lower()
        if pick and any(r["raw_sha256"].startswith(pick) for r, _ in rejected) \
                and not any(r["raw_sha256"].startswith(pick) for r, _ in recs):
            raise ExtractError(f"{sid}: --pdf seçimi kimliği doğrulanmamış bir PDF'e işaret ediyor.")
        if recs:
            rec, surum = _choose_pdf(sid, recs, picks.get(sid))
            path, pages, parser, v = found[rec["raw_sha256"]]
            empty = [i for i, p in enumerate(pages, 1) if not p.strip()]
            rel = _rel_raw(path, raw_root)
            head = (f"# {sid} | erişim: tam_metin | kaynak dosya: {rel} | sha256: {rec['raw_sha256']} | "
                    f"PDF sayfa sayısı: {len(pages)} | metin: {parser} | sayfa etiketleri: {PAGE_NOTE}")
            parts = [head] + [f"\n=== [PDF sayfa {i}] ===\n" + (p if p.strip() else "(bu sayfada çıkarılabilir metin yok)")
                              for i, p in enumerate(pages, 1)]
            files[sid] = "\n".join(parts) + "\n"
            e.update(erisim_duzeyi="tam_metin", metin=f"metin/{sid}.txt", yerel_dosya=rel,
                     yerel_sha256=rec["raw_sha256"], pdf_sayfa_sayisi=len(pages),
                     erisim_gerekcesi=f"Yerel PDF SHA-256 doğrulandı; {v.gerekce}; metin pypdf ile sayfa sayfa "
                                      "çıkarıldı.")
            if surum:
                e["surum"] = f"{surum} (OpenAlex konum etiketi; dosyadan doğrulanmadı)"
            if empty:
                res.notes.append(f"{sid}: metinsiz PDF sayfaları {empty} (dosyada işaretlendi).")
        elif isinstance(c.get("abstract"), str) and c["abstract"].strip():
            files[sid] = (f"# {sid} | erişim: yalnizca_ozet | kaynak: adaylar.json abstract "
                          f"({c.get('abstract_source') or 'belirtilmemiş'}) | yerel PDF yok\n\n=== [Özet] ===\n"
                          f"{c['abstract']}\n")
            g = found[rejected[0][0]["raw_sha256"]][3].gerekce if rejected else ""
            why = (f"Yerel PDF var ama {g[0].lower()}{g[1:]}" if rejected
                   else "sayfa_kontrol.json'da doğrulanmış yerel PDF kaydı yok")
            e.update(erisim_duzeyi="yalnizca_ozet", metin=f"metin/{sid}.txt",
                     erisim_gerekcesi=f"{why}; yalnız özet kullanıldı.")
            res.notes.append(f"{sid}: " + ("PDF kimliği doğrulanmadı" if rejected else "yerel PDF yok")
                             + " -> yalnizca_ozet.")
        else:
            e.update(erisim_duzeyi="yalnizca_kunye",
                     erisim_gerekcesi=("Yerel PDF kimliği doğrulanmadı ve özet yok" if rejected else
                                       "Yerel PDF kaydı ve özet yok") + "; yalnız künye (bulgu dayanağı olamaz).")
            res.notes.append(f"{sid}: yerel PDF ve özet yok -> yalnizca_kunye.")
        res.entries.append(e)
    for sid in approval.excluded:
        res.entries.append({"aday_no": sid, "durum": approval.decisions[sid]})

    tmp = out.parent / f".{out.name}.yarim-{uuid.uuid4().hex[:8]}"
    tmp.mkdir()
    try:
        (tmp / "metin").mkdir()
        for sid, text in files.items():
            with (tmp / "metin" / f"{sid}.txt").open("x", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        doc = {"aciklama": "fetch-extract (ağsız) çıktısı; kararlar onay.json'dan. "
                           "Sayfa etiketleri PDF sırasıdır, basılı sayfa değildir.",
               "kosu_klasoru": str(run), "kaynaklar": res.entries}
        if soru is not None:                  # doğrulama sentez sözleşmesinde (_soru); geçmezse paket üretilmez
            doc["soru"] = soru
        kuram = _kosu_kurami(run)
        if kuram is not None:                 # dönem planındaki dayanak kuram (kosu.toml [kuram].ad); bkz. synthesis._kuram
            doc["kuram"] = kuram
        with (tmp / "kaynaklar.json").open("x", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, ensure_ascii=False, indent=1))
        report = ["# Çıkarım raporu", "", "| Kimlik | Durum | Erişim | Gerekçe |", "|---|---|---|---|"]
        report += [f"| {e['aday_no']} | {e['durum']} | {e.get('erisim_duzeyi', '-')} | {e.get('erisim_gerekcesi', 'hariç (onay.json)')} |"
                   for e in res.entries]
        report += ["", "## Notlar", *([f"- {n}" for n in res.notes] or ["- yok"])]
        with (tmp / "cikarim_raporu.md").open("x", encoding="utf-8") as fh:
            fh.write("\n".join(report) + "\n")
        try:
            build_synthesis_task(tmp)
        except PacketError as exc:
            raise ExtractError(f"Üretilen paket sentez sözleşmesini geçmedi: {exc}") from None
        os.rename(tmp, out)            # hedef varsa hata verir; yarım paket hedef adda görünmez
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return res
