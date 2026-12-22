"""SQLite iş durumu. Okunabilir içerik Markdown'dadır; burada yalnız durum ve üst veri tutulur."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .stages import ORDER, HUMAN_GATES, RunStatus, Stage, next_stage

SCHEMA_VERSION = 4   # v3: llm_calls eklendi; v4: sources.synthesis_access_level eklendi (yalnız ekleyen göç)

ACCESS_LEVELS = ("tam_metin", "yalnizca_ozet", "yalnizca_kunye")
# v4 sütunu: eski veritabanına ALTER TABLE ile de aynı tanımla eklenir.
SYNTHESIS_ACCESS_COLUMN = ("synthesis_access_level TEXT CHECK (synthesis_access_level IS NULL OR "
                           "synthesis_access_level IN ('tam_metin','yalnizca_ozet','yalnizca_kunye'))")

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS topics (
    id            INTEGER PRIMARY KEY,
    plan_day      INTEGER,                 -- 15 günlük plandaki gün (manuel koşuda NULL olabilir)
    slug          TEXT NOT NULL UNIQUE,
    title         TEXT NOT NULL,
    keywords_tr   TEXT NOT NULL DEFAULT '',
    keywords_en   TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id            INTEGER PRIMARY KEY,
    topic_id      INTEGER NOT NULL REFERENCES topics(id),
    run_date      TEXT NOT NULL,           -- YYYY-MM-DD, Europe/Istanbul
    status        TEXT NOT NULL,
    stage         TEXT,                    -- son TAMAMLANAN aşama
    work_dir      TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    error         TEXT,
    UNIQUE (topic_id, run_date)
);

CREATE TABLE IF NOT EXISTS stage_log (
    id            INTEGER PRIMARY KEY,
    run_id        INTEGER NOT NULL REFERENCES runs(id),
    stage         TEXT NOT NULL,
    event         TEXT NOT NULL,           -- started / completed / failed / waiting_human
    note          TEXT,
    at            TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sources (
    id                    INTEGER PRIMARY KEY,
    run_id                INTEGER NOT NULL REFERENCES runs(id),
    candidate_code        TEXT,                         -- A01, A02 ...
    title                 TEXT NOT NULL,
    authors_json          TEXT NOT NULL DEFAULT '[]',
    year                  INTEGER,
    venue                 TEXT,
    doi                   TEXT,
    url                   TEXT,
    language              TEXT,
    origin                TEXT,                         -- hangi dizinden geldi (openalex, dergipark, manuel...)
    access_level          TEXT NOT NULL DEFAULT 'yalnizca_kunye'
                          CHECK (access_level IN ('tam_metin','yalnizca_ozet','yalnizca_kunye')),
    -- v4: sentezde KULLANILAN erişim düzeyi (work/<run>/kaynaklar.json 'erisim_duzeyi'); NULL = sentez paketinde yok.
    -- access_level keşif/check-pages/assess anındaki erişilebilirliktir ve bundan ayrı tutulur.
    synthesis_access_level TEXT CHECK (synthesis_access_level IS NULL OR
                          synthesis_access_level IN ('tam_metin','yalnizca_ozet','yalnizca_kunye')),
    peer_review_status    TEXT NOT NULL DEFAULT 'belirsiz'
                          CHECK (peer_review_status IN ('dogrulandi','dolayli','belirsiz','hayir')),
    peer_review_evidence  TEXT,                         -- DOI kanıt sayılmaz
    oa_url                TEXT,
    access_note           TEXT,
    is_review_or_meta     INTEGER NOT NULL DEFAULT 0,
    screening             TEXT CHECK (screening IN ('dahil','haric','insana_sor')),
    screening_reason      TEXT,
    suspicious            INTEGER NOT NULL DEFAULT 0,
    raw_path              TEXT,
    raw_sha256            TEXT,
    created_at            TEXT NOT NULL,
    UNIQUE (run_id, candidate_code)
);

CREATE TABLE IF NOT EXISTS claims (
    id            INTEGER PRIMARY KEY,
    run_id        INTEGER NOT NULL REFERENCES runs(id),
    source_id     INTEGER REFERENCES sources(id),
    claim         TEXT NOT NULL,
    locator       TEXT,                    -- "s. 12", "Bölüm 4.2", "özet"
    audit_status  TEXT NOT NULL DEFAULT 'beklemede'
                  CHECK (audit_status IN ('beklemede','dogrulandi','desteksiz','duzeltildi'))
);

CREATE TABLE IF NOT EXISTS audits (
    id            INTEGER PRIMARY KEY,
    run_id        INTEGER NOT NULL REFERENCES runs(id),
    round         INTEGER NOT NULL,
    verdict       TEXT NOT NULL CHECK (verdict IN ('gecti','duzeltme','basarisiz')),
    report_path   TEXT NOT NULL,
    at            TEXT NOT NULL
);

-- v3: model çağrı defteri ve bütçe rezervasyonları. Tutarlar mikro-USD (1 USD = 1 000 000) tam sayıdır.
-- Bütçeden düşülen tutar: reddedildi -> 0; tamamlandi -> gercek; diğer durumlar -> gercek varsa o, yoksa tahmini üst sınır.
CREATE TABLE IF NOT EXISTS llm_calls (
    id                    INTEGER PRIMARY KEY,
    run_id                INTEGER REFERENCES runs(id),
    provider              TEXT NOT NULL,
    model                 TEXT NOT NULL,
    role                  TEXT,
    created_at            TEXT NOT NULL,           -- UTC ISO 8601
    updated_at            TEXT NOT NULL,
    period_day            TEXT NOT NULL,           -- UTC YYYY-MM-DD
    period_month          TEXT NOT NULL,           -- UTC YYYY-MM
    estimated_max_micro_usd INTEGER NOT NULL CHECK (estimated_max_micro_usd >= 0),
    input_tokens_max      INTEGER,
    output_tokens_max     INTEGER,
    pricing_snapshot      TEXT,                    -- rezervasyon anındaki birim fiyatlar (JSON)
    prompt_tokens         INTEGER,
    completion_tokens     INTEGER,
    actual_micro_usd      INTEGER CHECK (actual_micro_usd IS NULL OR actual_micro_usd >= 0),
    cost_source           TEXT CHECK (cost_source IS NULL OR cost_source IN ('saglayici','fiyat_hesabi')),
    status                TEXT NOT NULL CHECK (status IN ('rezerve','tamamlandi','reddedildi','basarisiz','maliyet_belirsiz')),
    reason                TEXT
);
CREATE INDEX IF NOT EXISTS ix_llm_calls_month ON llm_calls(period_month);
CREATE INDEX IF NOT EXISTS ix_llm_calls_run ON llm_calls(run_id);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path: Path, read_only: bool = False) -> sqlite3.Connection:
    if read_only:
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    else:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def session(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(conn: sqlite3.Connection) -> None:
    has_meta = conn.execute("SELECT 1 FROM sqlite_master WHERE name='meta'").fetchone()
    if has_meta:
        row = conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        if row and int(row["value"]) == 1:
            # v1 -> v2: sources tablosu yeniden kurulur (yalnız boşsa; veri kaybı olmaz)
            n = conn.execute("SELECT COUNT(*) n FROM sources").fetchone()["n"]
            if n:
                raise RuntimeError("v1 sources tablosu boş değil; elle göç gerekli.")
            conn.execute("DROP TABLE sources")
            conn.execute("UPDATE meta SET value=? WHERE key='schema_version'", (str(SCHEMA_VERSION),))
    conn.executescript(SCHEMA)
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),)
    )
    # v2 -> v3: yalnız llm_calls tablosu eklenir (yukarıdaki SCHEMA); mevcut tablolara ve verilere dokunulmaz.
    # v3 -> v4: sources tablosuna boş (NULL) synthesis_access_level sütunu eklenir; mevcut satırlar değişmez.
    ensure_synthesis_access_column(conn)
    conn.execute("UPDATE meta SET value=? WHERE key='schema_version' AND CAST(value AS INTEGER) < ?",
                 (str(SCHEMA_VERSION), SCHEMA_VERSION))


def sync_candidates(conn, run_id: int, cands: list[dict], eleme: dict[str, dict] | None = None) -> int:
    """work/<run>/adaylar.json içeriğini sources tablosuna yansıtır (idempotent)."""
    import json as _json
    eleme = eleme or {}
    for c in cands:
        e = eleme.get(c["aday_no"], {})
        conn.execute(
            """INSERT INTO sources(run_id, candidate_code, title, authors_json, year, venue, doi, url, language,
                   origin, access_level, peer_review_status, peer_review_evidence, oa_url, access_note,
                   is_review_or_meta, screening, screening_reason, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(run_id, candidate_code) DO UPDATE SET
                   access_level=excluded.access_level, peer_review_status=excluded.peer_review_status,
                   peer_review_evidence=excluded.peer_review_evidence, oa_url=excluded.oa_url,
                   access_note=excluded.access_note, screening=excluded.screening,
                   screening_reason=excluded.screening_reason, is_review_or_meta=excluded.is_review_or_meta""",
            (run_id, c["aday_no"], c.get("title") or "", _json.dumps(c.get("authors", []), ensure_ascii=False),
             c.get("year"), c.get("venue"), c.get("doi"), c.get("landing_url"), c.get("language"),
             ",".join(sorted({f["sorgu"] for f in c.get("found_via", [])})),
             c.get("access_level", "yalnizca_kunye"), c.get("peer_review_status", "belirsiz"),
             c.get("peer_review_evidence"), c.get("oa_pdf_url") or c.get("oa_url"), c.get("access_note"),
             1 if e.get("derleme") else 0, e.get("karar"), e.get("gerekce"), now_iso()),
        )
    return len(cands)


def ensure_synthesis_access_column(conn: sqlite3.Connection) -> bool:
    """v4 sütunu yoksa ekler ve schema_version'u aynı işlemde 4'e çeker (geriye uyumlu, idempotent; sütun
    önceden eklenmiş ama sürüm geride kalmışsa yalnız sürümü düzeltir). Kalıcılık çağıranın commit'ine bağlıdır.
    Sütun eklendiyse True."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(sources)")}
    if not cols:
        return False
    added = "synthesis_access_level" not in cols
    if added:
        if not conn.in_transaction:                      # DDL + sürüm kaydı tek işlemde; yazma kilidi önce alınır
            conn.execute("BEGIN IMMEDIATE")
        # kilit altında yeniden bak: eşzamanlı bir yazıcı göçü az önce tamamlamış olabilir
        added = "synthesis_access_level" not in {r[1] for r in conn.execute("PRAGMA table_info(sources)")}
    if added:
        conn.execute(f"ALTER TABLE sources ADD COLUMN {SYNTHESIS_ACCESS_COLUMN}")
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone():
        # yalnız v3 -> v4; daha eski şema (ör. llm_calls'sız v2) init_db ile tamamlanmadan v4 sayılmaz
        conn.execute("UPDATE meta SET value=? WHERE key='schema_version' AND CAST(value AS INTEGER) = ?",
                     (str(SCHEMA_VERSION), SCHEMA_VERSION - 1))
    return added


