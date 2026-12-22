"""Keşif koşusu: sorgular -> ham yanıtlar (raw/) -> birleştirilmiş aday havuzu -> doğrulama.

Ham API yanıtları rawstore ile bir kez yazılır; analiz katmanı yalnız work/<run>/ altındaki türev
JSON/Markdown dosyalarıyla çalışır.
"""
from __future__ import annotations

import html
import json
import os
import tomllib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .. import rawstore
from . import http, sources

# Dergi listeleri: kabul ölçütü dış hakem süreci gerektirdiği bilinen ulusal kayıtlar.
# Bu bir DOLAYLI kanıttır (dergi düzeyi; makale düzeyi değil).
INDIRECT_PEER_REVIEW_LISTS = {
    "norway-1": "Norveç Bilimsel Yayın Kanalları Kaydı, düzey 1",
    "norway-2": "Norveç Bilimsel Yayın Kanalları Kaydı, düzey 2",
    "jufo-1": "Finlandiya JUFO, düzey 1",
    "jufo-2": "Finlandiya JUFO, düzey 2",
    "jufo-3": "Finlandiya JUFO, düzey 3",
}
OA_OK_STATUSES = {"gold", "diamond", "hybrid", "green", "bronze"}


def now_local(tz: str) -> str:
    return datetime.now(ZoneInfo(tz)).isoformat(timespec="seconds")


def load_queries(work: Path) -> dict:
    with (work / "sorgular.toml").open("rb") as fh:
        return tomllib.load(fh)


def _store_raw(raw_dir: Path, run_date: str, name: str, resp: http.Response) -> tuple[str, str]:
    path, digest = rawstore.store(raw_dir, run_date, name, resp.body)
    return str(path), digest


def _key(rec: dict) -> str:
    return f"doi:{rec['doi']}" if rec.get("doi") else f"t:{sources.norm_title(rec.get('title'))}|{rec.get('year')}"


# Kaynaklar arası çelişki denetlenen alanlar. Çelişen değer üzerine yazılmaz; ayrı saklanır.
CONFLICT_FIELDS = ("title", "year", "venue", "authors")
_SKIP_MERGE = ("found_via", "kaynak_servis", "temel_kaynak_adayi", "celiskiler", "alan_kaynagi", "aday_no")


def _differs(field: str, a, b) -> bool:
    if field in ("title", "venue"):
        def n(x):
            return sources.norm_title(html.unescape(str(x)).replace("&", " and "))
        return n(a) != n(b)
    if field == "authors":
        return _first_family(a) != _first_family(b)
    return a != b


def _merge(base: dict, extra: dict) -> None:
    """Boş alanı diğer kayıttan doldurur (alanın kaynağını yazar); dolu ve farklı alanı DEĞİŞTİRMEZ,
    'celiskiler' listesine ayrı değer olarak ekler. Uyumsuz üst veri tek doğru kayıt gibi birleştirilmez."""
    src = extra.get("kaynak_servis")
    via = (extra.get("found_via") or [{}])[0].get("sorgu")
    for k, v in extra.items():
        if k in _SKIP_MERGE or v in (None, "", []):
            continue
        b = base.get(k)
        if b in (None, "", []):
            base[k] = v
            base.setdefault("alan_kaynagi", {})[k] = f"{src} ({via})"
        elif k in CONFLICT_FIELDS and _differs(k, b, v):
            c = {"alan": k, "deger": v, "kaynak": src, "sorgu": via}
            lst = base.setdefault("celiskiler", [])
            if not any(x["alan"] == k and x["deger"] == v for x in lst):
                lst.append(c)


QUERY_KEYS = ("servis", "ifade", "alan", "yil", "adet", "ek_filtre", "dosya")


