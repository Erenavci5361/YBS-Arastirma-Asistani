"""Kontrollü sentez çalıştırma: doğrulanmış manifest -> (plan | tek sağlayıcı çağrısı) -> yapısal atıf denetimi.

Kurallar:
- Varsayılan yalnız plan: DB açılmaz, sağlayıcı oluşturulmaz, anahtar okunmaz, dosya yazılmaz.
- Gerçek çalışma: ayrı açık seçenek + etkileşimli onay. allow_paid_calls ayarı bellekte bile açılmaz;
  ayar kapalıysa get_provider reddeder.
- DB yalnız var olan dosyadan açılır; init_db/göç çalıştırılmaz (v3 defteri yoksa sağlayıcı reddeder).
- Çıktı koşu klasöründe YENİ bir alt dizine yazılır (sağlayıcı çıktıyı koşu çalışma alanında ister);
  mevcut sentezlerin üzerine yazılmaz. Tek çağrı; yeniden deneme yok.
- Atıf denetimi başarısızsa çıktı 'inceleme gereken taslak' olarak korunur.
- Yayınlama veya aşama ilerletme yapılmaz.
"""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from . import budget, db, tokencheck
from .providers import ProviderError, get_provider
from .providers.base import Role
from .providers.openrouter import REJECTED_SUFFIX, TRUNCATED_SUFFIX, chat_messages
from .synthesis import check_citations, load_verified_packet

ONAY = "EVET TEK SENTEZ CAGRISI"
OUT_PARENT = "sentez_calismalari"
NAME_RX = re.compile(r"[A-Za-z0-9_.-]{1,80}")
# Windows ayrılmış aygıt adları (uzantılı biçimleri de: "nul.txt") ve sonda nokta (Windows siler; "c1." == "c1").
WIN_RESERVED_RX = re.compile(r"(?i)(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(\..*)?")

# Çıkış kodları
OK, ATIF_BASARISIZ, GIRIS_HATASI, PAKET_DEGISMIS, SAGLAYICI_BASARISIZ = 0, 1, 2, 3, 4


def plan(settings, pk, out_dir: Path) -> dict:
    llm = settings.llm
    model = llm.get("roles", {}).get(str(Role.SYNTHESIZER), {}).get("model", "")
    price = (llm.get("pricing") or {}).get(model) or {}
    ctx, mx = price.get("context_window_tokens"), llm.get("max_tokens")
    est = None
    try:
        if model and isinstance(ctx, int) and isinstance(mx, int):
            pin, pout, _ = budget.pricing_for(settings.raw, model)
            est = budget.estimate_micro(pin, pout, ctx, mx)
    except budget.BudgetError:
        est = None
    check = tokencheck.gate(llm, model, chat_messages(pk.task), max_tokens=mx, context=ctx)
    return {"saglayici": llm.get("provider", "manual"), "allow_paid_calls": bool(llm.get("allow_paid_calls")),
            "model": model or None, "max_tokens": mx, "timeout_seconds": llm.get("timeout_seconds"),
            "baglam_token_siniri": ctx, "tahmini_ust_rezervasyon_mikro_usd": est,
            "token_kontrolu": check.as_dict(),
            "istem_karakter": len(pk.task.system) + len(pk.task.user),
            "kaynaklar": {k: v.access for k, v in pk.sources.items()}, "cikti_dizini": str(out_dir)}


def _out_dir(run: Path, name: str | None) -> Path:
    name = name or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if (not NAME_RX.fullmatch(name) or name in {".", ".."} or name.endswith(".")
            or WIN_RESERVED_RX.fullmatch(name)):
        raise ValueError("Geçersiz çıktı adı.")
    return run / OUT_PARENT / name


def _ledger_rows(conn, after_id: int, run_id: int) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT id, status, estimated_max_micro_usd, actual_micro_usd, cost_source, prompt_tokens, completion_tokens "
        "FROM llm_calls WHERE id > ? AND run_id = ? ORDER BY id", (after_id, run_id))]


