"""Arşivci (ingest): yayımlanmış ve denetimden geçmiş raporu yerel wiki/ dizinine bağlar.

Kurallar (AGENTS.md: wiki/ yalnız arşivci yazar, yalnız denetlenmiş bilgi):
- Koşu 'published' (veya ilk çalıştırmadan sonra 'wiki_ingested') aşamasında olmalı; son denetim kararı 'gecti'.
- Yayın anındaki denetim kapısı yeniden uygulanır: work/<koşu>/denetim.md biçim kontrolü + girdilere hash bağı.
- Yayımlanan rapor klasöründeki rapor.md / denetim.md, koşunun sentez.md / denetim.md dosyalarıyla bayt-aynı olmalı.
- Wiki kaydı: wiki/raporlar/<tarih>_<slug>.md (koşu başına tek dosya). Kayıt rapor içeriğini KOPYALAMAZ; künye,
  hash'ler ve yayımlanan rapora göreli bağlantı içerir. İçerik deterministiktir (zaman damgası yayın kaydından).
- Dizin: wiki/index.md içindeki '## Raporlar' bölümünde kayıt başına tek satır; yeniden çalıştırmada satır yenilenir,
  çoğalmaz. Yazmalar atomiktir (geçici dosya + os.replace).
- Ağ çağrısı, model çağrısı veya raw/ yazımı yoktur.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

SECTION = "## Raporlar"
ENTRY_DIR = "raporlar"


class IngestError(RuntimeError):
    """Önkoşul veya doğrulama hatası; wiki/ ve aşama değiştirilmedi."""


@dataclass
class IngestResult:
    entry: Path
    index: Path
    entry_changed: bool
    index_changed: bool
    report: Path
    checks: list[str] = field(default_factory=list)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def _rel(target: Path, start_dir: Path) -> str:
    return Path(os.path.relpath(target, start_dir)).as_posix()


def _title(report_md: Path, fallback: str) -> str:
    """Raporun ilk '# ' başlığı; yoksa koşu konusunun başlığı."""
    for line in report_md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            return m.group(1)
    return fallback


def _md_text(s: str) -> str:
    """Markdown bağlantı metni içinde köşeli parantezleri kaçır."""
    return s.replace("[", "\\[").replace("]", "\\]")


def entry_name(run_date: str, slug: str) -> str:
    return f"{run_date}_{slug}.md"


def index_line(title: str, rel_entry: str, run_date: str, run_id: int, surum: int | None = None) -> str:
    ver = f" · sürüm {surum}" if surum else ""
    return f"- [{_md_text(title)}]({rel_entry}) — {run_date} · koşu #{run_id}{ver} · denetim: gecti"


def build_entry(*, title: str, run_id: int, run_date: str, slug: str, published_at: str, report_rel: str,
                audit_rel: str, report_sha: str, audit_sha: str, package_id: str,
                surum: int | None = None, previous: list[tuple[str, str]] | None = None) -> str:
    """surum/previous yalnız revizyon yayınında verilir; verilmezse çıktı ilk yayınla aynı kalır."""
    rev = []
    if surum:
        rev.append(f"- Sürüm: {surum} (denetimli revizyon; güncel yayın)")
    if previous:
        rev.append("- Önceki sürümler: " + " · ".join(f"[{_md_text(lbl)}]({rel})" for lbl, rel in previous))
    return "\n".join([
        f"# {title}",
        "",
        "Yazan: arşivci (`ingest`). Kaynak: denetimden geçmiş yayımlanmış rapor; içerik burada kopyalanmaz.",
        "",
        f"- Rapor: [rapor.md]({report_rel})",
        f"- Denetim raporu: [denetim.md]({audit_rel}) · karar: gecti",
        f"- Koşu: #{run_id} · tarih: {run_date} · konu kimliği: `{slug}`",
        *rev,
        f"- Yayın kaydı: {published_at}",
        f"- Denetlenen paket: `{package_id}`",
        f"- rapor.md SHA-256: `{report_sha}`",
        f"- denetim.md SHA-256: `{audit_sha}`",
        "",
    ])


def _link_key(item: str) -> str:
    m = re.search(r"\]\(([^)]+)\)", item)
    return m.group(1) if m else item


def update_index(text: str, rel_entry: str, line: str) -> str:
    """'## Raporlar' bölümünde rel_entry'ye bağlanan tüm satırları kaldırıp tek satır ekler (idempotent)."""
    needle = f"]({rel_entry})"
    lines = [ln for ln in text.splitlines() if needle not in ln]
    while lines and not lines[-1].strip():
        lines.pop()
    if SECTION not in lines:
        lines += ["", SECTION] if lines else [SECTION]
    head_end = lines.index(SECTION) + 1
    k = head_end
    while k < len(lines) and not lines[k].strip():
        k += 1
    j = k
    while j < len(lines) and lines[j].startswith("- "):
        j += 1
    items = sorted(lines[k:j] + [line], key=_link_key)   # bölüm maddeleri: kayıt dosyası (tarih_slug) sırasıyla
    rest = lines[j:]
    while rest and not rest[0].strip():
        rest.pop(0)
    out = lines[:head_end] + [""] + items + ([""] + rest if rest else [])
    return "\n".join(out) + "\n"