def _atomik_yaz(p: Path, veri) -> None:
    """JSON'u geçici dosyaya yazıp os.replace ile yayımlar: kesintide yarım dosya kalmaz."""
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def _previous_entries(work: Path) -> dict[str, dict]:
    """Önceki başarılı sorgular: girdi değişmediyse ve ham dosya sağlamsa ağ çağrısı tekrarlanmaz."""
    f = work / "tarama_kaydi.json"
    if not f.exists():
        return {}
    prev = json.loads(f.read_text(encoding="utf-8"))
    return {e["id"]: e for e in prev.get("sorgular", []) if not e.get("hata") and e.get("raw_path")}


def _same_inputs(item: dict, prev: dict) -> bool:
    return all(prev.get("girdi", {}).get(k) == item.get(k) for k in QUERY_KEYS)


def _tag(item: dict, recs: list[dict], entry: dict) -> list[dict]:
    """Sıra bilgisini ekler; sorguda 'on_filtre' varsa başlık+özet üzerinde regex ön-filtresi uygular.

    Ön-filtre yalnız Boolean desteklemeyen servisler (Crossref ilgililik araması) için kullanılır ve
    elenen kayıt sayısı tarama kaydına yazılır. Bu bir anlamsal eleme değildir.
    """
    import re
    pats = [re.compile(p, re.IGNORECASE) for p in item.get("on_filtre", [])]
    kept = []
    for rank, r in enumerate(recs, 1):
        if pats and not any(p.search(f"{r.get('title') or ''} {r.get('abstract') or ''}") for p in pats):
            continue
        r["found_via"] = [{"sorgu": item["id"], "sira": rank}]
        r["kaynak_servis"] = item["servis"]
        r["temel_kaynak_adayi"] = bool(item.get("temel_kaynak"))
        kept.append(r)
    if pats:
        entry["on_filtre"] = item["on_filtre"]
        entry["on_filtre_elenen"] = len(recs) - len(kept)
    entry["havuza_aday"] = len(kept)
    return kept


ICEAKTARIM_KLASORU = "iceaktarim"


def dosya_yolu(work: Path, rel: str) -> Path:
    """Dosya sorgusunun yolu: proje kökündeki iceaktarim/ altında olmalı (Git dışı, lisanslı dışa aktarım)."""
    kok = work.resolve().parents[1]
    yol = (kok / rel).resolve()
    if not yol.is_relative_to((kok / ICEAKTARIM_KLASORU).resolve()):
        raise ValueError(f"Dosya sorgusu yalnız {ICEAKTARIM_KLASORU}/ altındaki dosyayı okuyabilir: {rel}")
    return yol


