"""Küçük HTTP istemcisi (yalnız standart kütüphane): oran sınırı, 429 geri çekilmesi, zaman aşımı."""
from __future__ import annotations

import http.client as http_client
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

USER_AGENT = "ybs-arastirma-asistani/0.1 (local academic research tool; python-urllib)"

# Resmi belgelere göre (2026-11-15 okundu): OpenAlex anahtarsız 10 istek/sn, Crossref public 5/sn ve
# eşzamanlılık 1, DOAJ 2/sn. Daha temkinli aralıklar kullanılır.
MIN_INTERVAL = {
    "api.openalex.org": 0.25,
    "api.crossref.org": 0.4,
    "doaj.org": 0.6,
}
_last_call: dict[str, float] = {}


class HttpError(RuntimeError):
    def __init__(self, url: str, status: int | None, message: str):
        super().__init__(f"{status} {message} <{url}>")
        self.url, self.status = url, status


@dataclass
class Response:
    url: str
    status: int
    headers: dict[str, str]
    body: bytes
    elapsed_s: float
    attempts: int = 1
    meta: dict = field(default_factory=dict)

    def json(self):
        return json.loads(self.body.decode("utf-8"))


def _throttle(host: str) -> None:
    gap = MIN_INTERVAL.get(host, 1.0)
    wait = _last_call.get(host, 0.0) + gap - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.monotonic()


def build_url(base: str, params: dict) -> str:
    clean = {k: v for k, v in params.items() if v not in (None, "")}
    return f"{base}?{urllib.parse.urlencode(clean)}" if clean else base


def guvenli_url(url: str) -> str:
    """Dış kaynaktan gelen URL'deki boşluk/denetim karakteri/ASCII dışı karakterleri yüzde kodlar (mevcut %XX
    kaçışları korunur). Örn. yayıncı PDF bağlantısında boşluk: http.client bunu reddeder."""
    p = urllib.parse.urlsplit(url.strip())
    yol = urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=-._~")
    sorgu = urllib.parse.quote(p.query, safe="=&%:@!$'()*+,;/?-._~")
    return urllib.parse.urlunsplit((p.scheme, p.netloc, yol, sorgu, ""))


def get(url: str, *, timeout: float = 30.0, retries: int = 3, method: str = "GET",
        extra_headers: dict | None = None, max_bytes: int | None = None) -> Response:
    istek_url = guvenli_url(url)
    host = urllib.parse.urlparse(istek_url).hostname or ""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    headers.update(extra_headers or {})
    attempt = 0
    while True:
        attempt += 1
        _throttle(host)
        try:
            req = urllib.request.Request(istek_url, headers=headers, method=method)
        except ValueError as exc:                 # şema yok vb.: yeniden deneme anlamsız
            raise HttpError(url, None, f"geçersiz URL: {exc}") from None
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read(max_bytes) if max_bytes else resp.read()
                return Response(resp.geturl(), resp.status, {k.lower(): v for k, v in resp.headers.items()},
                                body, time.monotonic() - t0, attempt)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt <= retries:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2.0 ** attempt
                time.sleep(min(delay, 60))
                continue
            raise HttpError(url, exc.code, exc.reason) from None
        except (http_client.InvalidURL, ValueError) as exc:   # kodlamadan sonra da geçersizse: kalıcı hata
            raise HttpError(url, None, f"geçersiz URL: {exc}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt <= retries:
                time.sleep(2.0 ** attempt)
                continue
            raise HttpError(url, None, f"bağlantı hatası: {exc}") from None