class PackageFormatError(ValueError):
    """kaynaklar.json sentez paketi biçiminde değil (ör. eski/boş yer tutucu); eşitleme yapılmadı."""


@dataclass
class AccessSync:
    run_id: int
    path: Path
    changed: list[tuple[str, str | None, str | None]] = field(default_factory=list)   # (aday, eski, yeni)
    unchanged: int = 0
    unknown: list[str] = field(default_factory=list)      # pakette var, sources'ta yok (eklenmez)


def synthesis_package_path(work_dir: Path) -> tuple[Path, str | None, str]:
    """Sentezin dayandığı kaynaklar.json: (yol, beklenen SHA-256 | None, açıklama).

    work/<koşu>/denetim_manifest.json varsa denetlenip yayımlanan paket odur; ancak yalnız manifest bu koşunun
    denetim.md'sine bağlıysa (yayın kapısıyla aynı kontrol: audit_export.verify_audit_binding) kabul edilir.
    Bağ kurulamazsa ValueError (kök dosyaya sessizce düşülmez). Manifest yoksa work/<koşu>/kaynaklar.json."""
    import json as _json
    from .audit_export import verify_audit_binding
    work = Path(work_dir)
    man_path = work / "denetim_manifest.json"
    try:                                                 # yalnız "gerçekten yok" köke gider; izin hatası köke düşmez
        man_path.stat()
    except FileNotFoundError:
        return work / "kaynaklar.json", None, "koşu kaynaklar.json"
    except OSError as exc:
        raise ValueError(f"{man_path} okunamadı: {exc.__class__.__name__}") from None
    try:
        report = (work / "denetim.md").read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"denetim.md okunamadı ({exc.__class__.__name__}); manifest koşuya bağlanamaz.") from None
    try:
        errors, man_bytes = verify_audit_binding(work, report)
    except OSError as exc:                               # paket/metin okunamadı: koşu bazında hata
        raise ValueError(f"denetim bağı doğrulanamadı: {exc.__class__.__name__}: {exc}") from None
    if errors:
        raise ValueError("denetim manifesti koşunun denetim raporuna bağlı değil: " + "; ".join(errors))
    man = _json.loads(man_bytes.decode("utf-8"))         # bağ kontrolü bu baytları zaten ayrıştırdı
    return Path(man["paket_klasoru"]) / "kaynaklar.json", man["kaynaklar_json_sha256"], "denetim manifestindeki paket"