def execute(settings, manifest: Path, *, real: bool, name: str | None = None, confirm=input, echo=print) -> int:
    from .synthesis import PacketChangedError, PacketError
    try:
        pk = load_verified_packet(manifest, allowed_root=settings.paths.work)
    except PacketChangedError as exc:
        echo(f"PAKET DEĞİŞMİŞ: {exc}")
        return PAKET_DEGISMIS
    except PacketError as exc:
        echo(f"Manifest/paket hatası: {exc}")
        return GIRIS_HATASI
    run = pk.task.output_path.parent
    try:
        out = _out_dir(run, name)
    except ValueError as exc:
        echo(str(exc))
        return GIRIS_HATASI
    p = plan(settings, pk, out)
    echo("Çağrı planı:\n" + json.dumps(p, ensure_ascii=False, indent=2))
    tc = p["token_kontrolu"]
    echo(f"Token/bağlam kontrolü: {'GEÇTİ' if tc['ok'] else 'GEÇMEDİ'} — {tc['gerekce']}")
    echo("Not: Karakter sayısı token sayısı olarak kullanılmaz; bütçe rezervasyonu bağlam sınırının tamamını "
         "girdi olarak tutar.")
    if out.exists():
        echo(f"Çıktı dizini zaten var; üzerine yazılmaz: {out}")
        return GIRIS_HATASI
    if not real:
        echo("Yalnız plan gösterildi; çağrı yapılmadı, dosya yazılmadı. Gerçek çalışma için --gercek gerekir.")
        return OK

    if not tc["ok"]:
        echo("Gerçek gönderim kapalı: token/bağlam ön kontrolü doğrulanamadı veya sınır aşılıyor. "
             "Anahtar okunmadı; DB, bütçe rezervasyonu, istek kilidi ve çıktı dizini oluşturulmadı.")
        return GIRIS_HATASI
    if settings.llm.get("provider") != "openrouter":
        echo("Gerçek çalışma yalnız openrouter sağlayıcısıyla desteklenir; manuel akış için synthesis-export kullanın.")
        return GIRIS_HATASI
    dbp = settings.paths.state_db
    if not dbp.exists():
        echo("Durum veritabanı yok; init_db/göç bu komutta çalıştırılmaz.")
        return GIRIS_HATASI
    try:
        conn = db.connect(dbp)
    except sqlite3.Error as exc:
        echo(f"Durum veritabanı açılamadı ({exc.__class__.__name__}); çağrı yapılmadı.")
        return GIRIS_HATASI
    try:
        return _execute_db(settings, conn, pk, p, run, out, confirm, echo)
    except sqlite3.Error as exc:                          # beklenmeyen DB hatası: çağrı öncesi güvenli duruş
        echo(f"Beklenmeyen veritabanı hatası ({exc.__class__.__name__}); işlem durduruldu. "
             "Çıktı dizini oluşmuşsa rapor.json'a bakın; DB/defter elle incelenmeli.")
        return GIRIS_HATASI
    finally:
        conn.close()


