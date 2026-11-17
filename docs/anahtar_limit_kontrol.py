"""Salt okunur: resmi GET https://openrouter.ai/api/v1/key ile anahtarın limit/kullanım/kalan limitini gösterir.

Anahtar yalnız YBS_OPENROUTER_KEY ortam değişkeninden okunur; değeri, başlıklar ve ham yanıt YAZDIRILMAZ.
Model çağrısı yapmaz, limit değiştirmez, dosya yazmaz. Kalan limiti 32 tokenlık deneme rezervasyonuyla karşılaştırır.
Kullanım:  .venv\\Scripts\\python.exe -I docs\\anahtar_limit_kontrol.py
"""
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from urllib import request
from urllib.error import HTTPError

URL = "https://openrouter.ai/api/v1/key"
RESERVATION_MICRO = 23611


def usd(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        d = Decimal(str(v))
        return d if d.is_finite() else None
    except InvalidOperation:
        return None


def show(name, v):
    print(f"{name}: {'bilinmiyor/yok (null)' if v is None else f'{v} USD'}")


def main() -> int:
    key = os.environ.get("YBS_OPENROUTER_KEY", "")
    if not key or not re.fullmatch(r"[!-~]+", key):
        print("YBS_OPENROUTER_KEY bu kabukta tanımlı değil veya biçimi geçersiz. Kalan limit: bilinmiyor.")
        return 2
    req = request.Request(URL, method="GET", headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
    try:
        with request.build_opener(request.ProxyHandler({})).open(req, timeout=20) as r:
            data = json.loads(r.read(200_000), parse_float=Decimal).get("data") or {}
    except HTTPError as exc:
        exc.close()
        print(f"Anahtar bilgisi alınamadı: HTTP {exc.code}. Kalan limit: bilinmiyor.")
        return 1
    except Exception as exc:
        print(f"Anahtar bilgisi alınamadı ({exc.__class__.__name__}). Kalan limit: bilinmiyor.")
        return 1
    limit, used, remaining = usd(data.get("limit")), usd(data.get("usage")), usd(data.get("limit_remaining"))
    show("Anahtar limiti (limit)", limit)
    show("Anahtar kullanımı (usage)", used)
    show("Kalan limit (limit_remaining)", remaining)
    print("Hesap toplam kredisi: bilinmiyor (bu uç nokta hesap kredisini vermez).")
    need = Decimal(RESERVATION_MICRO) / Decimal(1_000_000)
    if data.get("limit") is None and data.get("limit_remaining") is None:
        print(f"Karşılaştırma: anahtarda harcama limiti tanımlı değil (null); {need} USD rezervasyonu anahtar limitine "
              "takılmaz, ancak hesap kredisi bilinmediğinden yeterlilik doğrulanamadı.")
    elif remaining is None:
        print("Karşılaştırma: kalan limit doğrulanamadı (bilinmiyor).")
    else:
        verdict = "YETERLİ" if remaining >= need else "YETERSİZ"
        print(f"Karşılaştırma: kalan {remaining} USD vs rezervasyon {need} USD (23611 mikro-USD) -> {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
