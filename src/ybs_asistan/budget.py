"""Model çağrısı bütçe koruması ve kalıcı çağrı defteri (v1). Ağ çağrısı yapmaz; sağlayıcıdan bağımsızdır.

Akış (her ücretli çağrı için zorunlu):
    r = reserve(conn, cfg, run_id=..., provider=..., model=..., input_tokens_max=..., output_tokens_max=...)
    ... sağlayıcı çağrısı ...
    complete(conn, r.call_id, prompt_tokens=..., completion_tokens=..., reported_cost_usd=...)   # veya
    fail(conn, r.call_id, reason=...)

Kurallar:
- Tutarlar mikro-USD tam sayı olarak saklanır; hesaplar Decimal ile yapılır, tahmin yukarı yuvarlanır.
- allow_paid_calls kapalıysa, herhangi bir limit 0/eksikse, model fiyatı tanımlı değilse veya tahmini üst maliyet
  koşu/gün/ay limitini aşacaksa çağrı reddedilir ve deftere "reddedildi" olarak yazılır.
- Rezervasyon BEGIN IMMEDIATE işlemi içinde yapılır: eşzamanlı rezervasyonlar sıraya girer ve toplamı aşamaz.
- Bütçeden düşülen tutar: reddedildi -> 0; tamamlandi -> gerçekleşen; rezerve/basarisiz/maliyet_belirsiz ->
  gerçekleşen biliniyorsa o, yoksa tahmini üst sınır. Başarısız veya belirsiz çağrının maliyeti sıfırlanmaz.
- Kullanım ve maliyet bilgisi gelmezse çağrı "maliyet_belirsiz" olur; block_on_unknown_cost açıkken yeni ücretli
  çağrı başlatılmaz (güvenli duruş).
- Kesin maliyet gerektiren çağrılar, belirsiz transport sonucu ve rezervasyon aşımı meta tablosunda kalıcı
  alarm oluşturur; bu alarm ayarlardan bağımsız olarak tüm yeni ücretli rezervasyonları durdurur.
- Günlük/aylık dönemler UTC'ye göre hesaplanır.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from typing import Callable



MICRO = Decimal(1_000_000)
MTOK = Decimal(1_000_000)
OPEN_STATES = ("rezerve", "basarisiz", "maliyet_belirsiz")
CHARGE_SQL = ("CASE status WHEN 'reddedildi' THEN 0 WHEN 'tamamlandi' THEN COALESCE(actual_micro_usd, estimated_max_micro_usd) "
              "ELSE COALESCE(actual_micro_usd, estimated_max_micro_usd) END")
# Özet sınıflandırması: kesin (sağlayıcı/fiyat hesabı) maliyeti olan tamamlanmış veya başarısız çağrı "harcanan" sayılır.
KNOWN_SQL = "status IN ('tamamlandi','basarisiz') AND actual_micro_usd IS NOT NULL"


class BudgetError(RuntimeError):
    """Bütçe kapısının reddi veya geçersiz defter işlemi."""


@dataclass(frozen=True)
class Reservation:
    call_id: int
    estimated_max_micro_usd: int


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def usd(v) -> Decimal:
    """Ayardan gelen değeri Decimal'e çevirir (float ikili hata taşımasın diye str üzerinden)."""
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError):
        raise BudgetError(f"Geçersiz tutar: {v!r}") from None
    if d.is_nan() or d < 0:
        raise BudgetError(f"Geçersiz tutar: {v!r}")
    return d


def to_micro(d: Decimal) -> int:
    return int((d * MICRO).to_integral_value(rounding=ROUND_CEILING))


def fmt(micro: int | None) -> str:
    return "—" if micro is None else f"{Decimal(micro) / MICRO:.6f} USD"


def limits(cfg: dict) -> dict[str, int]:
    b = cfg.get("budget", {})
    return {k: to_micro(usd(b.get(f"max_cost_usd_per_{k}", 0))) for k in ("run", "day", "month")}