def _dosya_kayitlari(item: dict, entry: dict, work: Path, raw_dir: Path, run_date: str,
                     prev: dict | None, kalan_istek: int) -> tuple[list[dict], int]:
    """WoS/Scopus dışa aktarma dosyası -> kayıtlar. Dosyadan yalnız künye okunur; DOI'li kayıtların açık üst verisi
    (özet dahil) OpenAlex'ten DOI ile alınır. Dosya raw/'a KOPYALANMAZ; yalnız SHA-256'sı kaydedilir. Döner:
    (kayıtlar, yapılan istek sayısı)."""
    from . import iceaktar
    oku = iceaktar.oku(dosya_yolu(work, item["dosya"]))
    vt = item.get("veritabani") or "belirtilmemiş"
    entry.update(dosya=item["dosya"], veritabani=vt, bicim=oku["bicim"], dosya_sha256=oku["sha256"],
                 dosya_kayit=len(oku["kayitlar"]), dosya_doi=oku["doi_sayisi"])
    dois = list(dict.fromkeys(k["doi"] for k in oku["kayitlar"] if k["doi"]))
    sonuc, istek = [], 0
    if (prev and prev.get("dosya_sha256") == oku["sha256"] and prev.get("raw_path")
            and rawstore.verify(Path(prev["raw_path"]), prev["raw_sha256"])):
        sonuc = json.loads(Path(prev["raw_path"]).read_text(encoding="utf-8")).get("results", [])
        entry.update(raw_path=prev["raw_path"], raw_sha256=prev["raw_sha256"],
                     onbellek="Dosya değişmedi; önceki OpenAlex yanıtı yeniden kullanıldı (ağ çağrısı yok).")
    elif dois:
        for i in range(0, len(dois), 50):
            if istek >= kalan_istek:
                entry["uyari"] = "İstek tavanı doldu; DOI eşleştirmesi yarım kaldı (kalanlar yalnız künye)."
                break
            _, res = sources.openalex_by_dois(dois[i:i + 50])
            sonuc += res
            istek += 1
        govde = json.dumps({"kaynak": "openalex doi eşleştirmesi", "dosya_sha256": oku["sha256"],
                            "results": sonuc}, ensure_ascii=False).encode("utf-8")
        path, digest = rawstore.store(raw_dir, run_date, f"{item['id']}_dosya_openalex.json", govde)
        entry.update(raw_path=str(path), raw_sha256=digest)
    eslesen = {r["doi"]: r for r in (sources.openalex_to_record(w) for w in sonuc) if r.get("doi")}
    yil = item.get("yil")
    recs, yil_disi = [], 0
    for k in oku["kayitlar"]:
        r = eslesen.get(k["doi"]) if k["doi"] else None
        if r is None:
            r = dict({a: k[a] for a in iceaktar.KUNYE_ALANLARI}, abstract=None, abstract_source=None, found_via=[])
        else:
            r = dict(r)
        if yil and r.get("year") and not (yil[0] <= r["year"] <= yil[1]):
            yil_disi += 1
            continue
        r["dis_dizin"] = vt
        recs.append(r)
    entry.update(doi_eslesen=len(eslesen), yalniz_kunye=sum(1 for r in recs if not r.get("openalex_id")),
                 yil_disi_elenen=yil_disi, alinan=len(recs), sonuc_sayisi=len(oku["kayitlar"]), maliyet_usd=None)
    return recs, istek


def validate_only(q: dict, only: str | None) -> None:
    """'--sorgu' kimliği sorgular.toml'da yoksa ağ çağrısı ve dosya yazımından önce reddeder."""
    if only is None:
        return
    known = [it["id"] for it in q.get("sorgu", [])]
    if only not in known:
        raise ValueError(f"Bilinmeyen sorgu kimliği: {only!r}. sorgular.toml kimlikleri: {', '.join(known)}")


