"""SİMÜLASYON pipeline yürütücüsü: yalnız sentetik ortam + dışarıdan enjekte edilen sahte sağlayıcılar.

Zincir: [koşuda paket yoksa: onay doğrulandıktan sonra fetch-extract ile sim_root/paket_<onay sha>/ üretimi;
paket yolu + dosya/ham/onay hash'leri durum kaydına bağlanır, yeniden çalıştırmada aynı paket kullanılır]
-> kaynak paketi (build_plan doğrular) -> sentez çağrısı -> yapısal atıf kontrolü -> sentezi koşuya
yerleştir -> bağımsız denetim Task'ı (export_audit) -> denetim çağrısı -> denetim manifestini koşuya bağla ->
rapor biçimi + hash bağlantısı (check_audit_report, check_audit_binding) -> izole SİMÜLASYON rapor çıktısı.

Güvenlik sınırları:
- CLI'ya bağlı DEĞİLDİR; sağlayıcılar yalnız Python'dan (test) verilir. Gerçek sağlayıcı açılmaz.
- Yalnız meta('simulasyon_db'='1') işaretli DB ve proje dışı yollarla çalışır; canlı DB/work/reports reddedilir.
- Onay üretmez: insan onayı (DB aşaması) ve onay.json build_plan ile doğrulanır; yoksa model çağrısı yok.
- Atıf hatası, geçersiz/kritik denetim veya bütünlük hatasında sonraki aşamaya geçilmez.
- Durum dosyası (simulasyon_durum.json) girdi kimliğine bağlıdır: aynı girdilerle tamamlanmış adım tekrar
  çağrılmaz; girdi değişmişse eski sentez/denetim kullanılmaz ve durulur; belirsiz çağrı otomatik tekrarlanmaz.
- Yayın (publish) çağrılmaz; rapor yalnız sim_root altına 'SİMÜLASYON' işaretli yazılır.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

from . import db, fetch_extract
from .audit_export import (BOUND_MANIFEST, AuditBlocked, check_audit_binding, check_audit_report,
                           export_audit)
from .pipeline_plan import build_plan
from .stages import Stage
from .synthesis import build_synthesis_task, check_citations

STATE = "simulasyon_durum.json"
SIM_META = "simulasyon_db"
REPO_ROOT = Path(__file__).resolve().parents[2]
MARK = "<!-- SİMÜLASYON: sahte sağlayıcıyla üretildi; gerçek akademik rapor DEĞİLDİR. -->\n"


class SimulationRefused(RuntimeError):
    """Ortam simülasyon için güvenli değil (canlı DB/yol)."""


@dataclass
class SimResult:
    durum: str                          # tamamlandi | durdu
    neden: str = ""
    adimlar: list[str] = field(default_factory=list)
    rapor_dizini: Path | None = None


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _input_id(run: Path, pkg: Path) -> str:
    files = {"onay.json": run / "onay.json", "kaynaklar.json": pkg / "kaynaklar.json"}
    files.update({f"metin/{p.name}": p for p in sorted((pkg / "metin").glob("*")) if p.is_file()})
    return _sha(json.dumps({k: _sha(v.read_bytes()) for k, v in files.items()}, sort_keys=True).encode())


def _guard(settings, run: Path, sim_root: Path) -> None:
    for label, p in (("DB", settings.paths.state_db), ("koşu", run), ("çıktı", sim_root)):
        if Path(p).resolve().is_relative_to(REPO_ROOT):
            raise SimulationRefused(f"{label} yolu proje içinde (canlı alan); simülasyon reddedildi.")
    for live in (settings.paths.reports, settings.paths.work, run):
        if sim_root.is_relative_to(Path(live).resolve()):
            raise SimulationRefused("Simülasyon çıktısı reports/, work/ veya koşu içinde olamaz.")
    if not settings.paths.state_db.is_file():
        raise SimulationRefused("Simülasyon DB'si yok (oluşturulmaz).")
    conn = db.connect(settings.paths.state_db, read_only=True)
    try:
        row = conn.execute("SELECT value FROM meta WHERE key=?", (SIM_META,)).fetchone()
    finally:
        conn.close()
    if not row or row[0] != "1":
        raise SimulationRefused(f"DB simülasyon olarak işaretli değil (meta {SIM_META}=1); reddedildi.")


def _load_state(run: Path) -> dict:
    p = run / STATE
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _save_state(run: Path, st: dict) -> None:
    tmp = run / f".{STATE}.tmp"
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, run / STATE)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _call(provider, task, packet_dir: Path) -> tuple[bool, str]:
    try:
        res = provider.run(task, packet_dir)
    except Exception as exc:  # sağlayıcı hatası: sonucun belirsiz olduğu kabul edilir
        return False, f"sağlayıcı hatası: {exc.__class__.__name__}"
    if res.status != "completed" or not task.output_path.is_file():
        return False, f"sağlayıcı durumu: {res.status}"
    return True, ""


def _write_new(path: Path, data: bytes) -> None:
    with path.open("xb") as fh:
        fh.write(data)


def _pkg_hashes(pkg: Path) -> dict[str, str]:
    files = [pkg / "kaynaklar.json"] + sorted(p for p in (pkg / "metin").glob("*") if p.is_file())
    return {p.relative_to(pkg).as_posix(): _sha(p.read_bytes()) for p in files}


def _extract_or_reuse(settings, run: Path, sim_root: Path, st: dict, picks, res: SimResult):
    """(paket yolu | None, durma nedeni | None). Koşuda paket yoksa fetch-extract ile sim_root altına üretir.
    Kayıtlı paket yeniden kullanılır; onay/paket değişmişse durur. Paket doğrulanmadan model çağrısı yok."""
    rec = st.get("paket")
    onay_sha = _sha((run / "onay.json").read_bytes()) if (run / "onay.json").is_file() else None
    if rec:
        pkg = Path(rec["yol"])
        if onay_sha != rec["onay_sha256"]:
            return None, "onay.json paket üretildikten sonra değişmiş; eski paket/tamamlanma kullanılamaz."
        if not pkg.is_dir() or _pkg_hashes(pkg) != rec["dosyalar"]:
            return None, f"Kayıtlı kaynak paketi değişmiş veya eksik ({pkg}); eski tamamlanma kullanılamaz."
        res.adimlar.append(f"Kaynak paketi: önceden üretilmiş ve hash'i doğrulanmış paket kullanıldı ({pkg}).")
        return pkg, None
    if (run / "kaynaklar.json").is_file():
        return run, None                                      # hazır paket: mevcut kullanım
    pre = build_plan(settings, run)
    if not pre.onay_ok:
        return None, f"Onay doğrulanmadı; paket üretilmedi: {pre.engel or pre.sonraki}"
    out = sim_root / f"paket_{(onay_sha or '')[:12]}"
    try:
        fetch_extract.build_package(run, out, settings.paths.raw, picks)
    except fetch_extract.ExtractError as exc:                 # atomik: hedef dizin oluşmaz
        return None, f"Kaynak çıkarma başarısız; model çağrısı yapılmadı: {exc}"
    check = build_plan(settings, run, out)
    if not check.paket_dogrulandi:
        return None, f"Üretilen paket doğrulanamadı: {check.engel or check.sonraki}"
    with db.session(settings.paths.state_db) as c:      # yalnız işaretli simülasyon DB'si (_guard)
        cur = c.execute("SELECT stage FROM runs WHERE id=?", (check.run_id,)).fetchone()[0]
        order = list(Stage)
        for stg in (Stage.FETCHED, Stage.EXTRACTED):
            if order.index(Stage(cur)) < order.index(stg):
                db.complete_stage(c, check.run_id, stg, f"SİMÜLASYON fetch-extract: {out}")
                cur = stg
    st["paket"] = {"yol": str(out), "onay_sha256": onay_sha, "dosyalar": _pkg_hashes(out),
                   "ham": {e["aday_no"]: e["yerel_sha256"] for e in json.loads(
                       (out / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"] if e.get("yerel_sha256")},
                   "zaman": _now()}
    _save_state(run, st)
    res.adimlar.append(f"Kaynak paketi: fetch-extract ile üretildi ve doğrulandı ({out}).")
    return out, None


def run_simulation(settings, run_dir: Path, sim_root: Path, *, synthesizer, auditor,
                   paket: Path | None = None, pdf_secim: dict[str, str] | None = None) -> SimResult:
    run = Path(run_dir).resolve()
    sim_root = Path(sim_root).resolve()
    _guard(settings, run, sim_root)
    sim_root.mkdir(parents=True, exist_ok=True)
    res = SimResult("durdu")

    def stop(reason: str) -> SimResult:
        res.neden = reason
        return res

    if paket is None:
        found, why = _extract_or_reuse(settings, run, sim_root, _load_state(run), pdf_secim, res)
        if why:
            return stop(why)
        paket = None if found == run else found
    pkg = Path(paket).resolve() if paket is not None else run
    plan = build_plan(settings, run, paket)
    if not plan.paket_ok:                         # onay yok / paket geçersiz / DB güvensiz: çağrı yok
        return stop(f"Ön koşul sağlanmadı: {plan.engel or plan.sonraki}")
    res.adimlar.append("Onay ve kaynak paketi doğrulandı (build_plan).")
    gid = _input_id(run, pkg)
    st = _load_state(run)
    if "girdi_kimligi" in st and st["girdi_kimligi"] != gid:
        return stop("Girdiler değişti; eski sentez/denetim kullanılamaz. İnsan incelemesi gerekli (otomatik tekrar yok).")
    st.setdefault("girdi_kimligi", gid)
    st["simulasyon"] = True
    pk = build_synthesis_task(pkg)
    sentez = run / "sentez.md"

    # --- Sentez
    s = st.get("sentez", {})
    if s.get("durum") == "tamamlandi":
        if not sentez.is_file() or _sha(sentez.read_bytes()) != s.get("sha256"):
            return stop("Kayıtlı sentez dosyası değişmiş/eksik; tamamlanma kullanılamaz.")
        res.adimlar.append("Sentez: önceden tamamlanmış (çağrı yapılmadı).")
    elif s.get("durum"):
        return stop(f"Sentez adımı '{s['durum']}' durumunda; otomatik tekrar yapılmaz, insan incelemesi gerekli.")
    else:
        if sentez.exists():
            return stop("Koşuda durum kaydı olmayan sentez.md var; üzerine yazılmaz.")
        stage_dir = sim_root / f"sentez_{gid[:12]}"
        stage_dir.mkdir(exist_ok=False)
        st["sentez"] = {"durum": "gonderiliyor", "zaman": _now()}   # çağrı öncesi: kesinti = belirsiz
        _save_state(run, st)
        task = replace(pk.task, output_path=stage_dir / "sentez.md")
        ok, why = _call(synthesizer, task, stage_dir)
        if not ok:
            st["sentez"] = {"durum": "belirsiz", "neden": why, "zaman": _now()}
            _save_state(run, st)
            return stop(f"Sentez çağrısı sonucu belirsiz ({why}); otomatik tekrar yok.")
        text = task.output_path.read_bytes()
        rep = check_citations(text.decode("utf-8"), pk)
        if not rep.ok:
            st["sentez"] = {"durum": "atif_basarisiz", "taslak": str(task.output_path), "hatalar": rep.errors[:5]}
            _save_state(run, st)
            return stop(f"Yapısal atıf kontrolü geçmedi; denetime geçilmedi: {'; '.join(rep.errors[:2])}")
        _write_new(sentez, text)
        with db.session(settings.paths.state_db) as c:
            db.complete_stage(c, plan.run_id, Stage.SYNTHESIZED, "SİMÜLASYON sentezi (sahte sağlayıcı)")
        st["sentez"] = {"durum": "tamamlandi", "sha256": _sha(text), "zaman": _now()}
        _save_state(run, st)
        res.adimlar.append("Sentez: sahte sağlayıcı çağrıldı, yapısal atıf kontrolü geçti, koşuya yerleştirildi.")

    # --- Denetim
    d = st.get("denetim", {})
    if d.get("durum") == "gecti":
        res.adimlar.append("Denetim: önceden tamamlanmış (çağrı yapılmadı).")
        text = (run / "denetim.md").read_text(encoding="utf-8")
    elif d.get("durum"):
        return stop(f"Denetim adımı '{d['durum']}' durumunda; ilerlenmez, otomatik tekrar yok.")
    else:
        if (run / "denetim.md").exists() or (run / BOUND_MANIFEST).exists():
            return stop("Koşuda durum kaydı olmayan denetim dosyası var; üzerine yazılmaz.")
        try:
            ap = export_audit(pkg, sentez, sim_root / f"denetim_{st['sentez']['sha256'][:12]}")
        except AuditBlocked as exc:
            return stop(f"Denetim paketi hazırlanamadı: {exc}")
        st["denetim"] = {"durum": "gonderiliyor", "paket_kimligi": ap.manifest["paket_kimligi"], "zaman": _now()}
        _save_state(run, st)
        ok, why = _call(auditor, ap.task, ap.out_dir)
        if not ok:
            st["denetim"] = {"durum": "belirsiz", "neden": why, "zaman": _now()}
            _save_state(run, st)
            return stop(f"Denetim çağrısı sonucu belirsiz ({why}); otomatik tekrar yok.")
        raw = ap.task.output_path.read_bytes()
        _write_new(run / BOUND_MANIFEST, (ap.out_dir / "manifest.json").read_bytes())   # otomatik bağlantı
        _write_new(run / "denetim.md", raw)
        text = raw.decode("utf-8")
        chk = check_audit_report(text)
        errs = chk.errors + check_audit_binding(run, text)
        if errs or chk.verdict != "gecti":
            st["denetim"] = {"durum": "gecersiz" if errs else chk.verdict, "hatalar": errs[:5], "zaman": _now()}
            _save_state(run, st)
            return stop(f"Denetim geçmedi ({chk.verdict}); rapor üretilmedi: {'; '.join(errs[:2])}")
        with db.session(settings.paths.state_db) as c:
            rnd = c.execute("SELECT COUNT(*) FROM audits WHERE run_id=?", (plan.run_id,)).fetchone()[0] + 1
            c.execute("INSERT INTO audits(run_id, round, verdict, report_path, at) VALUES (?,?,?,?,?)",
                      (plan.run_id, rnd, "gecti", str(run / "denetim.md"), db.now_iso()))
            db.complete_stage(c, plan.run_id, Stage.AUDITED, "SİMÜLASYON denetimi (sahte sağlayıcı)")
        st["denetim"] = {"durum": "gecti", "paket_kimligi": ap.manifest["paket_kimligi"], "zaman": _now()}
        _save_state(run, st)
        res.adimlar.append("Denetim: bağımsız Task, sahte denetçi çağrıldı; rapor ve hash bağlantısı geçti.")

    # Yeniden çalıştırmada bağlantı yeniden doğrulanır (dosyalar sonradan değişmiş olabilir).
    errs = check_audit_report(text).errors + check_audit_binding(run, text)
    if errs:
        return stop(f"Denetim bağlantısı artık geçerli değil: {'; '.join(errs[:2])}")

    # --- İzole SİMÜLASYON rapor çıktısı (yayın değildir)
    out = sim_root / "rapor_SIMULASYON"
    if out.exists():
        res.adimlar.append("Rapor: önceden üretilmiş (yeniden yazılmadı).")
    else:
        tmp = sim_root / ".rapor_SIMULASYON.yarim"
        tmp.mkdir()
        _write_new(tmp / "rapor.md", MARK.encode("utf-8") + sentez.read_bytes())
        shutil.copyfile(run / "denetim.md", tmp / "denetim.md")
        _write_new(tmp / "SIMULASYON.json", json.dumps(
            {"simulasyon": True, "gercek_rapor_degildir": True, "kosu": str(run), "paket": str(pkg),
             "girdi_kimligi": gid, "paket_kimligi": st["denetim"]["paket_kimligi"]}, ensure_ascii=False).encode())
        os.rename(tmp, out)
        res.adimlar.append(f"Rapor: SİMÜLASYON işaretli olarak {out} altına yazıldı (reports/ değil).")
    res.durum, res.rapor_dizini = "tamamlandi", out
    return res
