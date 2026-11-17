"""32 çıktı tokenlı sentetik OpenRouter denemesi — izole DB/çıktı; proje DB'si ve ayarları kullanılmaz.

  python docs/deneme_32_token.py plan
      Anahtarsız, ağsız, dosya yazmaz (geçici dizin). Planı, gövdeyi ve gövde SHA-256'sını yazdırır.
  python docs/deneme_32_token.py gonder <HENÜZ OLMAYAN izole dizin> <beklenen gövde sha256>
      TEK gerçek çağrı. Önce gövde hash'i doğrulanır (farklıysa durur, anahtar okunmaz), sonra yazılı onay.
      Anahtar yalnız YBS_OPENROUTER_KEY ortam değişkeninden okunur. Dizin yeni olmalı: dizin başına en fazla
      bir gönderim; aynı gövde ayrıca kalıcı tekrar kilidiyle (.openrouter-requests) engellenir.

Korumalar mevcut kod yolundan gelir (OpenRouterProvider): tokencheck.gate (sağlayıcı-taraflı bağlam politikası),
budget.reserve (tam bağlam rezervasyonu, BEGIN IMMEDIATE), tam gövde SHA-256 tekrar kilidi, timeout_seconds,
HTTP hatası/timeout/eksik maliyette 'maliyet_belirsiz' + kalıcı blokaj, otomatik tekrar yok.
Ücretli izin yalnız bu betiğin bellekteki yapılandırmasında açılır; config/settings.toml değişmez.
Fiyat/bağlam: OpenRouter endpoint kaydı, 2026-11-17 (deepinfra/fp8). Göndermeden önce yeniden doğrulayın.
"""
import hashlib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ybs_asistan import budget, db                                # noqa: E402
from ybs_asistan.providers.base import Role, Task                 # noqa: E402
from ybs_asistan.providers.openrouter import OpenRouterProvider   # noqa: E402

MODEL = "qwen/qwen3-235b-a22b-2507"
ENDPOINT = "deepinfra/fp8"
MAX_TOKENS = 32
CONTEXT = 262144
ENDPOINTS = f"2026-11-17, https://openrouter.ai/api/v1/models/{MODEL}/endpoints"
ONAY = "EVET TEK 32 TOKEN DENEMESI"
LLM = {
    "provider": "openrouter", "allow_paid_calls": True, "api_key_env": "YBS_OPENROUTER_KEY",
    "timeout_seconds": 60, "max_tokens": MAX_TOKENS,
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


def _setup(base: Path):
    conn = db.connect(base / "deneme.sqlite3")
    db.init_db(conn)
    rid = db.create_run(conn, db.upsert_topic(conn, "deneme", "32 token sentetik deneme"), "2026-11-17", base)
    conn.commit()
    task = Task(Role.SYNTHESIZER, "deneme", "Yalnız TAMAM yaz.", "Bağlantı testi.", base / "cikti" / "yanit.md")
    prov = OpenRouterProvider(LLM, conn=conn, budget_cfg=CFG, run_id=rid)
    *_, data = prov._prepare(task, base)                          # anahtar okunmaz, ağ yok
    return conn, task, prov, data


def _plan(data: bytes) -> None:
    pin, pout, _ = budget.pricing_for(CFG, MODEL)
    print(f"Model: {MODEL}")
    print(f"Endpoint kısıtı: provider.only=['{ENDPOINT}'], allow_fallbacks=false, sıkıştırma kapalı")
    print(f"max_tokens: {MAX_TOKENS}")
    print(f"Rezervasyon (mikro-USD): {budget.estimate_micro(pin, pout, CONTEXT, MAX_TOKENS)}")
    print("Gönderim: en fazla 1 (yeni dizin + tekrar kilidi; otomatik tekrar yok)")
    print(f"Gövde SHA-256: {hashlib.sha256(data).hexdigest()}")


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "plan"
    if mode == "plan":
        with tempfile.TemporaryDirectory(prefix="ybs-deneme32-plan-") as tmp:
            conn, _, _, data = _setup(Path(tmp))
            conn.close()
        _plan(data)
        print("Gövde (anahtarsız):", data.decode("utf-8"))
        return 0
    if mode != "gonder" or len(argv) != 4:
        print(__doc__)
        return 2
    base, expected = Path(argv[2]).resolve(), argv[3].strip().lower()
    if base.is_relative_to(ROOT) or base.exists():
        print("İzole dizin proje dışında ve HENÜZ OLMAYAN bir dizin olmalı (dizin başına tek gönderim).")
        return 2
    base.mkdir(parents=True)
    conn, task, prov, data = _setup(base)
    try:
        _plan(data)
        if hashlib.sha256(data).hexdigest() != expected:
            print("DUR: gövde hash'i beklenenle eşleşmiyor; anahtar okunmadı, gönderim yapılmadı.")
            return 3
        if input(f"Tek ücretli çağrı için '{ONAY}' yazın: ").strip() != ONAY:
            print("Onay yok; gönderilmedi.")
            return 2
        try:
            res = prov.run(task, base)
            print("SONUÇ:", res.status, res.note)
        except Exception as exc:                                  # otomatik tekrar yok
            print("SONUÇ: başarısız —", str(exc)[:300])
        for r in conn.execute("SELECT status, prompt_tokens, completion_tokens, actual_micro_usd, "
                              "estimated_max_micro_usd FROM llm_calls"):
            print("DEFTER:", dict(r))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
