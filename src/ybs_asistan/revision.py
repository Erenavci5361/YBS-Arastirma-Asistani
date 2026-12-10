"""Denetimli rapor revizyonu: tamamlanmış bir koşuya yeni rapor sürümü (reports/<tarih>/<slug>/surum-N/).

İlk yayın akışı (publish) değişmez. Bu yol yalnız açıkça çağrılır (`publish-revision`) ve:
- Koşu 'published' veya 'wiki_ingested' aşamasında olmalıdır; koşu yeniden açılmaz, aşama/durum değişmez.
- Düzeltilmiş taslak work/<koşu>/ altındaki ayrı bir klasördedir (sentez.md, isteğe bağlı kaynak_tablosu.md ve
  süreç eki). work/<koşu>/sentez.md ve denetim.md ilk yayının bağlı girdileri olarak dokunulmadan kalır.
- Bağımsız denetim klasörü audit-export paketidir (manifest.json + denetçinin denetim.md'si). Yayından önce:
  karar 'gecti' ve biçim geçerli; rapordaki paket kimliği = manifest kimliği = hash'lerden yeniden hesaplanan kimlik;
  manifestteki bütün girdiler (kaynaklar.json, metinler, taslak sentezi, süreç eki) bugün de aynı SHA-256 değerinde;
  paket bu koşuya ait (taslak ve süreç eki koşu klasöründe, kaynaklar.json'daki kosu_klasoru bu koşu, kaynak
  kümesi, kullanım durumları ve erişim düzeyleri ilk yayınla aynı) ve ilk yayının paketi değil.
- Dosyalar gizli geçici klasöre yazılır ve tek os.rename ile surum-N olarak görünür; var olan sürüm üzerine yazılmaz.
  Klasördeki yayin_kaydi.json paket kimliğini taşır.
- Kayıt motor üzerinden yapılır: audits tablosuna yeni tur (gecti, denetim raporu yolu) ve stage_log'a
  'revision_audited' + 'revision_published' olayları (JSON not). Şema değişmez.
- Aynı paket ikinci kez yayımlanmaz: kayıtlıysa yayın doğrulanıp 'değişmedi' döner. Yayın klasörü oluştuğu hâlde
  kayıt yazılamadan kesilen bir çağrının klasörü yeniden denemede doğrulanıp benimsenir (yeni sürüm açılmaz).
- Ağ çağrısı, model çağrısı veya raw/ yazımı yoktur.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .audit_export import binding_errors, check_audit_report
from .stages import Stage

AUDIT_EVENT = "revision_audited"
PUBLISH_EVENT = "revision_published"
INGEST_EVENT = "revision_ingested"
RECORD = "yayin_kaydi.json"
PACKET_MANIFEST = "manifest.json"
PACKET_REPORT = "denetim.md"


class RevisionError(RuntimeError):
    """Önkoşul veya doğrulama hatası; reports/, wiki/ ve veritabanı değiştirilmedi."""


@dataclass
class RevisionGate:
    package_id: str
    draft: Path
    packet: Path
    files: dict[str, bytes]               # yayımlanacak ad -> doğrulanan baytlar (yayın bu baytları yazar)
    checks: list[str] = field(default_factory=list)


@dataclass
class RevisionResult:
    out: Path
    surum: int
    package_id: str
    created: bool                         # False: zaten kayıtlıydı veya kesintide kalan klasör benimsendi
    adopted: bool
    checks: list[str] = field(default_factory=list)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _read(p: Path, what: str) -> bytes:
    try:
        return p.read_bytes()
    except FileNotFoundError:
        raise RevisionError(f"{what} yok: {p}") from None
    except OSError as exc:
        raise RevisionError(f"{what} okunamadı ({exc.__class__.__name__}): {p}") from None


def _same(a: Path, b: Path) -> bool:
    return os.path.normcase(str(a.resolve())) == os.path.normcase(str(b.resolve()))


def _inside(p: Path, root: Path) -> bool:
    try:
        Path(os.path.normcase(str(p.resolve()))).relative_to(Path(os.path.normcase(str(root.resolve()))))
        return True
    except ValueError:
        return False


def _source_profile(data: dict) -> dict[str, tuple]:
    return {s.get("aday_no"): (s.get("durum"), s.get("erisim_duzeyi")) for s in data.get("kaynaklar", [])}


def verify_revision(*, run, draft: Path, packet: Path) -> RevisionGate:
    """Yayından önceki bütün kontroller. Hiçbir şey yazmaz; hata varsa RevisionError."""
    checks: list[str] = []
    if run["stage"] not in (Stage.PUBLISHED, Stage.WIKI_INGESTED):
        raise RevisionError(f"Revizyon yalnız yayımlanmış koşuya eklenir (şu an: {run['stage']}).")
    work = Path(run["work_dir"]).resolve()
    draft, packet = Path(draft).resolve(), Path(packet).resolve()
    if not draft.is_dir() or not _inside(draft, work) or _same(draft, work):
        raise RevisionError(f"Taslak klasörü koşu klasörünün altında ayrı bir klasör olmalı: {draft}")

    # 1) Denetim raporu: biçim + karar
    report_bytes = _read(packet / PACKET_REPORT, "Denetim raporu")
    try:
        report_text = report_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise RevisionError("Denetim raporu UTF-8 değil.") from None
    chk = check_audit_report(report_text)
    if not chk.ok or chk.verdict != "gecti":
        raise RevisionError("Denetim raporu yayın için geçerli bir 'gecti' raporu değil: "
                            + "; ".join(chk.errors or [f"karar: {chk.verdict}"]))
    checks.append("Denetim raporu biçimi geçerli; karar: gecti.")

    # 2) Paket kimliği + girdi hash'leri (taslak sentezi manifestteki sentez olmalı)
    man_bytes = _read(packet / PACKET_MANIFEST, "Denetim paketi manifesti")
    try:
        man = json.loads(man_bytes.decode("utf-8"))
        sentez_decl = Path(man["sentez_dosyasi"])
        pid = str(man["paket_kimligi"])
    except (UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
        raise RevisionError(f"Denetim paketi manifesti okunamadı/bozuk: {exc.__class__.__name__}") from None
    sentez = draft / "sentez.md"
    if not _same(sentez_decl, sentez):
        raise RevisionError("Denetim paketi bu taslağın sentezi için hazırlanmamış "
                            f"(manifestteki sentez: {sentez_decl}).")
    errs, _ = binding_errors(man_bytes, report_text, sentez, PACKET_MANIFEST)
    if errs:
        raise RevisionError("Denetim bağı doğrulanamadı: " + "; ".join(errs))
    checks.append(f"Paket kimliği rapor, manifest ve yeniden hesaplanan hash'lerle aynı: {pid}")
    checks.append("Manifestteki bütün girdilerin SHA-256 değerleri eşleşiyor (denetimden sonra değişmemiş).")

    # 3) Paket bu koşuya mı ait?
    try:
        kj_bytes = (Path(man["paket_klasoru"]) / "kaynaklar.json").read_bytes()
        kj = json.loads(kj_bytes.decode("utf-8"))
        base_kj = json.loads((work / "kaynaklar.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
        raise RevisionError(f"kaynaklar.json okunamadı: {exc.__class__.__name__}") from None
    if _sha(kj_bytes) != man.get("kaynaklar_json_sha256"):     # bağ kontrolünden sonra değiştiyse
        raise RevisionError("kaynaklar.json doğrulamadan sonra değişti.")
    decl = kj.get("kosu_klasoru") if isinstance(kj, dict) else None
    if decl is not None and not _same(Path(decl), work):
        raise RevisionError(f"Denetim paketi başka bir koşuya ait (kosu_klasoru: {decl}).")
    if _source_profile(kj) != _source_profile(base_kj):
        raise RevisionError("Paketin kaynak kümesi, kullanım durumları veya erişim düzeyleri ilk yayınla aynı değil; "
                            "revizyon yeni kaynak/erişim değişikliği taşıyamaz.")
    try:
        base_pid = json.loads((work / "denetim_manifest.json").read_text(encoding="utf-8")).get("paket_kimligi")
    except (OSError, ValueError):
        base_pid = None
    if base_pid and str(base_pid).lower() == pid.lower():
        raise RevisionError("Bu paket ilk yayının denetim paketi; revizyon olarak yeniden yayımlanmaz.")
    checks.append("Paket bu koşuya ait: taslak koşu klasöründe"
                  + (", kosu_klasoru eşleşiyor" if decl is not None else "")
                  + "; kaynak kümesi, durumlar ve erişim düzeyleri ilk yayınla aynı.")

    # 4) Yayımlanacak baytlar (doğrulanan anda okunur)
    sentez_bytes = _read(sentez, "Taslak sentez")
    if _sha(sentez_bytes) != man.get("sentez_sha256"):
        raise RevisionError("Taslak sentez doğrulamadan sonra değişti.")
    files = {"rapor.md": sentez_bytes, "denetim.md": report_bytes, "denetim_manifest.json": man_bytes}
    if "surec_eki_sha256" in man:
        ek = Path(man["surec_eki_dosyasi"])
        if not _inside(ek, work):
            raise RevisionError(f"Süreç eki koşu klasörünün dışında: {ek}")
        ek_bytes = _read(ek, "Süreç eki")
        if _sha(ek_bytes) != man["surec_eki_sha256"]:
            raise RevisionError("Süreç eki doğrulamadan sonra değişti.")
        files["surec_eki.md"] = ek_bytes
    if (draft / "kaynak_tablosu.md").is_file():
        files["kaynak_tablosu.md"] = _read(draft / "kaynak_tablosu.md", "Kaynak tablosu")
    return RevisionGate(pid, draft, packet, files, checks)


def _record(gate: RevisionGate, surum: int, previous: list[str]) -> bytes:
    data = {"tur": "rapor_revizyonu", "surum": surum, "paket_kimligi": gate.package_id,
            "taslak_klasoru": str(gate.draft), "denetim_klasoru": str(gate.packet),
            "onceki_surumler": previous, "karar": "gecti",
            "dosyalar": {k: _sha(v) for k, v in sorted(gate.files.items())}}
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _matches(folder: Path, gate: RevisionGate) -> bool:
    """Klasör bu paketin yayını mı? Kayıt kimliği + her dosyanın baytları."""
    try:
        rec = json.loads((folder / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if str(rec.get("paket_kimligi", "")).lower() != gate.package_id.lower():
        return False
    for name, data in gate.files.items():
        try:
            if (folder / name).read_bytes() != data:
                return False
        except OSError:
            return False
    return True


def _versions(base: Path) -> list[tuple[int, Path]]:
    out = []
    if base.is_dir():
        for p in base.iterdir():
            if p.is_dir() and p.name.startswith("surum-") and p.name[6:].isdigit():
                out.append((int(p.name[6:]), p))
    return sorted(out)


def recorded(conn, run_id: int) -> list[dict]:
    """Kayıtlı revizyon yayınları (eskiden yeniye). Notu okunamayan kayıt atlanmaz: hata yükselir."""
    rows = conn.execute("SELECT id, note, at FROM stage_log WHERE run_id=? AND stage=? AND event=? ORDER BY id",
                        (run_id, Stage.PUBLISHED, PUBLISH_EVENT)).fetchall()
    out = []
    for r in rows:
        try:
            d = json.loads(r["note"])
        except (TypeError, ValueError):
            raise RevisionError(f"Revizyon yayın kaydı okunamadı (stage_log #{r['id']}).") from None
        out.append({**d, "at": r["at"], "log_id": r["id"]})
    return out


def _atomic_publish(reports: Path, out: Path, files: dict[str, bytes]) -> None:
    """Dosyaları reports/ kökündeki gizli geçici klasöre yazar, sonra tek os.rename ile out olarak görünür kılar.
    out var ise dokunmaz (OSError). Hata olursa geçici klasör silinir."""
    if out.exists():
        raise FileExistsError(f"Sürüm klasörü zaten var: {out}")
    tmp = reports / f".yayin-yarim-{uuid.uuid4().hex[:8]}"
    tmp.mkdir()
    try:
        for name, data in files.items():
            with (tmp / name).open("xb") as fh:
                fh.write(data)
        os.rename(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def publish_revision(*, conn, settings, run, draft: Path, packet: Path) -> RevisionResult:
    """Doğrular, yayımlar ve motor kaydını yazar (çağıranın işleminde). Aşama/durum değişmez."""
    from . import db

    gate = verify_revision(run=run, draft=draft, packet=packet)
    reports = settings.paths.reports.resolve()
    base = reports / run["run_date"] / run["slug"]
    if not (base / "rapor.md").is_file():
        raise RevisionError(f"İlk yayın bulunamadı: {base / 'rapor.md'}")

    # Aynı paket kayıtlı mı? (mükerrer sürüm yok)
    for rec in recorded(conn, run["id"]):
        if str(rec.get("paket_kimligi", "")).lower() == gate.package_id.lower():
            folder = Path(rec["klasor"])
            if not _matches(folder, gate):
                raise RevisionError(f"Bu paket daha önce {folder} olarak kaydedilmiş, ancak klasör kayıtla "
                                    "eşleşmiyor; yeni sürüm açılmadı, mevcut yayına dokunulmadı.")
            return RevisionResult(folder, int(rec["surum"]), gate.package_id, False, False,
                                  gate.checks + [f"Paket zaten yayımlanmış ve kayıtlı: {folder}"])

    # Kesintiden kalan, kaydı yazılmamış aynı paket klasörü var mı?
    adopted = next(((n, p) for n, p in _versions(base) if _matches(p, gate)), None)
    if adopted:
        surum, out = adopted
    else:
        existing = _versions(base)
        surum = max([1] + [n for n, _ in existing]) + 1
        out = base / f"surum-{surum}"
        previous = [str(base)] + [str(p) for _, p in existing]
        files = dict(gate.files)
        files[RECORD] = _record(gate, surum, previous)
        try:
            _atomic_publish(reports, out, files)
        except OSError as exc:
            raise RevisionError(f"Yayın dosyaları yazılamadı ({exc.__class__.__name__}: {exc}); "
                                "yayın yapılmadı.") from None
    if not _matches(out, gate):
        raise RevisionError(f"Yayımlanan klasör doğrulanamadı: {out}")

    rnd = conn.execute("SELECT COUNT(*) n FROM audits WHERE run_id=?", (run["id"],)).fetchone()["n"] + 1
    audit_path = gate.packet / PACKET_REPORT
    conn.execute("INSERT INTO audits(run_id, round, verdict, report_path, at) VALUES (?,?,?,?,?)",
                 (run["id"], rnd, "gecti", str(audit_path), db.now_iso()))
    note = {"surum": surum, "klasor": str(out), "paket_kimligi": gate.package_id, "taslak_klasoru": str(gate.draft),
            "denetim_klasoru": str(gate.packet), "denetim_turu": rnd,
            "rapor_sha256": _sha(gate.files["rapor.md"]), "denetim_sha256": _sha(gate.files["denetim.md"])}
    db.log_stage(conn, run["id"], Stage.AUDITED, AUDIT_EVENT,
                 json.dumps({"paket_kimligi": gate.package_id, "denetim": str(audit_path), "tur": rnd,
                             "karar": "gecti"}, ensure_ascii=False))
    db.log_stage(conn, run["id"], Stage.PUBLISHED, PUBLISH_EVENT, json.dumps(note, ensure_ascii=False))
    msg = (f"Kesintide kalan yayın klasörü doğrulanıp benimsendi: {out}" if adopted
           else f"Yeni sürüm yayımlandı: {out}")
    return RevisionResult(out, surum, gate.package_id, not adopted, bool(adopted), gate.checks + [msg])