def pricing_for(cfg: dict, model: str) -> tuple[Decimal, Decimal, dict]:
    p = (cfg.get("llm", {}).get("pricing") or {}).get(model)
    if not p or "input_usd_per_mtok" not in p or "output_usd_per_mtok" not in p:
        raise BudgetError(f"'{model}' için fiyat bilgisi yok (llm.pricing). Fiyat doğrulanmadan ücretli çağrı yapılmaz.")
    pin, pout = usd(p["input_usd_per_mtok"]), usd(p["output_usd_per_mtok"])
    if pin == 0 and pout == 0 and p.get("ucretsiz") is not True:
        raise BudgetError(f"'{model}' fiyatı 0 görünüyor; ücretsiz model ise 'ucretsiz = true' açıkça yazılmalı.")
    return pin, pout, {"input_usd_per_mtok": str(pin), "output_usd_per_mtok": str(pout), "dogrulama": p.get("dogrulama")}


def estimate_micro(pin: Decimal, pout: Decimal, input_tokens: int, output_tokens: int) -> int:
    return to_micro((pin * input_tokens + pout * output_tokens) / MTOK)


def _charged(conn: sqlite3.Connection, where: str, args: tuple) -> int:
    return int(conn.execute(f"SELECT COALESCE(SUM({CHARGE_SQL}), 0) FROM llm_calls WHERE {where}", args).fetchone()[0])


@contextmanager
def _settlement(conn: sqlite3.Connection):
    """Maliyet/durum ve güvenlik alarmı, rezervasyonlarla aynı yazma kilidinde."""
    if conn.in_transaction:
        raise BudgetError('Sonuçlandırma öncesi açık DB işlemini kapatın.')
    conn.execute('BEGIN IMMEDIATE')
    try:
        yield
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def _safety_alarm(conn, call_id: int, kind: str, now: str, **details) -> None:
    # Mevcut meta tablosu: şema değişmez. Alarm kendiliğinden silinmez/eskimez.
    value = {'call_id': call_id, 'tur': kind, 'zaman': now,
             'aciklama': 'Ücretli çağrılar durduruldu; insan incelemesi gerekli.', **details}
    conn.execute('INSERT OR IGNORE INTO meta(key,value) VALUES (?,?)',
                 (f'llm_safety_block:{call_id}:{kind}', json.dumps(value, ensure_ascii=False)))


def _overrun_alarm(conn, row, actual: int, reported_cost_usd, now: str) -> None:
    if actual > row['estimated_max_micro_usd']:
        _safety_alarm(conn, row['id'], 'rezervasyon_asimi', now,
                      tahmini_ust_mikro_usd=row['estimated_max_micro_usd'],
                      gercek_mikro_usd=actual,
                      bildirilen_maliyet_usd=str(reported_cost_usd) if reported_cost_usd is not None else None)


def _insert(conn, *, run_id, provider, model, role, now: datetime, est: int, tin, tout, snapshot, status, reason=None) -> int:
    iso = now.isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO llm_calls(run_id, provider, model, role, created_at, updated_at, period_day, period_month, "
        "estimated_max_micro_usd, input_tokens_max, output_tokens_max, pricing_snapshot, status, reason) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (run_id, provider, model, role, iso, iso, now.strftime("%Y-%m-%d"), now.strftime("%Y-%m"), est, tin, tout,
         json.dumps(snapshot, ensure_ascii=False) if snapshot else None, status, reason))
    return int(cur.lastrowid)