def read_package_access(path: Path, expected_sha256: str | None = None) -> dict[str, str | None]:
    """kaynaklar.json -> {aday_no: erisim_duzeyi | None}. Sentez paketi kurallarıyla (synthesis.build_synthesis_task)
    aynı doğrulama: geçerli ve yinelenmeyen kimlik, bilinen durum; dahil kaynakta geçerli erişim düzeyi zorunlu,
    hariç kaynak None (sentezde kullanılmadı).

    expected_sha256 verilirse dosya tek kez okunur ve AYNI baytların hash'i eşleşmezse ValueError (denetlenen paket
    değişmiş). Paket biçiminde değilse PackageFormatError; kurala aykırı girdi varsa ValueError (hiçbir şey yazılmaz)."""
    import hashlib
    import json as _json
    from .synthesis import EXCLUDED, ID_RX, INCLUDED
    try:
        body = Path(path).read_bytes()
    except FileNotFoundError:
        if expected_sha256 is not None:
            raise ValueError(f"{path} yok (denetim manifestindeki paket).") from None
        raise PackageFormatError(f"{path} yok.") from None
    except OSError as exc:                               # dizin, izin vb.: koşu bazında hata, toplu işi kesmez
        raise ValueError(f"{path} okunamadı: {exc.__class__.__name__}") from None
    if expected_sha256 is not None and hashlib.sha256(body).hexdigest() != expected_sha256.lower():
        raise ValueError(f"{path}: SHA-256 denetim manifestiyle eşleşmiyor; denetlenen paket değişmiş.")
    try:
        doc = _json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, _json.JSONDecodeError) as exc:
        raise PackageFormatError(f"{path} okunamadı: {exc.__class__.__name__}") from None
    items = doc.get("kaynaklar") if isinstance(doc, dict) else None
    if not isinstance(items, list) or not items:
        raise PackageFormatError(f"{path} içinde boş olmayan 'kaynaklar' listesi yok.")
    out: dict[str, str | None] = {}
    for e in items:
        sid = e.get("aday_no") if isinstance(e, dict) else None
        if not isinstance(sid, str) or not ID_RX.fullmatch(sid):
            raise ValueError(f"{path}: geçersiz kaynak kimliği: {sid!r}")
        if sid in out:
            raise ValueError(f"{path}: yinelenen kaynak kimliği: {sid}")
        durum, lvl = e.get("durum"), e.get("erisim_duzeyi")
        if not isinstance(durum, str):
            raise ValueError(f"{path}: {sid} için durum metin değil: {durum!r}")
        if durum in EXCLUDED:
            out[sid] = None
        elif durum in INCLUDED:
            if lvl not in ACCESS_LEVELS:
                raise ValueError(f"{path}: {sid} için geçersiz erisim_duzeyi: {lvl!r}")
            out[sid] = lvl
        else:
            raise ValueError(f"{path}: {sid} için bilinmeyen durum {durum!r}; dahil/hariç belirsiz.")
    return out


