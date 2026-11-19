"""Sınırlı kapsamlı sentez denemesi (A24 PDF 4–6) — izole kök; proje DB'si ve genel ayarlar kullanılmaz.

Kök dizin yapısı:  <kök>/paket/{kaynaklar.json, metin/A24.txt}   (soru + kapsam alıntı paketi)
                   <kök>/deneme.sqlite3                          (izole defter; ilk gönderimde oluşur)
                   <kök>/.openrouter-requests/                   (mevcut kalıcı tekrar kilidi)
                   <kök>/sentez_calismalari/<ad>/                (çıktı + rapor.json)

  python docs/deneme_kapsamli_sentez.py plan <kök>
      Anahtar, DB, ağ ve dosya yazımı YOK. Gövde hash'i, rezervasyon ve tam gönderim komutunu yazdırır.
  python docs/deneme_kapsamli_sentez.py gonder <kök> <çıktı adı> <beklenen gövde sha256>
      TEK gerçek çağrı. Hash anahtar okunmadan doğrulanır; yazılı onay ister; otomatik tekrar yok.
      Aynı gövde başka çıktı adıyla gönderilemez: mevcut .openrouter-requests kilidi (gövde SHA-256) engeller.

Politika ve ücretli izin yalnız bu betiğin bellekteki yapılandırmasında; config/settings.toml değişmez.
Fiyat/bağlam: OpenRouter endpoint kaydı, 2026-11-17 (deepinfra/fp8). Göndermeden önce yeniden doğrulayın.
"""
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ybs_asistan import budget, db                                              # noqa: E402
from ybs_asistan.providers.base import ProviderError                            # noqa: E402
from ybs_asistan.providers.openrouter import (REJECTED_SUFFIX, RESULT_PREFIX, TRUNCATED_SUFFIX,  # noqa: E402
                                              OpenRouterProvider,
                                              build_request)
from ybs_asistan.synthesis import build_synthesis_task, check_citations        # noqa: E402
from ybs_asistan.synthesis_run import _out_dir                                  # noqa: E402

MODEL = "qwen/qwen3-235b-a22b-2507"
ENDPOINT = "deepinfra/fp8"
MAX_TOKENS = 1200
CONTEXT = 262144
ENDPOINTS = f"2026-11-17, https://openrouter.ai/api/v1/models/{MODEL}/endpoints"
ONAY = "EVET TEK KAPSAMLI SENTEZ DENEMESI"
LLM = {
    "provider": "openrouter", "allow_paid_calls": True, "api_key_env": "YBS_OPENROUTER_KEY",
    "timeout_seconds": 120, "max_tokens": MAX_TOKENS,
    "roles": {"synthesizer": {"model": MODEL}, "auditor": {"model": MODEL}},
    "pricing": {MODEL: {"input_usd_per_mtok": "0.09", "output_usd_per_mtok": "0.55", "dogrulama": ENDPOINTS,
                        "context_window_tokens": CONTEXT, "context_verification": ENDPOINTS,
                        "text_only_pricing_verified": True}},
    "baglam_politikasi": {MODEL: {
        "politika": "saglayici_baglam_hatasi", "etkin": True, "model": MODEL, "endpoint": ENDPOINT,
        "endpoint_baglam_siniri": CONTEXT, "endpoint_max_cikti": 16384, "endpoint_dogrulama": ENDPOINTS,
        "sikistirma_kapatma_dogrulama": "2026-11-17, https://openrouter.ai/docs/features/message-transforms giriş notu",
        "baglam_hatasi_dogrulama": "2026-11-17, https://openrouter.ai/docs/api-reference/errors context_length_exceeded=400"}},
}
CFG = {"llm": LLM, "budget": {"max_cost_usd_per_run": "0.05", "max_cost_usd_per_day": "0.05",
                              "max_cost_usd_per_month": "0.05", "block_on_unknown_cost": True}}


def request(root: Path):
    pk = build_synthesis_task(root / "paket")                    # paket + kapsam sözleşmesi doğrulanır
    if pk.soru is None or not any(s.kapsam for s in pk.sources.values()):
        raise SystemExit("Paket soru ve kapsam içermiyor; bu betik yalnız sınırlı paket içindir.")
    *_, data = build_request(LLM, CFG, pk.task)                  # ağ/anahtar/DB/dosya yok
    return pk, data


def reservation() -> int:
    pin, pout, _ = budget.pricing_for(CFG, MODEL)
    return budget.estimate_micro(pin, pout, CONTEXT, MAX_TOKENS)


def show_plan(root: Path, pk, data: bytes, echo) -> str:
    h = hashlib.sha256(data).hexdigest()
    echo(f"Model: {MODEL} | endpoint kısıtı: provider.only=['{ENDPOINT}'], fallback kapalı, sıkıştırma kapalı")
    echo(f"max_tokens: {MAX_TOKENS} | rezervasyon (mikro-USD): {reservation()} | gönderim: en fazla 1")
    echo("Soru: " + pk.soru)
    echo("Kapsam: " + ", ".join(f"{s.id} PDF sayfa {s.kapsam[0]}-{s.kapsam[1]} (alıntı)"
                                for s in pk.sources.values() if s.kapsam))
    echo(f"Gövde SHA-256: {h}")
    return h


