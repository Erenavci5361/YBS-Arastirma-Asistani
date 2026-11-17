"""Gerçek gönderim öncesi zorunlu token/bağlam kontrolü (ağsız).

Kontrol, HTTP'ye gidecek mesajların TAMAMINI, sohbet şablonu/özel token giderini ve max_tokens çıkış payını
kapsar:  girdi_token (+ sağlayıcı şablon payı) + max_tokens <= bağlam sınırı.

Sayım yalnız ayarda açıkça tanımlanmış ve modelle eşleşen bir sayım yöntemiyle yapılır:

    [llm.tokenizer."saglayici/model"]
    model = "saglayici/model"            # rol modeliyle birebir aynı olmalı
    yontem = "<COUNTERS anahtarı>"       # kayıtlı, modelle uyumlu sayıcı
    sohbet_sablonu = "<şablon adı>"      # sayıcının uyguladığı şablon
    sablon_dogrulama = "YYYY-MM-DD, resmî kaynak URL'si"
    saglayici_sablon_payi_token = 0      # upstream şablon farkı için belgelenmiş pay (>= 0)

Karakter/4 gibi yaklaşık hesaplar kullanılmaz. Tanım yoksa, yöntem kayıtlı değilse, model eşleşmiyorsa,
sayıcı başarısız olursa veya toplam bağlamı aşarsa sonuç 'ok=False' olur ve gerçek gönderim yapılmaz.

COUNTERS bu sürümde BOŞTUR: seçili model için yerelde doğrulanmış tokenizer ve belgelenmiş upstream sohbet
şablonu bulunmadığından hiçbir istek doğrulanamaz ve gönderim kapalı kalır. Sayıcı imzası:
    counter(entry: dict, model: str, messages: list[dict]) -> (tokens: int, ust_sinir_mi: bool, aciklama: str)
Sayıcı yalnız modelle uyumlu tokenizer ve belgelenmiş şablonla kesin sayı veya kanıtlanmış üst sınır döndürmeli.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable

Counter = Callable[[dict, str, list], tuple]
COUNTERS: dict[str, Counter] = {}


class TokenCheckError(RuntimeError):
    """Sayıcı içi hata (dosya, kütüphane, model uyumsuzluğu)."""


@dataclass(frozen=True)
class TokenCheck:
    ok: bool
    gerekce: str
    yontem: str | None = None
    girdi_token: int | None = None
    ust_sinir_mi: bool | None = None
    sablon_payi_token: int | None = None
    cikis_payi_token: int | None = None
    baglam_siniri: int | None = None
    toplam: int | None = None
    politika: str | None = None      # None: kesin yerel sayım; POLICY: sağlayıcı-taraflı bağlam hatası

    def as_dict(self) -> dict:
        return asdict(self)


def _pos_int(v) -> bool:
    return type(v) is int and v > 0


def preflight(llm_cfg: dict, model: str, messages: list[dict], *, max_tokens, context) -> TokenCheck:
    """Ağ, anahtar, DB veya dosya yazımı olmadan sonuç döndürür; asla gönderim yapmaz."""
    base = {"cikis_payi_token": max_tokens if _pos_int(max_tokens) else None,
            "baglam_siniri": context if _pos_int(context) else None}
    if not _pos_int(max_tokens) or not _pos_int(context):
        return TokenCheck(False, "Geçerli max_tokens ve doğrulanmış bağlam sınırı gerekli.", **base)
    entry = (llm_cfg.get("tokenizer") or {}).get(model)
    if not isinstance(entry, dict):
        return TokenCheck(False, f"'{model}' için tokenizer tanımı yok; modelle uyumlu sayım doğrulanamadı.", **base)
    method = entry.get("yontem")
    base["yontem"] = method if isinstance(method, str) else None
    if entry.get("model") != model:
        return TokenCheck(False, "Tokenizer tanımındaki model, istek modeliyle eşleşmiyor.", **base)
    if not isinstance(method, str) or method not in COUNTERS:
        return TokenCheck(False, f"Sayım yöntemi kayıtlı değil veya desteklenmiyor: {method!r}.", **base)
    if not (isinstance(entry.get("sohbet_sablonu"), str) and entry["sohbet_sablonu"].strip()
            and isinstance(entry.get("sablon_dogrulama"), str) and entry["sablon_dogrulama"].strip()):
        return TokenCheck(False, "Sohbet şablonu ve şablon doğrulama kaynağı gerekli.", **base)
    pay = entry.get("saglayici_sablon_payi_token")
    if type(pay) is not int or pay < 0:
        return TokenCheck(False, "saglayici_sablon_payi_token belirtilmeli (>= 0 tam sayı).", **base)
    base["sablon_payi_token"] = pay
    if not isinstance(messages, list) or not messages or not all(
            isinstance(m, dict) and isinstance(m.get("role"), str) and isinstance(m.get("content"), str)
            for m in messages):
        return TokenCheck(False, "Sayılacak mesaj listesi geçersiz.", **base)
    try:
        result = COUNTERS[method](entry, model, messages)
        tokens, upper, desc = result
    except TokenCheckError as exc:
        return TokenCheck(False, f"Sayım yapılamadı: {exc}", **base)
    except Exception as exc:  # sayıcı hatası güvenli duruşa çevrilir
        return TokenCheck(False, f"Sayım beklenmedik biçimde başarısız: {exc.__class__.__name__}", **base)
    if not _pos_int(tokens) or type(upper) is not bool:
        return TokenCheck(False, "Sayıcı geçersiz sonuç döndürdü.", **base)
    total = tokens + pay + max_tokens
    fits = total <= context
    reason = (f"{desc}: girdi {tokens}{' (üst sınır)' if upper else ''} + şablon payı {pay} + çıkış payı "
              f"{max_tokens} = {total} {'<=' if fits else '>'} bağlam {context}")
    return TokenCheck(fits, reason if fits else "Bağlam sınırı aşılıyor — " + reason, girdi_token=tokens,
                      ust_sinir_mi=upper, toplam=total, **base)


# ---------------------------------------------------------------------------------------------------------
# Ayrı ve varsayılan KAPALI politika: sağlayıcı-taraflı bağlam kontrolü (tasarım notu: docs/baglam-politikasi.md)
#
# Yerel token sayımı İDDİA ETMEZ (kesin sayım, kanıtlanmış üst sınır veya tahmin değildir). Bağlam aşımı,
# OpenRouter'da belgelenen sıkıştırma kapatma alanı + belgelenen bağlam hatasıyla (HTTP 400) başarısız duruşa
# çevrilir; içerik kırpılmaz, tekrar yapılmaz. Bütçe rezervasyonu bağlam penceresinin tamamı üzerinden aynen
# sürer. Yalnız 'tokenizer' tanımı OLMAYAN ve aşağıdaki açık kaydı bulunan model için devreye girer:
#
#   [llm.baglam_politikasi."saglayici/model"]
#   politika = "saglayici_baglam_hatasi"
#   etkin = true                         # açık seçim; varsayılan kapalı
#   model = "saglayici/model"            # anahtarla birebir
#   endpoint = "saglayici/varyant"       # provider.only'ye giden TAM endpoint slug'ı (varyantlı)
#   endpoint_baglam_siniri = 262144      # endpoint kaydı; fiyat kaydındaki context_window_tokens ile aynı
#   endpoint_max_cikti = 16384           # endpoint kaydındaki max_completion_tokens
#   endpoint_dogrulama = "YYYY-MM-DD, https://openrouter.ai/api/v1/models/<model>/endpoints"
#   sikistirma_kapatma_dogrulama = "YYYY-MM-DD, https://openrouter.ai/docs/features/message-transforms ..."
#   baglam_hatasi_dogrulama = "YYYY-MM-DD, https://openrouter.ai/docs/api-reference/errors ..."
# ---------------------------------------------------------------------------------------------------------
import re as _re

POLICY = "saglayici_baglam_hatasi"
_SLUG = _re.compile(r"[a-z0-9][a-z0-9._-]*(?:/[a-z0-9][a-z0-9._-]*){1,3}")
_DOCS = {"endpoint_dogrulama": "https://openrouter.ai/api/v1/models/",
         "sikistirma_kapatma_dogrulama": "https://openrouter.ai/docs/features/message-transforms",
         "baglam_hatasi_dogrulama": "https://openrouter.ai/docs/api-reference/errors"}


@dataclass(frozen=True)
class ProviderSidePolicy:
    model: str
    endpoint: str
    baglam_siniri: int
    max_cikti: int


def provider_side_policy(llm_cfg: dict, model: str) -> tuple[ProviderSidePolicy | None, str]:
    """(politika | None, gerekçe). Eksik/şüpheli her alan politikayı KAPALI bırakır."""
    entry = (llm_cfg.get("baglam_politikasi") or {}).get(model)
    if entry is None:
        return None, "Sağlayıcı-taraflı bağlam politikası tanımlı değil."
    if not isinstance(entry, dict) or entry.get("etkin") is not True or entry.get("politika") != POLICY:
        return None, "Bağlam politikası açıkça etkinleştirilmemiş veya politika adı geçersiz."
    if entry.get("model") != model:
        return None, "Bağlam politikasındaki model, istek modeliyle eşleşmiyor."
    if (llm_cfg.get("tokenizer") or {}).get(model) is not None:
        return None, "Aynı model için hem kesin sayım hem sağlayıcı politikası tanımlı; belirsiz, reddedildi."
    ep = entry.get("endpoint")
    if not isinstance(ep, str) or not _SLUG.fullmatch(ep):
        return None, "endpoint tam (varyantlı) slug olmalı (ör. saglayici/varyant); temel slug tüm varyantları kapsar."
    ctx, mx = entry.get("endpoint_baglam_siniri"), entry.get("endpoint_max_cikti")
    if not _pos_int(ctx) or not _pos_int(mx):
        return None, "endpoint_baglam_siniri ve endpoint_max_cikti pozitif tam sayı olmalı."
    for k, prefix in _DOCS.items():
        v = entry.get(k)
        if not isinstance(v, str) or prefix not in v or not _re.match(r"\d{4}-\d{2}-\d{2}", v):
            return None, f"{k} resmi kaynak ve tarihle doğrulanmamış."
    return ProviderSidePolicy(model, ep, ctx, mx), "ok"


def gate(llm_cfg: dict, model: str, messages: list[dict], *, max_tokens, context) -> TokenCheck:
    """Gönderim kapısı: önce kesin sayım (preflight). Yalnız tokenizer tanımı yoksa ve açık politika
    geçerliyse sağlayıcı-taraflı politika; bu durumda yerel sayım iddiası yoktur."""
    chk = preflight(llm_cfg, model, messages, max_tokens=max_tokens, context=context)
    if chk.ok or (llm_cfg.get("tokenizer") or {}).get(model) is not None:
        return chk                                   # kesin sayım politikası tek başına karar verir
    pol, why = provider_side_policy(llm_cfg, model)
    if pol is None:
        if why.startswith("Sağlayıcı-taraflı bağlam politikası tanımlı değil"):
            return chk                               # politika yok: mevcut token engeli aynen
        return TokenCheck(False, f"{chk.gerekce} Ayrıca: {why}",
                          cikis_payi_token=chk.cikis_payi_token, baglam_siniri=chk.baglam_siniri)
    base = {"yontem": POLICY, "politika": POLICY, "cikis_payi_token": max_tokens if _pos_int(max_tokens) else None,
            "baglam_siniri": context if _pos_int(context) else None}
    if not _pos_int(context) or context != pol.baglam_siniri:
        return TokenCheck(False, "Politikadaki endpoint bağlam sınırı, rezervasyonda kullanılan bağlam sınırıyla eşleşmiyor.", **base)
    if not _pos_int(max_tokens) or max_tokens > pol.max_cikti or max_tokens >= context:
        return TokenCheck(False, "max_tokens endpoint çıktı sınırını veya bağlamı aşıyor.", **base)
    return TokenCheck(True, (f"Sağlayıcı-taraflı bağlam politikası ({pol.endpoint}): yerel token sayımı YAPILMADI "
                             "(kesin sayım/üst sınır/tahmin yok). Sıkıştırma kapalı; bağlam aşımında sağlayıcı "
                             "hatası (HTTP 400) başarısız duruştur, kırpma ve tekrar yok."), **base)