def discover(work: Path, raw_dir: Path, run_date: str, tz: str, budget: dict, mailto: str = "",
             force: bool = False, only: str | None = None) -> dict:
    """only verilirse yalnız o sorgu ağ çağrısına uygundur; diğerleri yalnız geçerli önbellekten gelir,
    önbelleği eksik/bozuk olanlar 'kapsam dışı' kaydıyla atlanır. force yalnız seçilen sorguya uygulanır."""
    q = load_queries(work)
    validate_only(q, only)
    previous = _previous_entries(work)
    max_requests = int(budget.get("max_requests", 30))
    min_remaining_usd = float(budget.get("openalex_min_remaining_usd", 0.02))
    log = {"baslangic": now_local(tz), "sorgular": [], "hatalar": [], "uyarilar": []}
    if only is not None:
        log["secili_sorgu"] = only
    lf = work / "tarama_kaydi.json"
    prevlog = json.loads(lf.read_text(encoding="utf-8")) if lf.exists() else {}
    # Geçmiş korunur: doğrulama kayıtları ve girdisi değişen (yeniden çalıştırılan) sorguların eski kayıtları.
    for k in ("dogrulama", "dogrulama_gecmisi", "onceki_sorgular"):
        if k in prevlog:
            log[k] = prevlog[k]
    cur_inputs = {it["id"]: it for it in q["sorgu"]}
    for e in prevlog.get("sorgular", []):
        it = cur_inputs.get(e["id"])
        if e.get("raw_path") and (it is None or not _same_inputs(it, e)):
            log.setdefault("onceki_sorgular", []).append(dict(e, degisti=now_local(tz)))
    per_query: list[tuple[str, list[dict]]] = []
    requests_made = 0

    for item in q["sorgu"]:
        entry = {k: item.get(k) for k in ("id", "servis", "dil", "ifade", "alan", "yil", "amac", "ek_filtre")}
        if item["servis"] == "openalex" and not entry["alan"]:
            entry["alan"] = "search.title_and_abstract"
        entry["girdi"] = {k: item.get(k) for k in QUERY_KEYS}
        entry["zaman"] = now_local(tz)
        selected = only is None or item["id"] == only
        prev = None if (force and selected) else previous.get(item["id"])
        if item["servis"] == "dosya":
            try:
                recs, n = _dosya_kayitlari(item, entry, work, raw_dir, run_date, prev,
                                           max_requests - requests_made if selected else 0)
                requests_made += n
                per_query.append((item["id"], _tag(item, recs, entry)))
            except (http.HttpError, ValueError, KeyError, OSError) as exc:
                entry["hata"] = str(exc)
                log["hatalar"].append(f"{item['id']}: {exc}")
            log["sorgular"].append(entry)
            continue
        if prev and _same_inputs(item, prev) and rawstore.verify(Path(prev["raw_path"]), prev["raw_sha256"]):
            body = json.loads(Path(prev["raw_path"]).read_text(encoding="utf-8"))
            if item["servis"] == "openalex":
                recs = [sources.openalex_to_record(w) for w in body.get("results", [])]
            else:
                recs = [sources.crossref_to_record(it) for it in body.get("message", {}).get("items", [])]
            for k in ("sonuc_sayisi", "maliyet_usd", "kalan_gunluk_usd", "oql", "not", "raw_path", "raw_sha256", "alinan", "http", "zaman"):
                if k in prev:
                    entry[k] = prev[k]
            entry["onbellek"] = "Girdi değişmedi; önceki ham yanıt yeniden kullanıldı (ağ çağrısı yok)."
            per_query.append((item["id"], _tag(item, recs, entry)))
            log["sorgular"].append(entry)
            continue
        if not selected:
            log["uyarilar"].append(f"--sorgu {only}: {item['id']} kapsam dışı; geçerli önbellek yok, ağ çağrısı yapılmadı.")
            entry["hata"] = f"çalıştırılmadı (kapsam dışı: --sorgu {only})"
            entry["kapsam_disi"] = True
            log["sorgular"].append(entry)
            continue
        if requests_made >= max_requests:
            log["uyarilar"].append(f"İstek tavanı ({max_requests}) doldu; {item['id']} çalıştırılmadı.")
            entry["hata"] = "çalıştırılmadı (istek tavanı)"
            log["sorgular"].append(entry)
            continue
        try:
            yil = tuple(item["yil"])
            if item["servis"] == "openalex":
                resp, results = sources.openalex_search(item["ifade"], yil, per_page=item.get("adet", 25),
                                                        field=entry["alan"], extra_filter=item.get("ek_filtre", ""))
                recs = [sources.openalex_to_record(w) for w in results]
                rem = resp.meta.get("remaining_usd")
                entry.update(sonuc_sayisi=resp.meta["count"], maliyet_usd=resp.meta["cost_usd"],
                             kalan_gunluk_usd=rem, oql=resp.meta["oql"])
                if resp.meta.get("notice_present"):
                    entry["not"] = "Yanıtta 'notice' alanı vardı (API anahtarı önerisi); veri olarak kaydedildi, uygulanmadı."
            elif item["servis"] == "crossref":
                resp, items = sources.crossref_search(item["ifade"], yil[0], yil[1],
                                                      rows=item.get("adet", 20), mailto=mailto)
                recs = [sources.crossref_to_record(it) for it in items]
                entry.update(sonuc_sayisi=resp.meta["count"], maliyet_usd=0.0)
                rem = None
            else:
                raise ValueError(f"Bilinmeyen servis: {item['servis']}")
            requests_made += 1
            entry["raw_path"], entry["raw_sha256"] = _store_raw(raw_dir, run_date, f"{item['id']}_{item['servis']}.json", resp)
            entry["alinan"] = len(recs)
            entry["http"] = resp.status
            per_query.append((item["id"], _tag(item, recs, entry)))
            if rem is not None and float(rem) < min_remaining_usd:
                log["uyarilar"].append(f"OpenAlex kalan günlük bütçe {rem} $; kalan OpenAlex sorguları durduruldu.")
                max_requests = requests_made  # güvenli dur
        except (http.HttpError, ValueError, KeyError) as exc:
            entry["hata"] = str(exc)
            log["hatalar"].append(f"{item['id']}: {exc}")
        log["sorgular"].append(entry)

    # Önceki sorgu sürümlerinin kayıtları havuzdan düşmez (kaynak dizini değişse bile): en sona eklenir,
    # found_via'da '<id>@onceki' olarak işaretlenir. Ağ çağrısı yok; ham yanıt SHA-256 ile doğrulanır.
    by_id = {it["id"]: it for it in q["sorgu"]}
    for e in log.get("onceki_sorgular", []):
        if not (e.get("raw_path") and rawstore.verify(Path(e["raw_path"]), e["raw_sha256"])):
            continue
        body = json.loads(Path(e["raw_path"]).read_text(encoding="utf-8"))
        if e["servis"] in ("openalex", "dosya"):
            recs = [sources.openalex_to_record(w) for w in body.get("results", [])]
        else:
            recs = [sources.crossref_to_record(it) for it in body.get("message", {}).get("items", [])]
        item = dict(by_id.get(e["id"], {}), id=f"{e['id']}@onceki", servis=e["servis"])
        per_query.append((item["id"], _tag(item, recs, {})))

    # Birleştirme (DOI, yoksa normalize başlık+yıl) ve sıra-sıra (round-robin) havuz seçimi.
    merged: dict[str, dict] = {}
    order: list[str] = []
    depth = max((len(r) for _, r in per_query), default=0)
    for rank in range(depth):
        for _, recs in per_query:
            if rank >= len(recs):
                continue
            rec = recs[rank]
            if not rec.get("title"):
                continue
            k = _key(rec)
            if k in merged:
                merged[k]["found_via"].extend(rec["found_via"])
                merged[k]["temel_kaynak_adayi"] |= rec["temel_kaynak_adayi"]
                _merge(merged[k], rec)
            else:
                merged[k] = rec
                order.append(k)
    unique_total = len(order)
    registry = assign_stable_ids(work, order, merged, now_local(tz))
    candidates = []
    for pos, k in enumerate(order, 1):
        rec = merged[k]
        rec["havuz_sirasi"] = pos  # sıra-sıra (round-robin) birleştirme sırası; kimlik DEĞİLDİR
        candidates.append(rec)
    if "max_aday" in q:
        log["uyarilar"].append("sorgular.toml 'max_aday' artık havuzu kesmez; tüm tekil kayıtlar kaydedilir.")
    log.update(bitis=now_local(tz), istek_sayisi=requests_made,
               onbellekten=sum(1 for e in log["sorgular"] if e.get("onbellek")), tekil_kayit=unique_total,
               havuza_alinan=len(candidates), havuz_disi=0, yeni_kimlik=registry["_yeni"],
               tekrar_birlesen=sum(len(r) for _, r in per_query) - unique_total)
    _atomik_yaz(work / "adaylar.json", candidates)
    _atomik_yaz(work / "tarama_kaydi.json", log)
    return log