def sync_synthesis_access(conn, run_id: int, path: Path, dry_run: bool = False,
                          expected_sha256: str | None = None) -> AccessSync:
    """Paketteki son erişim düzeyini sources.synthesis_access_level'e yansıtır (ağsız, idempotent).

    Paket önce bütünüyle doğrulanır; hata varsa hiçbir şey (şema dahil) yazılmaz. Koşunun pakette olmayan veya
    hariç kaynakları NULL olur. access_level'e dokunulmaz; sources'ta olmayan dahil aday eklenmez, yalnız
    raporlanır. dry_run=True ise hiçbir şey yazılmaz (salt okunur bağlantıyla da çalışır)."""
    levels = read_package_access(path, expected_sha256)
    if dry_run:
        has_col = "synthesis_access_level" in {r[1] for r in conn.execute("PRAGMA table_info(sources)")}
    else:
        ensure_synthesis_access_column(conn)
        has_col = True
    col = "synthesis_access_level" if has_col else "NULL AS synthesis_access_level"
    res = AccessSync(run_id, Path(path))
    rows = conn.execute(f"SELECT id, candidate_code, {col} FROM sources WHERE run_id=?", (run_id,)).fetchall()
    known = set()
    for r in rows:
        code = r["candidate_code"]
        known.add(code)
        new = levels.get(code)
        if r["synthesis_access_level"] == new:
            res.unchanged += 1
            continue
        res.changed.append((code, r["synthesis_access_level"], new))
        if not dry_run:
            conn.execute("UPDATE sources SET synthesis_access_level=? WHERE id=?", (new, r["id"]))
    res.unknown = sorted(sid for sid, lvl in levels.items() if lvl is not None and sid not in known)
    return res