def reserve(conn: sqlite3.Connection, cfg: dict, *, run_id: int | None, provider: str, model: str,
            input_tokens_max: int, output_tokens_max: int, role: str | None = None,
            clock: Callable[[], datetime] = utc_now) -> Reservation:
    """Ücretli çağrı öncesi zorunlu kapı. Reddederse deftere 'reddedildi' yazar ve BudgetError fırlatır."""
    if conn.in_transaction:
        conn.commit()
    now = clock().astimezone(timezone.utc)
    conn.execute("BEGIN IMMEDIATE")      # yazma kilidi: eşzamanlı rezervasyonlar sıraya girer
    try:
        est, snapshot, reason = 0, None, None
        try:
            if not cfg.get("llm", {}).get("allow_paid_calls", False):
                raise BudgetError("allow_paid_calls kapalı; ücretli çağrı yapılmaz.")
            if conn.execute("SELECT 1 FROM meta WHERE key GLOB 'llm_safety_block:*' LIMIT 1").fetchone():
                raise BudgetError('Kalıcı maliyet güvenliği blokajı var; yeni ücretli çağrı için insan incelemesi gerekli.')
            if run_id is None:
                raise BudgetError("Ücretli çağrı bir araştırma koşusuna (run_id) bağlı olmalı.")
            if min(input_tokens_max, output_tokens_max) < 0 or output_tokens_max == 0:
                raise BudgetError("Token üst sınırları geçersiz (çıktı üst sınırı > 0 olmalı).")
            lim = limits(cfg)
            zero = [k for k, v in lim.items() if v <= 0]
            if zero:
                raise BudgetError(f"Bütçe limiti 0 veya tanımsız: {', '.join(zero)}.")
            pin, pout, snapshot = pricing_for(cfg, model)
            est = estimate_micro(pin, pout, input_tokens_max, output_tokens_max)
            if cfg.get("budget", {}).get("block_on_unknown_cost", True):
                n = conn.execute("SELECT COUNT(*) FROM llm_calls WHERE status='maliyet_belirsiz'").fetchone()[0]
                if n:
                    raise BudgetError(f"Maliyeti belirsiz {n} çağrı var; çözülmeden yeni ücretli çağrı başlatılmaz.")
            used = {"run": _charged(conn, "run_id=?", (run_id,)),
                    "day": _charged(conn, "period_day=?", (now.strftime("%Y-%m-%d"),)),
                    "month": _charged(conn, "period_month=?", (now.strftime("%Y-%m"),))}
            over = [k for k in ("run", "day", "month") if used[k] + est > lim[k]]
            if over:
                names = {"run": "araştırma", "day": "günlük", "month": "aylık"}
                raise BudgetError("Tahmini üst maliyet " + fmt(est) + " limiti aşar: "
                                  + ", ".join(f"{names[k]} (kullanılan {fmt(used[k])}, limit {fmt(lim[k])})" for k in over))
        except BudgetError as exc:
            reason = str(exc)
        if reason:
            _insert(conn, run_id=run_id, provider=provider, model=model, role=role, now=now, est=est,
                    tin=input_tokens_max, tout=output_tokens_max, snapshot=snapshot, status="reddedildi", reason=reason)
            conn.commit()
            raise BudgetError(reason)
        cid = _insert(conn, run_id=run_id, provider=provider, model=model, role=role, now=now, est=est,
                      tin=input_tokens_max, tout=output_tokens_max, snapshot=snapshot, status="rezerve")
        conn.commit()
        return Reservation(cid, est)
    except BaseException:
        if conn.in_transaction:
            conn.rollback()
        raise