def _code_num(code: str) -> int:
    return int(code[1:])


def assign_stable_ids(work: Path, order: list[str], merged: dict[str, dict], when: str) -> dict:
    """Sabit kaynak kimliği. work/<run>/kimlik_kaydi.json yalnız eklenir: bir kimlik bir kez verilir,
    yeniden sıralamada değişmez, başka kayda devredilmez. Eşleşme: anahtar (DOI / başlık+yıl), sonra OpenAlex kimliği.
    Kayıt yoksa ve eski adaylar.json varsa mevcut kimlikler tohum olarak alınır."""
    f = work / "kimlik_kaydi.json"
    if f.exists():
        reg = json.loads(f.read_text(encoding="utf-8"))
    else:
        reg = {"aciklama": "Sabit aday kimlikleri; yalnız eklenir, silinmez/yeniden atanmaz.", "kayitlar": {}}
        prev = work / "adaylar.json"
        if prev.exists():
            for r in json.loads(prev.read_text(encoding="utf-8")):
                if r.get("aday_no"):
                    reg["kayitlar"][_key(r)] = {"id": r["aday_no"], "openalex_id": r.get("openalex_id"),
                                                "baslik": r.get("title"), "atama": f"tohum: önceki adaylar.json ({when})"}
    by_oa = {v.get("openalex_id"): k for k, v in reg["kayitlar"].items() if v.get("openalex_id")}
    used = {v["id"] for v in reg["kayitlar"].values()}
    nxt = max((_code_num(c) for c in used), default=0) + 1
    new = 0
    for k in order:
        rec = merged[k]
        if k not in reg["kayitlar"] and rec.get("openalex_id") in by_oa:
            reg["kayitlar"][k] = dict(reg["kayitlar"][by_oa[rec["openalex_id"]]], takma_anahtar=True)
        if k not in reg["kayitlar"]:
            reg["kayitlar"][k] = {"id": f"A{nxt:02d}", "openalex_id": rec.get("openalex_id"),
                                  "baslik": rec.get("title"), "atama": when}
            nxt += 1
            new += 1
        rec["aday_no"] = reg["kayitlar"][k]["id"]
    _atomik_yaz(f, reg)
    reg["_yeni"] = new
    return reg