def ingest(*, conn, settings, run) -> IngestResult:
    """Önkoşulları doğrular, wiki kaydını/dizini yazar ve son doğrulamayı yapar. Aşamayı ÇAĞIRAN ilerletir."""
    from .audit_export import check_audit_report
    from .cli import _audit_gate
    from .stages import Stage

    checks: list[str] = []
    stage = run["stage"]
    if stage not in (Stage.PUBLISHED, Stage.WIKI_INGESTED):
        raise IngestError(f"ingest için aşama 'published' olmalı (şu an: {stage}).")
    last = conn.execute("SELECT verdict FROM audits WHERE run_id=? ORDER BY round DESC LIMIT 1",
                        (run["id"],)).fetchone()
    if not last or last["verdict"] != "gecti":
        raise IngestError("Son denetim kararı 'gecti' değil; wiki'ye işlenmez.")
    work = Path(run["work_dir"])
    from .revision import RevisionError, recorded
    try:
        revs = recorded(conn, run["id"])
    except RevisionError as exc:
        raise IngestError(str(exc)) from None
    if revs:
        return _ingest_revision(conn=conn, settings=settings, run=run, rev=revs[-1], checks=checks)
    gate = _audit_gate(work / "denetim.md")
    if not gate.ok or gate.verdict != "gecti":
        raise IngestError("Denetim bağı/raporu geçersiz: " + "; ".join(gate.errors or [f"karar: {gate.verdict}"]))
    checks.append("Denetim kapısı yeniden doğrulandı (rapor biçimi + girdilere hash bağı): gecti.")

    pub = conn.execute("SELECT note, at FROM stage_log WHERE run_id=? AND stage=? AND event='completed' "
                       "ORDER BY id DESC LIMIT 1", (run["id"], Stage.PUBLISHED)).fetchone()
    if not pub or not pub["note"]:
        raise IngestError("Yayın kaydı (stage_log: published) bulunamadı.")
    reports_root = settings.paths.reports.resolve()
    report_dir = Path(pub["note"]).resolve()
    if not report_dir.is_relative_to(reports_root):
        raise IngestError(f"Yayın klasörü reports/ dışında: {report_dir}")
    report_md, report_audit = report_dir / "rapor.md", report_dir / "denetim.md"
    for p in (report_md, report_audit):
        if not p.is_file():
            raise IngestError(f"Yayımlanan dosya yok: {p}")
    if _sha(report_md) != _sha(work / "sentez.md"):
        raise IngestError("Yayımlanan rapor.md koşunun sentez.md dosyasıyla aynı değil.")
    if _sha(report_audit) != _sha(work / "denetim.md"):
        raise IngestError("Yayımlanan denetim.md koşunun denetim.md dosyasıyla aynı değil.")
    pub_chk = check_audit_report(report_audit.read_bytes().decode("utf-8"))
    if not pub_chk.ok or pub_chk.verdict != "gecti":
        raise IngestError("Yayımlanan denetim.md geçerli bir 'gecti' raporu değil.")
    checks.append(f"Yayımlanan rapor ve denetim koşu dosyalarıyla bayt-aynı: {report_dir}")
    try:
        package_id = json.loads((work / "denetim_manifest.json").read_text(encoding="utf-8"))["paket_kimligi"]
    except (OSError, ValueError, KeyError) as exc:
        raise IngestError(f"denetim_manifest.json okunamadı: {exc.__class__.__name__}") from None

    title = _title(report_md, run["title"])
    return _write_wiki(settings=settings, run=run, title=title, published_at=pub["at"], report_md=report_md,
                       report_audit=report_audit, package_id=package_id, checks=checks)


