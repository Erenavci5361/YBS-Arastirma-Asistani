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