def main(argv: list[str], *, confirm=input, echo=print) -> int:
    if len(argv) >= 3 and argv[1] == "plan":
        root = Path(argv[2]).resolve()
        pk, data = request(root)
        h = show_plan(root, pk, data, echo)
        echo(f'Gönderim komutu: & .venv\\Scripts\\python.exe -I docs\\deneme_kapsamli_sentez.py gonder "{root}" '
             f"<yeni_cikti_adi> {h}")
        return 0
    if len(argv) != 5 or argv[1] != "gonder":
        echo(__doc__)
        return 2
    root, name, expected = Path(argv[2]).resolve(), argv[3], argv[4].strip().lower()
    if root.is_relative_to(ROOT):
        echo("Deneme kökü proje dışında olmalı.")
        return 2
    try:
        out = _out_dir(root, name)                               # mevcut ad doğrulaması (Windows adları dahil)
    except ValueError as exc:
        echo(str(exc))
        return 2
    if out.exists():
        echo(f"Çıktı dizini zaten var; üzerine yazılmaz: {out}")
        return 2
    pk, data = request(root)
    show_plan(root, pk, data, echo)
    if hashlib.sha256(data).hexdigest() != expected:
        echo("DUR: gövde hash'i beklenenle eşleşmiyor; DB açılmadı, anahtar okunmadı, gönderilmedi.")
        return 3
    if confirm(f"Tek ücretli çağrı için '{ONAY}' yazın: ").strip() != ONAY:
        echo("Onay yok; gönderilmedi.")
        return 2
    conn = db.connect(root / "deneme.sqlite3")
    try:
        db.init_db(conn)
        rid = db.create_run(conn, db.upsert_topic(conn, "kapsamli-deneme", "Sınırlı sentez denemesi"),
                            "2026-11-17", root)
        conn.commit()
        last = conn.execute("SELECT COALESCE(MAX(id), 0) FROM llm_calls").fetchone()[0]
        out.mkdir(parents=True)
        task = replace(pk.task, output_path=out / "sentez.md")
        prov = OpenRouterProvider(LLM, conn=conn, budget_cfg=CFG, run_id=rid, expected_body_sha256=expected)
        rapor = {"simulasyon": False, "govde_sha256": expected, "soru": pk.soru,
                 "yayin_veya_asama_ilerletme": "yapılmadı", "otomatik_tekrar": "yok"}
        try:
            res = prov.run(task, root / "paket")
            rapor["saglayici"] = {"durum": res.status, "not": res.note}
        except (ProviderError, budget.BudgetError) as exc:
            rapor["saglayici"] = {"durum": "basarisiz", "hata": str(exc)[:300]}
        # Sağlayıcı maliyet kaydı (defter + sonuç kaydı) ile sentez sonucu AYRI raporlanır.
        rows = [dict(r) for r in conn.execute(
            "SELECT id, status, prompt_tokens, completion_tokens, actual_micro_usd, estimated_max_micro_usd "
            "FROM llm_calls WHERE id > ? ORDER BY id", (last,))]
        rapor["defter"] = rows
        rapor["sonuc_kaydi"] = [json.loads(v) for (v,) in conn.execute(
            "SELECT value FROM meta WHERE key IN (%s)" % ",".join("?" * len(rows)),
            [f"{RESULT_PREFIX}{r['id']}" for r in rows])] if rows else []
        draft = out / ("sentez" + TRUNCATED_SUFFIX)
        rejected = out / ("sentez" + REJECTED_SUFFIX)
        rapor["kesik_taslak"] = draft.name if draft.is_file() else None
        rapor["saglayici_red_taslagi"] = rejected.name if rejected.is_file() else None
        if task.output_path.is_file():
            rep = check_citations(task.output_path.read_text(encoding="utf-8"), pk)
            rapor["atif_denetimi"] = {"gecti": rep.ok, "hatalar": rep.errors, "not": rep.note}
            rapor["cikti_durumu"] = "yapisal_denetimden_gecti" if rep.ok else "INCELEME_GEREKEN_TASLAK"
        elif draft.is_file():                 # kesik metin: sentez sayılmaz, atıf denetimi çalıştırılmaz
            rapor["atif_denetimi"], rapor["cikti_durumu"] = None, "KESIK_TASLAK_INCELEME_GEREKIR"
        elif rejected.is_file():              # sağlayıcı reddi: sentez sayılmaz, atıf denetimi çalıştırılmaz
            rapor["atif_denetimi"], rapor["cikti_durumu"] = None, "SAGLAYICI_RED_TASLAK_INCELEME_GEREKIR"
        else:
            rapor["atif_denetimi"], rapor["cikti_durumu"] = None, "cikti_yok"
        with (out / "rapor.json").open("x", encoding="utf-8") as fh:
            json.dump(rapor, fh, ensure_ascii=False, indent=2)
    finally:
        conn.close()
    echo(f"SAĞLAYICI MALİYET KAYDI: {rapor['saglayici']}")
    for r in rapor["defter"]:
        echo(f"DEFTER: {r}")
    if rapor["kesik_taslak"]:
        echo(f"KESİK TASLAK (metin yazdırılmaz): {out / rapor['kesik_taslak']}")
    if rapor["saglayici_red_taslagi"]:
        echo(f"SAĞLAYICI RED TASLAĞI (metin yazdırılmaz): {out / rapor['saglayici_red_taslagi']}")
    echo(f"SENTEZ SONUCU: {rapor['cikti_durumu']}" + (f" — {rapor['atif_denetimi']['hatalar'][:3]}"
                                             if rapor["atif_denetimi"] and not rapor["atif_denetimi"]["gecti"] else ""))
    echo(f"ÇIKTI: {out}")
    return 0 if rapor["cikti_durumu"] == "yapisal_denetimden_gecti" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