def _write_wiki(*, settings, run, title: str, published_at: str, report_md: Path, report_audit: Path,
                package_id: str, checks: list[str], surum: int | None = None,
                previous: list[tuple[str, Path]] | None = None) -> IngestResult:
    """Wiki kaydını ve dizin satırını (atomik, idempotent) yazar; son doğrulamayı yapar."""
    wiki = settings.paths.wiki.resolve()
    entry = wiki / ENTRY_DIR / entry_name(run["run_date"], run["slug"])
    index = wiki / "index.md"
    prev_rel = [(lbl, _rel(p, entry.parent)) for lbl, p in (previous or [])]
    text = build_entry(title=title, run_id=run["id"], run_date=run["run_date"], slug=run["slug"],
                       published_at=published_at, report_rel=_rel(report_md, entry.parent),
                       audit_rel=_rel(report_audit, entry.parent), report_sha=_sha(report_md),
                       audit_sha=_sha(report_audit), package_id=package_id, surum=surum, previous=prev_rel)
    rel_entry = _rel(entry, wiki)
    old_index = index.read_text(encoding="utf-8") if index.exists() else "# Wiki dizini\n"
    new_index = update_index(old_index, rel_entry, index_line(title, rel_entry, run["run_date"], run["id"], surum))

    entry_changed = not entry.exists() or entry.read_text(encoding="utf-8") != text
    if entry_changed:
        _atomic_write(entry, text)
    index_changed = new_index != old_index
    if index_changed:
        _atomic_write(index, new_index)

    # Son doğrulama: tek dizin satırı, bağlantılar yayımlanan dosyalara çözülüyor ve hash'ler tutuyor.
    idx = index.read_text(encoding="utf-8")
    hits = [ln for ln in idx.splitlines() if f"]({rel_entry})" in ln]
    if len(hits) != 1:
        raise IngestError(f"Dizinde kayıt satırı sayısı {len(hits)} (beklenen 1).")
    for link in re.findall(r"\]\(([^)]+)\)", entry.read_text(encoding="utf-8")):
        target = (entry.parent / link).resolve()
        if not target.is_file():
            raise IngestError(f"Wiki kaydındaki bağlantı açılmıyor: {link}")
    if (entry.parent / _rel(report_md, entry.parent)).resolve() != report_md:
        raise IngestError("Rapor bağlantısı yayımlanan rapor.md dosyasına çözülmüyor.")
    checks.append(f"Wiki kaydı ve dizin doğrulandı: {entry} (dizinde 1 satır; bağlantılar açılıyor).")
    return IngestResult(entry, index, entry_changed, index_changed, report_md, checks)


def _ingest_revision(*, conn, settings, run, rev: dict, checks: list[str]) -> IngestResult:
    """En yeni kayıtlı revizyon yayınını bağlar: revizyon kapısı yeniden uygulanır (karar, paket kimliği, girdi
    hash'leri, koşu aidiyeti) ve yayımlanan klasör doğrulanan baytlarla birebir olmalıdır."""
    from .revision import RECORD, RevisionError, _matches, verify_revision
    try:
        gate = verify_revision(run=run, draft=Path(rev["taslak_klasoru"]), packet=Path(rev["denetim_klasoru"]))
    except (RevisionError, KeyError) as exc:
        raise IngestError(f"Revizyon denetim kapısı geçmedi: {exc}") from None
    checks.extend(gate.checks)
    if str(rev.get("paket_kimligi", "")).lower() != gate.package_id.lower():
        raise IngestError("Revizyon kaydındaki paket kimliği denetim paketiyle eşleşmiyor.")
    reports_root = settings.paths.reports.resolve()
    report_dir = Path(rev["klasor"]).resolve()
    if not report_dir.is_relative_to(reports_root):
        raise IngestError(f"Yayın klasörü reports/ dışında: {report_dir}")
    if not _matches(report_dir, gate):
        raise IngestError(f"Yayımlanan revizyon klasörü doğrulanan dosyalarla aynı değil: {report_dir}")
    checks.append(f"Yayımlanan revizyon ({RECORD} + tüm dosyalar) doğrulanan baytlarla aynı: {report_dir}")
    base = reports_root / run["run_date"] / run["slug"]
    previous = [("ilk yayın", base / "rapor.md")] + [
        (f"sürüm {n}", base / f"surum-{n}" / "rapor.md") for n in range(2, int(rev["surum"]))
        if (base / f"surum-{n}" / "rapor.md").is_file()]
    report_md = report_dir / "rapor.md"
    return _write_wiki(settings=settings, run=run, title=_title(report_md, run["title"]), published_at=rev["at"],
                       report_md=report_md, report_audit=report_dir / "denetim.md", package_id=gate.package_id,
                       checks=checks, surum=int(rev["surum"]), previous=previous)
