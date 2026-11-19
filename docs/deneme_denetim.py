"""Sınırlı kapsamlı denetim denemesi (A24 v2 pilotu) — audit-export paketinden tek OpenRouter denetim çağrısı.

Girdi: audit-export ile üretilmiş paket dizini (manifest.json, sistem.md, kullanici.md). Bu dizin aynı zamanda
yalıtılmış pilot köküdür; proje dışında olmalıdır:
    <paket>/deneme_denetim.sqlite3          (izole defter; ilk gönderimde oluşur)
    <paket>/.openrouter-requests/            (sağlayıcının kalıcı tekrar kilidi; gövde SHA-256)
    <paket>/denetim_calismalari/<ad>/        (denetim.md veya inceleme taslağı + rapor.json)

  python -I docs/deneme_denetim.py plan <paket_dizini>
      Anahtar, ağ, DB ve dosya yazımı YOK. Paket bütünlüğünü doğrular; denetim görevini (Role.AUDITOR)
      doğrulanmış istemlerle kurar; nihai HTTP gövdesinin SHA-256 değerini ve rezervasyon tahminini yazdırır.
  python -I docs/deneme_denetim.py gonder <paket_dizini> <cikti_adi> <govde_sha256>
      TEK gerçek çağrı. Aynı doğrulama; gövde hash'i anahtar okunmadan karşılaştırılır; yazılı onay ister.
      Otomatik tekrar yok; aynı gövde ikinci kez gönderilemez (kalıcı kilit). Yanıt check_audit_report ve
      beklenen paket kimliğiyle doğrulanır. Yayın, aşama ilerletme veya canlı DB kullanımı yoktur.

Pilot model/endpoint/fiyat yapılandırması deneme_kapsamli_sentez.py betiğinden alınır; yalnız max_tokens bellekte
4000 yapılır. config/settings.toml kullanılmaz ve değişmez. Manuel referans, önceki denetim raporları veya başka
dosya girdiye katılmaz: yalnız manifest.json, sistem.md ve kullanici.md okunur (verify_inputs manifestin bağladığı
kaynak/sentez dosyalarını yalnız hash'ler).
"""
import hashlib
import importlib.util
import json
import os
import sys
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ybs_asistan import budget, db                                                   # noqa: E402
from ybs_asistan.audit_export import (BOUND_RX, MANIFEST, check_audit_report,        # noqa: E402
                                      package_id, verify_inputs)
from ybs_asistan.providers.base import ProviderError, Role, Task                    # noqa: E402
from ybs_asistan.providers.manual import DATA_NOTICE                                # noqa: E402
from ybs_asistan.providers.openrouter import (REJECTED_SUFFIX, RESULT_PREFIX, TRUNCATED_SUFFIX,  # noqa: E402
                                              OpenRouterProvider, build_request)
from ybs_asistan.synthesis_run import _out_dir                                      # noqa: E402

MAX_TOKENS = 4000
FILES = ("sistem.md", "kullanici.md")
PID_LINE = "Paket kimliği (raporda 'Denetlenen paket:' satırına aynen yaz):"   # audit_export._user_prompt ilk satırı
ONAY = "EVET TEK DENETIM CAGRISI"
DB_NAME = "deneme_denetim.sqlite3"
OUT_PARENT = "denetim_calismalari"
INVALID_SUFFIX = ".GECERSIZ_INCELEME_GEREKIR.md"