# ------------------------------------------------------------------ doğrulama / zenginleştirme
def _first_family(names: list[str]) -> str:
    return sources.norm_title(names[0].split()[-1]) if names else ""


def peer_review(rec: dict, doaj: dict | None) -> tuple[str, str]:
    """(durum, kanıt). DOI veya 'journal-article' etiketi tek başına kanıt sayılmaz."""
    if rec.get("venue_type") not in ("journal", None):
        return "belirsiz", f"Yayın yeri türü '{rec.get('venue_type')}'; dergi değil, hakem süreci belgelenmedi."
    if doaj:
        ed = (doaj.get("bibjson") or {}).get("editorial") or {}
        proc = ed.get("review_process") or []
        if proc:
            return "dolayli", (f"DOAJ dergi kaydı (dizin beyanı): {', '.join(proc)}; politika: {ed.get('review_url') or 'belirtilmemiş'}. "
                              "Dergi düzeyinde; politika sayfası ayrıca okunmalı (check-pages).")
    lists = [INDIRECT_PEER_REVIEW_LISTS[x] for x in rec.get("venue_listed_in", []) if x in INDIRECT_PEER_REVIEW_LISTS]
    if lists:
        return "dolayli", ("Dergi, kabul ölçütü dış hakem süreci olan kayıtta: " + "; ".join(lists)
                           + ". Dergi düzeyinde dolaylı kanıt; dergi sayfasından teyit önerilir.")
    return "belirsiz", ("DOAJ'da hakem süreci kaydı bulunamadı (bu, hakemsizlik kanıtı değildir) ve hakem şartlı "
                        "ulusal kayıtlarda bulunamadı; dergi politikası elle kontrol edilmeli.")


def check_link(url: str) -> dict:
    try:
        r = http.get(url, timeout=20, retries=1, max_bytes=4096,
                     extra_headers={"Accept": "application/pdf,text/html;q=0.9,*/*;q=0.5"})
        return {"url": url, "http": r.status, "content_type": r.headers.get("content-type"), "final_url": r.url}
    except http.HttpError as exc:
        return {"url": url, "http": exc.status, "hata": str(exc)}