def upsert_topic(conn, slug: str, title: str, kw_tr: str = "", kw_en: str = "",
                 plan_day: int | None = None) -> int:
    row = conn.execute("SELECT id FROM topics WHERE slug=?", (slug,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(
        "INSERT INTO topics(plan_day, slug, title, keywords_tr, keywords_en, created_at) VALUES (?,?,?,?,?,?)",
        (plan_day, slug, title, kw_tr, kw_en, now_iso()),
    )
    return cur.lastrowid


def create_run(conn, topic_id: int, run_date: str, work_dir: Path) -> int:
    """Aynı konu+tarih için ikinci koşu açılmaz (idempotent)."""
    row = conn.execute(
        "SELECT id FROM runs WHERE topic_id=? AND run_date=?", (topic_id, run_date)
    ).fetchone()
    if row:
        return row["id"]
    ts = now_iso()
    cur = conn.execute(
        "INSERT INTO runs(topic_id, run_date, status, stage, work_dir, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?)",
        (topic_id, run_date, RunStatus.PENDING, None, str(work_dir), ts, ts),
    )
    return cur.lastrowid


def log_stage(conn, run_id: int, stage: Stage, event: str, note: str | None = None) -> None:
    conn.execute(
        "INSERT INTO stage_log(run_id, stage, event, note, at) VALUES (?,?,?,?,?)",
        (run_id, stage, event, note, now_iso()),
    )


def complete_stage(conn, run_id: int, stage: Stage, note: str | None = None) -> None:
    """Aşamayı tamamlandı say. Yalnız sıradaki aşama tamamlanabilir (atlama yok)."""
    run = conn.execute("SELECT stage FROM runs WHERE id=?", (run_id,)).fetchone()
    if run is None:
        raise ValueError(f"Koşu bulunamadı: {run_id}")
    current = Stage(run["stage"]) if run["stage"] else None
    expected = next_stage(current)
    if stage != expected:
        raise ValueError(f"Aşama sırası ihlali: beklenen {expected}, gelen {stage}")
    status = RunStatus.DONE if stage == ORDER[-1] else RunStatus.RUNNING
    following = next_stage(stage)
    if following in HUMAN_GATES:
        status = RunStatus.WAITING_HUMAN
    conn.execute(
        "UPDATE runs SET stage=?, status=?, updated_at=?, error=NULL WHERE id=?",
        (stage, status, now_iso(), run_id),
    )
    log_stage(conn, run_id, stage, "completed", note)


def reopen_run(conn, run_id: int, target: Stage, reason: str) -> None:
    """Son tamamlanan aşamayı geriye alır; yalnız insan onayından önce ve gerekçeyle. Kayıt stage_log'a yazılır."""
    if not reason.strip():
        raise ValueError("Gerekçe zorunlu.")
    run = conn.execute("SELECT stage FROM runs WHERE id=?", (run_id,)).fetchone()
    if run is None:
        raise ValueError(f"Koşu bulunamadı: {run_id}")
    current = Stage(run["stage"]) if run["stage"] else None
    gate = ORDER.index(Stage.APPROVED)
    if current is None or ORDER.index(current) >= gate:
        raise ValueError(f"Geri açma yalnız onaydan önce yapılır (şu an: {current}).")
    if ORDER.index(target) >= ORDER.index(current):
        raise ValueError(f"Hedef aşama ({target}) şimdiki aşamadan ({current}) önce olmalı.")
    conn.execute("UPDATE runs SET stage=?, status=?, updated_at=?, error=NULL WHERE id=?",
                 (target, RunStatus.RUNNING, now_iso(), run_id))
    log_stage(conn, run_id, current, "reopened", f"{current} -> {target}: {reason}")


def set_run_title(conn, run_id: int, title: str, reason: str) -> str:
    """Koşunun konu başlığını değiştirir (kimlik/slug/klasör değişmez); eski→yeni ve gerekçe stage_log'a yazılır.
    Başlık konu kaydındadır: konu başka koşularla paylaşılıyorsa hiçbir şey yazılmadan reddedilir.
    Tüm denetimler yazmadan önce yapılır; güncelleme ve kayıt çağıranın tek işleminde (db.session) birlikte
    commit/rollback olur. Döner: eski başlık."""
    title, reason = title.strip(), reason.strip()
    if not reason:
        raise ValueError("Gerekçe zorunlu.")
    if not title or "\n" in title or len(title) > 300:
        raise ValueError("Başlık boş olmayan, tek satırlık ve en fazla 300 karakterlik metin olmalı.")
    run = conn.execute("SELECT r.stage, r.topic_id, t.title FROM runs r JOIN topics t ON t.id=r.topic_id "
                       "WHERE r.id=?", (run_id,)).fetchone()
    if run is None:
        raise ValueError(f"Koşu bulunamadı: {run_id}")
    if run["title"] == title:
        raise ValueError("Yeni başlık mevcut başlıkla aynı.")
    shared = conn.execute("SELECT COUNT(*) FROM runs WHERE topic_id=?", (run["topic_id"],)).fetchone()[0]
    if shared > 1:
        raise ValueError(f"Konu başlığı {shared} koşu tarafından paylaşılıyor; yalnız bu koşu güncellenemez, "
                         "hiçbir şey değiştirilmedi.")
    conn.execute("UPDATE topics SET title=? WHERE id=?", (title, run["topic_id"]))
    conn.execute("UPDATE runs SET updated_at=? WHERE id=?", (now_iso(), run_id))
    log_stage(conn, run_id, run["stage"] or Stage.PLANNED, "title_changed",
              f"{run['title']!r} -> {title!r}: {reason}")
    return run["title"]


def fail_run(conn, run_id: int, stage: Stage, error: str) -> None:
    conn.execute(
        "UPDATE runs SET status=?, updated_at=?, error=? WHERE id=?",
        (RunStatus.FAILED, now_iso(), error, run_id),
    )
    log_stage(conn, run_id, stage, "failed", error)


IPTAL_ONEKI = "Kullanıcı iptali: "


def cancel_run(conn, run_id: int, reason: str) -> None:
    """Koşuyu kullanıcı kararıyla kapatır: status=failed, error='Kullanıcı iptali: ...'. Hiçbir dosya, aşama kaydı
    veya ham veri silinmez; tamamlanmış (done) veya zaten kapatılmış koşu iptal edilmez."""
    reason = (reason or "").strip()
    if len(reason) < 5:
        raise ValueError("İptal gerekçesi en az 5 karakter olmalı.")
    run = conn.execute("SELECT status, stage FROM runs WHERE id=?", (run_id,)).fetchone()
    if run is None:
        raise ValueError(f"Koşu bulunamadı: {run_id}")
    if run["status"] in (RunStatus.DONE, RunStatus.FAILED):
        raise ValueError(f"Koşu #{run_id} '{run['status']}' durumunda; iptal edilmedi.")
    fail_run(conn, run_id, run["stage"] or Stage.PLANNED, IPTAL_ONEKI + reason)


def is_cancelled(error) -> bool:
    return isinstance(error, str) and error.startswith(IPTAL_ONEKI)


def unfinished_runs(conn) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT r.*, t.title, t.slug FROM runs r JOIN topics t ON t.id=r.topic_id "
        "WHERE r.status NOT IN (?) ORDER BY r.run_date, r.id",
        (RunStatus.DONE,),
    ).fetchall()