def _pilot():
    """Sentez denemesinin pilot yapılandırmasını (model, endpoint, fiyat, politika) yan etkisiz yükler."""
    path = Path(__file__).resolve().with_name("deneme_kapsamli_sentez.py")
    spec = importlib.util.spec_from_file_location("_pilot_sentez_cfg", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # yalnız sabit tanımları; main() çağrılmaz
    llm = deepcopy(mod.LLM)
    llm["max_tokens"] = MAX_TOKENS
    cfg = deepcopy(mod.CFG)
    cfg["llm"] = llm
    return llm, cfg


class PlanError(Exception):
    pass


def verified_task(packet_dir: Path) -> tuple[Task, dict]:
    """Manifest + istem dosyalarını doğrular; düzenlenmemiş istemlerle denetçi görevi döndürür."""
    packet = Path(packet_dir).resolve()
    mp = packet / MANIFEST
    try:
        man = json.loads(mp.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        raise PlanError(f"{MANIFEST} yok: {mp}") from None
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise PlanError(f"{MANIFEST} okunamadı: {exc.__class__.__name__}") from None
    if man.get("surum") != 1 or man.get("tur") != "denetim_paketi":
        raise PlanError("Manifest bir denetim paketi manifesti (surum 1) değil.")
    try:
        pid = man["paket_kimligi"]
        metinler = {k: v["sha256"] for k, v in man["metinler"].items()}
        hesap = package_id(man["kaynaklar_json_sha256"], metinler, man["sentez_sha256"])
    except (KeyError, TypeError, AttributeError) as exc:
        raise PlanError(f"Manifest alanı eksik/bozuk: {exc.__class__.__name__}") from None
    if hesap != pid:
        raise PlanError("Manifest iç tutarsız: paket kimliği kayıtlı hash'lerden yeniden hesaplananla eşleşmiyor.")
    # Manifestin bağladığı kaynak (kaynaklar.json, metinler) ve sentez dosyaları: yalnız okunur, hash'lenir.
    diffs = verify_inputs(mp)
    if diffs:
        raise PlanError("Manifestin bağladığı girdi(ler) değişmiş veya yok: " + ", ".join(diffs))
    raw = {}
    for name, key in zip(FILES, ("sistem_sha256", "kullanici_sha256")):
        try:
            data = (packet / name).read_bytes()
        except OSError as exc:
            raise PlanError(f"{name} okunamadı: {exc.__class__.__name__}") from None
        got = hashlib.sha256(data).hexdigest()
        if got != man.get(key):
            raise PlanError(f"{name} bayt SHA-256 manifestle eşleşmiyor (beklenen {man.get(key)}, bulunan {got}).")
        try:
            raw[name] = data.decode("utf-8")                     # kesin çözme; satır sonu çevirisi yok
        except UnicodeDecodeError:
            raise PlanError(f"{name} geçerli UTF-8 değil.") from None
    if raw["kullanici.md"].split("\n", 1)[0] != f"{PID_LINE} {pid}":
        raise PlanError("kullanici.md içindeki paket kimliği manifestle eşleşmiyor.")
    # Çıktı yolu burada yer tutucudur; build_request kullanmaz, gonder kendi yeni dizinini verir.
    task = Task(Role.AUDITOR, "denetim", raw["sistem.md"], raw["kullanici.md"], packet / "denetim.md")
    return task, man


def request(packet_dir: Path, llm=None, cfg=None):
    """plan ve gonder için TEK gövde üretim yolu: ağ, anahtar, DB ve dosya yazımı yok."""
    task, man = verified_task(packet_dir)
    if llm is None:
        llm, cfg = _pilot()
    model, context, maximum, _timeout, data = build_request(llm, cfg, task)
    body = json.loads(data)
    msgs = body["messages"]
    if (msgs[0]["content"] != task.system + "\n\n" + DATA_NOTICE or msgs[1]["content"] != task.user
            or body["max_tokens"] != MAX_TOKENS or body["model"] != model):
        raise PlanError("İstek gövdesi doğrulanmış istemleri değiştirmeden taşımıyor.")
    return task, man, llm, cfg, data, body, model, context, maximum


def show_plan(man, cfg, body, data, model, context, maximum, echo) -> str:
    h = hashlib.sha256(data).hexdigest()
    pin, pout, info = budget.pricing_for(cfg, model)
    micro = budget.estimate_micro(pin, pout, context, maximum)
    echo("Paket doğrulandı: manifest kimliği, sistem.md/kullanici.md bayt SHA-256 ve bağlı girdiler (kaynak + sentez).")
    echo(f"Paket kimliği: {man['paket_kimligi']}")
    echo(f"Rol: {Role.AUDITOR} | denetçi modeli: {model}")
    echo(f"Endpoint (istekte provider.only): {(body.get('provider') or {}).get('only')} | fallback kapalı | "
         "sıkıştırma kapalı")
    echo(f"max_tokens: {maximum} | bağlam üst sınırı: {context}")
    echo(f"Gövde SHA-256 (DATA_NOTICE dahil nihai istek): {h}")
    echo(f"Rezervasyon TAHMİNİ: {micro} mikro-USD ({budget.fmt(micro)}) = {context} girdi tokenı x "
         f"{info['input_usd_per_mtok']} + {maximum} çıktı tokenı x {info['output_usd_per_mtok']} USD/Mtok")
    echo(f"  Fiyat kaynağı (pilot yapılandırması, yeniden doğrulanmadı): {info['dogrulama']}")
    return h


def plan(packet_dir: Path, echo=print) -> int:
    try:
        _task, man, _llm, cfg, data, body, model, context, maximum = request(packet_dir)
    except PlanError as exc:
        echo(f"DUR: {exc}")
        echo("Gövde oluşturulmadı/kullanılmadı; anahtar okunmadı, ağa çıkılmadı, DB açılmadı, dosya yazılmadı.")
        return 3
    h = show_plan(man, cfg, body, data, model, context, maximum, echo)
    echo("Plan: anahtar okunmadı, ağa çıkılmadı, DB açılmadı, dosya yazılmadı.")
    echo(f'Gönderim komutu: & .venv\\Scripts\\python.exe -I docs\\deneme_denetim.py gonder '
         f'"{Path(packet_dir).resolve()}" <yeni_cikti_adi> {h}')
    return 0


def _validate_report(text: str, pid: str) -> dict:
    chk = check_audit_report(text)
    ids = BOUND_RX.findall(text)
    match = ids == [pid] or (len(ids) == 1 and ids[0].lower() == pid.lower())
    errors = list(chk.errors)
    if not match:
        errors.append(f"Paket kimliği beklenenle eşleşmiyor (beklenen {pid}, raporda {ids or 'yok'}).")
    return {"gecti": chk.ok and match, "check_audit_report_ok": chk.ok, "paket_kimligi_eslesmesi": match,
            "hatalar": errors}


def send(packet_dir: Path, name: str, expected: str, *, confirm=input, echo=print, llm=None, cfg=None) -> int:
    """Tek denetim çağrısı. Dönüş: 0 geçerli rapor (karar ne olursa olsun), 1 sağlayıcı/rapor sorunu,
    2 giriş/onay hatası, 3 paket veya gövde uyuşmazlığı (anahtar okunmadan, DB açılmadan)."""
    root = Path(packet_dir).resolve()
    expected = (expected or "").strip().lower()
    if root.is_relative_to(ROOT):
        echo("Pilot kökü (paket dizini) proje dışında olmalı.")
        return 2
    try:
        out = _out_dir(root, name).parent.parent / OUT_PARENT / name   # mevcut ad doğrulaması (Windows adları dahil)
    except (ValueError, TypeError):
        echo("Geçersiz çıktı adı.")
        return 2
    if out.exists():
        echo(f"Çıktı dizini zaten var; üzerine yazılmaz: {out}")
        return 2
    try:
        task, man, llm, cfg, data, body, model, context, maximum = request(root, llm, cfg)
    except PlanError as exc:
        echo(f"DUR: {exc}")
        echo("DB açılmadı, anahtar okunmadı, gönderilmedi.")
        return 3
    show_plan(man, cfg, body, data, model, context, maximum, echo)
    if hashlib.sha256(data).hexdigest() != expected:
        echo("DUR: gövde hash'i beklenenle eşleşmiyor; DB açılmadı, anahtar okunmadı, gönderilmedi.")
        return 3
    if confirm(f"Tek ücretli denetim çağrısı için '{ONAY}' yazın: ").strip() != ONAY:
        echo("Onay yok; gönderilmedi.")
        return 2
    pid = man["paket_kimligi"]
    conn = db.connect(root / DB_NAME)
    try:
        db.init_db(conn)
        rid = db.create_run(conn, db.upsert_topic(conn, "denetim-deneme", "Sınırlı denetim denemesi"),
                            datetime.now(timezone.utc).date().isoformat(), root)
        conn.commit()
        last = conn.execute("SELECT COALESCE(MAX(id), 0) FROM llm_calls").fetchone()[0]
        out.mkdir(parents=True)
        task = replace(task, output_path=out / "denetim.md")
        prov = OpenRouterProvider(llm, conn=conn, budget_cfg=cfg, run_id=rid, expected_body_sha256=expected)
        rapor = {"simulasyon": False, "rol": str(Role.AUDITOR), "model": model, "paket_kimligi": pid,
                 "govde_sha256": expected, "yayin_veya_asama_ilerletme": "yapılmadı", "otomatik_tekrar": "yok"}
        try:
            res = prov.run(task, root)
            rapor["saglayici"] = {"durum": res.status, "not": res.note}
        except (ProviderError, budget.BudgetError) as exc:
            rapor["saglayici"] = {"durum": "basarisiz", "hata": str(exc)[:300]}
        # Sağlayıcı maliyet kaydı, rapor doğrulaması ve içerik kararı AYRI alanlardır.
        rows = [dict(r) for r in conn.execute(
            "SELECT id, status, prompt_tokens, completion_tokens, actual_micro_usd, estimated_max_micro_usd "
            "FROM llm_calls WHERE id > ? ORDER BY id", (last,))]
        rapor["defter"] = rows
        rapor["sonuc_kaydi"] = [json.loads(v) for (v,) in conn.execute(
            "SELECT value FROM meta WHERE key IN (%s)" % ",".join("?" * len(rows)),
            [f"{RESULT_PREFIX}{r['id']}" for r in rows])] if rows else []
        draft = out / ("denetim" + TRUNCATED_SUFFIX)
        rejected = out / ("denetim" + REJECTED_SUFFIX)
        rapor["inceleme_taslagi"] = None
        rapor["rapor_dogrulamasi"], rapor["icerik_karari"] = None, None
        if task.output_path.is_file():
            text = task.output_path.read_bytes().decode("utf-8")
            v = _validate_report(text, pid)
            rapor["rapor_dogrulamasi"] = v
            if v["gecti"]:
                rapor["icerik_karari"] = check_audit_report(text).verdict
                rapor["denetim_durumu"] = "tamamlandi"
            else:                              # geçersiz rapor: denetim.md olarak bırakılmaz, ayrı taslak
                bad = out / ("denetim" + INVALID_SUFFIX)
                os.rename(task.output_path, bad)          # yeni dizin; hedef yok, üzerine yazılmaz
                rapor["inceleme_taslagi"] = bad.name
                rapor["denetim_durumu"] = "GECERSIZ_RAPOR_INCELEME_GEREKIR"
        elif draft.is_file():                  # kesik metin: denetim sayılmaz, doğrulama çalıştırılmaz
            rapor["inceleme_taslagi"] = draft.name
            rapor["denetim_durumu"] = "KESIK_TASLAK_INCELEME_GEREKIR"
        elif rejected.is_file():               # sağlayıcı reddi: denetim sayılmaz, doğrulama çalıştırılmaz
            rapor["inceleme_taslagi"] = rejected.name
            rapor["denetim_durumu"] = "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR"
        else:
            rapor["denetim_durumu"] = "cikti_yok"
        with (out / "rapor.json").open("x", encoding="utf-8") as fh:
            json.dump(rapor, fh, ensure_ascii=False, indent=2)
    finally:
        conn.close()
    echo(f"SAĞLAYICI ÇAĞRISI: {rapor['saglayici']}")
    for r in rapor["defter"]:
        echo(f"DEFTER: {r}")
    echo(f"RAPOR DOĞRULAMASI: {rapor['rapor_dogrulamasi']}")
    echo(f"İÇERİK KARARI: {rapor['icerik_karari']}  (duzeltme = denetim tamamlandı, sentez düzeltme gerektiriyor)")
    echo(f"DENETİM DURUMU: {rapor['denetim_durumu']}" +
         (f" — inceleme taslağı (metin yazdırılmaz): {out / rapor['inceleme_taslagi']}" if rapor["inceleme_taslagi"] else ""))
    echo(f"ÇIKTI: {out}")
    return 0 if rapor["denetim_durumu"] == "tamamlandi" else 1


def main(argv: list[str], *, confirm=input, echo=print) -> int:
    if len(argv) == 3 and argv[1] == "plan":
        return plan(Path(argv[2]), echo)
    if len(argv) == 5 and argv[1] == "gonder":
        return send(Path(argv[2]), argv[3], argv[4], confirm=confirm, echo=echo)
    echo(__doc__)
    return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