def _open_row(conn, call_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM llm_calls WHERE id=?", (call_id,)).fetchone()
    if row is None:
        raise BudgetError(f"Çağrı kaydı yok: {call_id}")
    if row["status"] != "rezerve":
        raise BudgetError(f"Çağrı {call_id} zaten '{row['status']}' durumunda; yeniden sonuçlandırılamaz.")
    return row


def complete(conn: sqlite3.Connection, call_id: int, *, prompt_tokens: int | None, completion_tokens: int | None,
             reported_cost_usd=None, clock: Callable[[], datetime] = utc_now,
             require_reported_cost: bool = False) -> str:
    """Çağrıyı sonuçlandırır. Sağlayıcının bildirdiği maliyet varsa o, yoksa token × rezervasyon fiyatı kullanılır.
    require_reported_cost=True ise tokenlardan maliyet türetilmez.
    Maliyet belirlenemiyorsa 'maliyet_belirsiz' olur; tahmini üst sınır düşülmeye devam eder."""
    with _settlement(conn):
        row = _open_row(conn, call_id)
        now = clock().astimezone(timezone.utc).isoformat(timespec="seconds")
        if reported_cost_usd is not None:
            actual, source = to_micro(usd(reported_cost_usd)), "saglayici"
        elif not require_reported_cost and prompt_tokens is not None and completion_tokens is not None and row["pricing_snapshot"]:
            snap = json.loads(row["pricing_snapshot"])
            actual = estimate_micro(usd(snap["input_usd_per_mtok"]), usd(snap["output_usd_per_mtok"]), prompt_tokens, completion_tokens)
            source = "fiyat_hesabi"
        else:
            conn.execute("UPDATE llm_calls SET status='maliyet_belirsiz', updated_at=?, prompt_tokens=?, completion_tokens=?, "
                         "reason=? WHERE id=?", (now, prompt_tokens, completion_tokens,
                                                 "Kullanım/maliyet bilgisi alınamadı; rezervasyon tutuluyor, insan incelemesi gerekli.", call_id))
            if require_reported_cost:
                _safety_alarm(conn, call_id, 'maliyet_belirsiz', now)
            return "maliyet_belirsiz"
        conn.execute("UPDATE llm_calls SET status='tamamlandi', updated_at=?, prompt_tokens=?, completion_tokens=?, "
                     "actual_micro_usd=?, cost_source=? WHERE id=?",
                     (now, prompt_tokens, completion_tokens, actual, source, call_id))
        _overrun_alarm(conn, row, actual, reported_cost_usd, now)
        return "tamamlandi"


def fail(conn: sqlite3.Connection, call_id: int, *, reason: str, prompt_tokens: int | None = None,
         completion_tokens: int | None = None, reported_cost_usd=None, clock: Callable[[], datetime] = utc_now,
         cost_uncertain: bool = False) -> None:
    """Başarısız çağrı; maliyet bilinmiyorsa tahmini üst sınır tutulur.
    cost_uncertain=True ve maliyet yoksa maliyet_belirsiz + kalıcı blokaj kaydedilir.
    Bildirilen gerçek maliyet rezervasyonu aşarsa ayrıca kalıcı aşım alarmı yazılır."""
    with _settlement(conn):
        row = _open_row(conn, call_id)
        now = clock().astimezone(timezone.utc).isoformat(timespec="seconds")
        actual = to_micro(usd(reported_cost_usd)) if reported_cost_usd is not None else None
        unknown = cost_uncertain and actual is None
        conn.execute("UPDATE llm_calls SET status=?, updated_at=?, reason=?, prompt_tokens=?, completion_tokens=?, "
                     "actual_micro_usd=?, cost_source=? WHERE id=?",
                     ('maliyet_belirsiz' if unknown else 'basarisiz', now, reason[:500], prompt_tokens,
                      completion_tokens, actual, "saglayici" if actual is not None else None, call_id))
        if unknown:
            _safety_alarm(conn, call_id, 'maliyet_belirsiz', now)
        if actual is not None:
            _overrun_alarm(conn, row, actual, reported_cost_usd, now)


def summary(conn: sqlite3.Connection, cfg: dict, *, clock: Callable[[], datetime] = utc_now) -> dict:
    """Salt okunur özet (UTC gün/ay). Tutarlar mikro-USD."""
    now = clock().astimezone(timezone.utc)
    lim = limits(cfg)
    out = {"utc_gun": now.strftime("%Y-%m-%d"), "utc_ay": now.strftime("%Y-%m"), "limitler": lim,
           "allow_paid_calls": bool(cfg.get("llm", {}).get("allow_paid_calls", False))}
    out['guvenlik_blokajlari'] = [json.loads(r[0]) for r in conn.execute(
        "SELECT value FROM meta WHERE key GLOB 'llm_safety_block:*' ORDER BY key")]
    for key, col, val in (("gun", "period_day", out["utc_gun"]), ("ay", "period_month", out["utc_ay"])):
        rows = conn.execute(
            f"SELECT status, COUNT(*) n, COALESCE(SUM({CHARGE_SQL}),0) charged FROM llm_calls WHERE {col}=? GROUP BY status",
            (val,)).fetchall()
        by = {r[0]: {"adet": r[1], "dusulen": int(r[2])} for r in rows}
        # Harcanan: kesin maliyeti bilinen tamamlandi/basarisiz. Tutulan: maliyeti bilinmeyen açık durumlar
        # (tahmini üst sınır). Her satır tek sınıfa girer; toplam CHARGE_SQL ile aynıdır (çift sayım yok).
        spent, held = (int(v) for v in conn.execute(
            f"SELECT COALESCE(SUM(CASE WHEN {KNOWN_SQL} THEN actual_micro_usd ELSE 0 END),0), "
            f"COALESCE(SUM(CASE WHEN status IN {OPEN_STATES} AND NOT ({KNOWN_SQL}) THEN {CHARGE_SQL} ELSE 0 END),0) "
            f"FROM llm_calls WHERE {col}=?", (val,)).fetchone())
        lim_k = lim["day" if key == "gun" else "month"]
        out[key] = {"harcanan": spent, "acik_ve_tutulan": held, "toplam_dusulen": spent + held,
                    "kalan": max(0, lim_k - spent - held), "durumlar": by}
    out["dikkat"] = [dict(r) for r in conn.execute(
        "SELECT id, run_id, provider, model, status, created_at, estimated_max_micro_usd, actual_micro_usd FROM llm_calls "
        "WHERE status IN ('basarisiz','maliyet_belirsiz','rezerve') ORDER BY id DESC LIMIT 20").fetchall()]
    return out