def enrich(work: Path, raw_dir: Path, run_date: str, tz: str, mailto: str = "", force: bool = False,
           ids: set[str] | None = None) -> list[dict]:
    """ids verilirse yalnız o adaylar doğrulanır (ağ çağrısını gerekli kayıtlarla sınırlamak için);
    diğerleri ve önceki doğrulama sonuçları olduğu gibi kalır. Önbellek: Crossref yanıtı raw/'da sağlamsa, DOAJ sonucu ve bağlantı kontrolü work/ önbelleğinde
    varsa yeniden ağ çağrısı yapılmaz (girdi = DOI / ISSN / URL)."""
    cands = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
    cache_file = work / "dogrulama_onbellek.json"
    cache = {"doaj": {}, "link": {}, "crossref": {}}
    if cache_file.exists() and not force:
        cache.update(json.loads(cache_file.read_text(encoding="utf-8")))
    doaj_cache: dict[str, dict | None] = cache["doaj"]
    log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
    log.setdefault("dogrulama", {"baslangic": now_local(tz), "crossref_istek": 0, "doaj_istek": 0, "baglanti_kontrol": 0, "hatalar": []})
    if log["dogrulama"].get("bitis"):
        log.setdefault("dogrulama_gecmisi", []).append(dict(log["dogrulama"]))
    log["dogrulama"] = {}
    dl = log["dogrulama"]
    dl.update(kapsam=sorted(ids, key=_code_num) if ids is not None else "tum", baslangic=now_local(tz), crossref_istek=0, doaj_istek=0, baglanti_kontrol=0, hatalar=[], onbellek_kullanim=0)

    for rec in cands:
        if ids is not None and rec["aday_no"] not in ids:
            continue
        v: dict = {"crossref": None}
        # 1) Crossref DOI kaydıyla künye karşılaştırması
        if rec.get("doi"):
            try:
                hit = cache["crossref"].get(rec["doi"])
                if hit and rawstore.verify(Path(hit[0]), hit[1]):
                    path, sha = hit
                    msg = json.loads(Path(path).read_text(encoding="utf-8")).get("message", {})
                    dl["onbellek_kullanim"] += 1
                else:
                    resp, msg = sources.crossref_work(rec["doi"], mailto)
                    dl["crossref_istek"] += 1
                    path, sha = _store_raw(raw_dir, run_date, f"crossref_doi_{rec['aday_no']}.json", resp)
                    cache["crossref"][rec["doi"]] = [path, sha]
                cr = sources.crossref_to_record(msg)
                v["crossref"] = {
                    "bulundu": True, "raw_path": path, "raw_sha256": sha,
                    "baslik_eslesir": sources.norm_title(cr["title"]) == sources.norm_title(rec["title"]),
                    "yil_crossref": cr["year"], "yil_eslesir": cr["year"] == rec.get("year"),
                    "dergi_crossref": cr["venue"],
                    "dergi_eslesir": sources.norm_title(cr["venue"]) == sources.norm_title(rec.get("venue")),
                    "ilk_yazar_eslesir": _first_family(cr["authors"]) == _first_family(rec.get("authors", [])),
                    "yazarlar_crossref": cr["authors"], "tur_crossref": cr["work_type"],
                    "cilt": cr["volume"], "sayi": cr["issue"], "sayfa": cr["pages"],
                }
                for k_src, k_dst in (("issn", "issn"), ("volume", "volume"), ("issue", "issue"), ("pages", "pages"), ("publisher", "publisher")):
                    if not rec.get(k_dst) and cr.get(k_src):
                        rec[k_dst] = cr[k_src]
                if not rec.get("abstract") and cr.get("abstract"):
                    rec["abstract"], rec["abstract_source"] = cr["abstract"], "crossref"
            except http.HttpError as exc:
                v["crossref"] = {"bulundu": False, "hata": str(exc)}
                if exc.status == 404:
                    # Kalıcı sonuç: DOI Crossref'te kayıtlı değil. Aday için kayda geçer, taramayı bloke etmez
                    # (hakemlilik/künye eleme adımında bu bilgiyle değerlendirilir).
                    v["crossref"]["kalici"] = True
                    dl.setdefault("bulunamayan", []).append(f"{rec['aday_no']} crossref 404: {rec['doi']}")
                else:
                    dl["hatalar"].append(f"{rec['aday_no']} crossref: {exc}")
        # 2) DOAJ dergi kaydı (hakem süreci beyanı)
        doaj_rec = None
        for issn in rec.get("issn") or []:
            if issn not in doaj_cache:
                try:
                    resp, doaj_cache[issn] = sources.doaj_journal(issn)
                    dl["doaj_istek"] += 1
                    if doaj_cache[issn]:
                        _store_raw(raw_dir, run_date, f"doaj_{issn}.json", resp)
                except http.HttpError as exc:
                    # Geçici ağ hatası önbelleğe yazılmaz: sonraki enrich bu ISSN'i yeniden sorgular.
                    dl["hatalar"].append(f"{rec['aday_no']} doaj {issn}: {exc}")
                    continue
            if doaj_cache.get(issn):
                doaj_rec = doaj_cache[issn]
                break
        v["doaj_kaydi"] = bool(doaj_rec)
        rec["peer_review_status"], rec["peer_review_evidence"] = peer_review(rec, doaj_rec)
        # 3) Yasal açık erişim bağlantısı kontrolü (yalnız ilk 4 KB okunur, indirilmez)
        link = None
        if rec.get("is_oa") and rec.get("oa_status") in OA_OK_STATUSES:
            url = rec.get("oa_pdf_url") or rec.get("oa_url") or rec.get("oa_landing_url")
            if url:
                if url in cache["link"]:
                    link = cache["link"][url]
                    dl["onbellek_kullanim"] += 1
                else:
                    link = check_link(url)
                    link["zaman"] = now_local(tz)
                    cache["link"][url] = link
                    dl["baglanti_kontrol"] += 1
        v["oa_baglanti"] = link
        ok = bool(link and link.get("http") and 200 <= link["http"] < 300)
        ctype = (link or {}).get("content_type") or ""
        if ok and link["url"] == rec.get("oa_pdf_url") and "pdf" not in ctype:
            ok = False  # PDF bağlantısı PDF döndürmedi: tam metin kanıtlanmış sayılmaz
            link["not"] = f"PDF bağlantısı '{ctype}' döndürdü"
        elif ok and "pdf" not in ctype:
            ok = False  # HTML açılış sayfası yanıt verdi; tam metnin orada olduğu bu adımda kanıtlanmadı
            link["not"] = "HTML sayfa yanıt verdi; tam metin varlığı ve makale eşleşmesi 'fulltext' kontrolüne bırakıldı"
        if ok:
            rec["access_level"] = "tam_metin"
            rec["access_note"] = f"Yasal açık erişim ({rec['oa_status']}, lisans: {rec.get('oa_license') or 'belirtilmemiş'}); bağlantı yanıt verdi. Tam metin henüz indirilmedi/okunmadı."
        else:
            rec["access_level"] = "yalnizca_ozet" if rec.get("abstract") else "yalnizca_kunye"
            if link:
                why = link.get("not") or link.get("http") or link.get("hata")
                rec["access_note"] = (f"OA olarak işaretli ({rec.get('oa_status')}) ama bağlantı otomatik kontrolde doğrulanamadı "
                                      f"({why}); tarayıcıda elle kontrol edilmeli: {link['url']}")
            elif rec.get("is_oa"):
                rec["access_note"] = f"OA durumu '{rec.get('oa_status')}', bağlantı yok."
            else:
                rec["access_note"] = "Açık erişim tam metin bulunamadı (OpenAlex: kapalı/bilinmiyor)."
        rec["dogrulama"] = v
    dl["bitis"] = now_local(tz)
    _atomik_yaz(cache_file, cache)
    _atomik_yaz(work / "adaylar.json", cands)
    _atomik_yaz(work / "tarama_kaydi.json", log)
    return cands