def _execute_db(settings, conn, pk, p, run, out, confirm, echo) -> int:
    row = next((r for r in conn.execute("SELECT id, work_dir FROM runs")
                if Path(r["work_dir"]).resolve() == run), None)
    if row is None:
        echo("Bu koşu klasörü veritabanındaki hiçbir koşuyla eşleşmiyor.")
        return GIRIS_HATASI
    run_id = int(row["id"])
    try:
        prov = get_provider(settings.llm, conn=conn, budget_cfg=settings.raw, run_id=run_id)
    except ProviderError as exc:                      # allow_paid_calls=false burada durdurur
        echo(f"Sağlayıcı başlatılmadı: {exc}")
        return GIRIS_HATASI
    if confirm(f"Tek ücretli sentez çağrısı için '{ONAY}' yazın: ").strip() != ONAY:
        echo("Onay verilmedi; çağrı yapılmadı.")
        return GIRIS_HATASI
    try:
        last = conn.execute("SELECT COALESCE(MAX(id), 0) FROM llm_calls").fetchone()[0]
    except sqlite3.Error:
        echo("v3 çağrı defteri yok; otomatik göç yapılmaz.")
        return GIRIS_HATASI
    out.mkdir(parents=True, exist_ok=False)
    task = replace(pk.task, output_path=out / "sentez.md")
    rapor = {"plan": p, "baslangic_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "yayinlama_veya_asama_ilerletme": "yapılmadı"}
    try:
        res = prov.run(task, out)
        rapor["saglayici"] = {"basarili": res.status == "completed", "durum": res.status, "not": res.note}
    except (ProviderError, budget.BudgetError) as exc:
        rapor["saglayici"] = {"basarili": False, "hata": str(exc)[:500]}
    except sqlite3.Error as exc:                      # defter/durum yazımı başarısız: sonuç belirsiz
        rapor["saglayici"] = {"basarili": False,
                              "hata": f"Beklenmeyen veritabanı hatası ({exc.__class__.__name__}); maliyet "
                                      "kaydı eksik olabilir, insan incelemesi gerekli."}
    try:
        rapor["maliyet_defteri"] = _ledger_rows(conn, last, run_id)
    except sqlite3.Error as exc:
        rapor["maliyet_defteri"] = []
        rapor["maliyet_defteri_hatasi"] = f"Defter okunamadı ({exc.__class__.__name__}); maliyet BİLİNMİYOR."
    ok_provider = rapor["saglayici"]["basarili"] and task.output_path.exists()
    code = SAGLAYICI_BASARISIZ
    if ok_provider:
        rep = check_citations(task.output_path.read_text(encoding="utf-8"), pk)
        rapor["atif_denetimi"] = {"gecti": rep.ok, "hatalar": rep.errors, "atiflanan": sorted(rep.cited),
                                  "atiflanmayan": sorted(rep.uncited), "not": rep.note}
        rapor["cikti_durumu"] = "yapisal_denetimden_gecti" if rep.ok else "INCELEME_GEREKEN_TASLAK"
        code = OK if rep.ok else ATIF_BASARISIZ
    else:
        rapor["atif_denetimi"] = None
        rapor["cikti_durumu"] = "cikti_yok"
    # İnceleme taslakları (sentez çıktısı DEĞİL; atıf denetimi çalıştırılmaz, metin yazdırılmaz).
    rapor["inceleme_taslagi"] = None
    if not ok_provider:
        for suffix, durum in ((TRUNCATED_SUFFIX, "KESIK_TASLAK_INCELEME_GEREKIR"),
                              (REJECTED_SUFFIX, "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR")):
            draft = out / ("sentez" + suffix)
            if draft.is_file():
                rapor["inceleme_taslagi"], rapor["cikti_durumu"] = draft.name, durum
                break
    with (out / "rapor.json").open("x", encoding="utf-8") as fh:
        json.dump(rapor, fh, ensure_ascii=False, indent=2)
    _echo_report(rapor, out, echo)
    return code


def _echo_report(r: dict, out: Path, echo) -> None:
    s = r["saglayici"]
    echo(f"Sağlayıcı: {'BAŞARILI' if s['basarili'] else 'BAŞARISIZ'} — {s.get('durum') or s.get('hata')}")
    rows = r["maliyet_defteri"]
    if r.get("maliyet_defteri_hatasi"):
        echo("Maliyet: " + r["maliyet_defteri_hatasi"])
    elif not rows:
        echo("Maliyet: defterde bu çalışmaya ait kayıt yok (çağrı öncesi reddedildi).")
    for c in rows:
        act = c["actual_micro_usd"]
        if c["status"] == "reddedildi":
            echo(f"Maliyet: çağrı {c['id']} bütçe kapısında reddedildi; HTTP isteği yapılmadı, bütçeden düşülmedi.")
            continue
        echo(f"Maliyet: çağrı {c['id']} {c['status']}; gerçek "
             f"{budget.fmt(act) if act is not None else 'BİLİNMİYOR (sıfır sayılmaz)'}; "
             f"tutulan üst sınır {budget.fmt(c['estimated_max_micro_usd'])}")
    a = r["atif_denetimi"]
    if r.get("inceleme_taslagi"):
        echo(f"İnceleme taslağı ({r['cikti_durumu']}; metin yazdırılmaz): {out / r['inceleme_taslagi']}")
    if a is None:
        echo("Atıf denetimi: çalıştırılmadı (çıktı yok).")
    else:
        echo(f"Atıf denetimi: {'GEÇTİ (yapısal)' if a['gecti'] else 'GEÇMEDİ — çıktı inceleme gereken taslak'}")
        for e in a["hatalar"]:
            echo(f"  - {e}")
        echo(a["not"])
    echo(f"Çıktı dizini: {out} (rapor.json). Yeniden deneme, yayınlama veya aşama ilerletme yapılmadı.")
