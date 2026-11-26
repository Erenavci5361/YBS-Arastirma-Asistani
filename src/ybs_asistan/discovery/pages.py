"""Seçili adaylar için sayfa kontrolü: makale eşleşmesi, yasal OA tam metin, dergi hakem politikası.

Sonuç work/<run>/sayfa_kontrol.json. Aynı URL ikinci kez istenmez (force hariç). Erişim engeli aşılmaz.
"""
from __future__ import annotations

import json
import tomllib
import urllib.parse
from pathlib import Path

from .. import rawstore
from . import pagecheck as pc
from . import sources
from .collect import _code_num, now_local


def crossref_assertions(rec: dict) -> dict:
    cr = (rec.get("dogrulama") or {}).get("crossref") or {}
    if not cr.get("raw_path") or not rawstore.verify(Path(cr["raw_path"]), cr["raw_sha256"]):
        return {}
    msg = json.loads(Path(cr["raw_path"]).read_text(encoding="utf-8")).get("message", {})
    out: dict = {"crossref_tur": msg.get("type")}
    for a in msg.get("assertion", []) or []:
        if a.get("name") in ("received", "revised", "accepted", "published", "first_online",
                             "peerreview_statement", "aims_and_scope_url"):
            out[a["name"]] = a.get("value")
    return out


def journal_key(rec: dict) -> str:
    return (rec.get("issn_l") or (rec.get("issn") or [None])[0]
            or sources.norm_title(rec.get("venue") or "") or rec["aday_no"])


def _alt_locations(rec, tried_page, tried_pdf, ucache, stats, raw_dir, run_date, tz, cid) -> list[dict]:
    """OpenAlex tekil kayıt (ücretsiz uç nokta) üzerinden diğer yasal OA konumları; her biri eşleşme için denetlenir."""
    from . import http as _http
    wid = rec["openalex_id"].rsplit("/", 1)[-1]
    key = f"openalex_konum:{wid}"
    if key not in ucache:
        url = f"https://api.openalex.org/works/{wid}?select=id,locations"
        try:
            r = _http.get(url)
            path, sha = rawstore.store(raw_dir, run_date, f"openalex_konum_{cid}.json", r.body)
            ucache[key] = {"url": url, "http": r.status, "raw_path": str(path), "raw_sha256": sha,
                           "maliyet_usd": (r.json().get("meta") or {}).get("cost_usd"), "zaman": now_local(tz),
                           "locations": r.json().get("locations", [])}
        except _http.HttpError as exc:
            ucache[key] = {"url": url, "http": exc.status, "hata": str(exc), "locations": []}
        stats["istek"] += 1
    out = []
    for loc in ucache[key].get("locations", []):
        if not loc.get("is_oa"):
            continue
        src = (loc.get("source") or {}).get("display_name")
        item = {"kaynak": src, "surum": loc.get("version"), "lisans": loc.get("license"), "kontrol_tarihi": now_local(tz),
                "pdf_url": loc.get("pdf_url"), "landing_url": loc.get("landing_page_url")}
        target = loc.get("pdf_url")
        if target and target != tried_pdf:
            k2 = "pdfkimlik:" + target
            if k2 not in ucache:
                res, _ = pc.fetch_pdf(target, raw_dir, run_date, f"pdf_{cid}_alt.pdf", now_local(tz), rec)
                stats["istek"] += 1
                ucache[k2] = res
            item["pdf_kimlik"] = ucache[k2]
        elif loc.get("landing_page_url") and loc["landing_page_url"] != tried_page:
            lu = loc["landing_page_url"]
            if lu not in ucache:
                res, body = pc.fetch(lu, raw_dir, run_date, f"sayfa_{cid}_alt.html", now_local(tz))
                stats["istek"] += 1
                ucache[lu] = res
            res = ucache[lu]
            ok = res.get("raw_path") and rawstore.verify(Path(res["raw_path"]), res["raw_sha256"])
            if ok and "html" in (res.get("content_type") or ""):
                page = pc.parse(Path(res["raw_path"]).read_bytes(), res["content_type"])
                item["eslesme"] = pc.article_match(page, rec)
                item["tam_metin_isaretleri"] = pc.fulltext_markers(page)
                pm = item["tam_metin_isaretleri"].get("pdf_meta")
                if item["eslesme"].get("eslesir") and pm:  # eşleşen depo sayfasının kendi PDF bağlantısı
                    pm = urllib.parse.urljoin(res.get("final_url") or lu, pm)
                    k3 = "pdfkimlik:" + pm
                    if k3 not in ucache:
                        r3, _ = pc.fetch_pdf(pm, raw_dir, run_date, f"pdf_{cid}_depo.pdf", now_local(tz), rec)
                        stats["istek"] += 1
                        ucache[k3] = r3
                    item["pdf_url"] = pm
                    item["pdf_kimlik"] = ucache[k3]
            item["http"] = res.get("http")
        out.append(item)
    return out


def check_pages(work: Path, raw_dir: Path, run_date: str, tz: str, ids: set[str], force: bool = False,
                locations: bool = False) -> dict:
    cands = {c["aday_no"]: c for c in json.loads((work / "adaylar.json").read_text(encoding="utf-8"))}
    f = work / "sayfa_kontrol.json"
    sk = (json.loads(f.read_text(encoding="utf-8")) if f.exists() and not force
          else {"sayfalar": {}, "dergiler": {}, "url_onbellek": {}})
    ucache = sk.setdefault("url_onbellek", {})
    cf = work / "dergi_politikalari.toml"
    curated = tomllib.loads(cf.read_text(encoding="utf-8")).get("dergi", {}) if cf.exists() else {}
    vf = work / "dogrulama_onbellek.json"
    doaj = json.loads(vf.read_text(encoding="utf-8")).get("doaj", {}) if vf.exists() else {}
    stats = {"istek": 0, "onbellek": 0}

    def get_page(url: str, name: str):
        if url in ucache:
            stats["onbellek"] += 1
            res = ucache[url]
            ok = res.get("raw_path") and rawstore.verify(Path(res["raw_path"]), res["raw_sha256"])
            return res, (Path(res["raw_path"]).read_bytes() if ok else None)
        res, body = pc.fetch(url, raw_dir, run_date, name, now_local(tz))
        stats["istek"] += 1
        ucache[url] = res
        return res, body

    for cid in sorted(ids, key=_code_num):
        rec = cands[cid]
        entry: dict = {"kontrol_tarihi": now_local(tz), "crossref_beyanlari": crossref_assertions(rec)}
        url = (rec.get("oa_landing_url") or rec.get("landing_url")
               or (f"https://doi.org/{rec['doi']}" if rec.get("doi") else None))
        if url:
            res, body = get_page(url, f"sayfa_{cid}.html")
            entry["makale_sayfasi"] = {k: res.get(k) for k in ("url", "final_url", "http", "content_type", "engel",
                                                               "hata", "raw_path", "zaman")}
            ctype = res.get("content_type") or ""
            if body and "html" in ctype:
                page = pc.parse(body, ctype)
                entry["eslesme"] = pc.article_match(page, rec)
                entry["tam_metin_isaretleri"] = pc.fulltext_markers(page)
                entry["makale_sayfasi_hakem_kesitleri"] = pc.peer_snippets(page, 2)
                entry["politika_baglantilari"] = pc.policy_links(page, res.get("final_url") or url)
            elif body and ctype.startswith("application/pdf"):
                entry["eslesme"] = {"eslesir": None, "not": "Bağlantı doğrudan PDF; meta etiketi yok."}
                # Normal PDF indirme akışıyla aynı kayıt: doğrulama, raw/ yolu, SHA-256, imza, metin_kimlik.
                pres = {k: res.get(k) for k in ("url", "final_url", "http", "content_type", "zaman")}
                pres.update(kaynak="makale URL'si doğrudan PDF döndürdü", alinan_bayt=len(body))
                if len(body) >= pc.MAX_HTML:            # sayfa getirme sınırında kesilmiş olabilir: geçerli sayılmaz
                    pres.update(durum=pc.PDF_TOO_BIG, hata=f"Sayfa getirme sınırı ({pc.MAX_HTML} bayt); "
                                                         "PDF kesilmiş olabilir, kaydedilmedi.")
                else:
                    pres, _ = pc.record_pdf(pres, body, raw_dir, run_date, f"pdf_{cid}.pdf", rec)
                entry["pdf_kimlik"] = pres
            # Springer kısa DOI adresi yalnız yönlendirme sayfası döndürür; yayıncının standart makale adresi denenir.
            fu = res.get("final_url") or ""
            if (rec.get("doi") and "link.springer.com/10." in fu
                    and not (entry.get("eslesme") or {}).get("eslesir")):
                alt = f"https://link.springer.com/article/{rec['doi']}"
                res2, body2 = get_page(alt, f"sayfa_{cid}_springer.html")
                entry["makale_sayfasi_alternatif"] = {k: res2.get(k) for k in ("url", "final_url", "http", "engel", "hata", "raw_path")}
                if body2 and "html" in (res2.get("content_type") or ""):
                    page = pc.parse(body2, res2["content_type"])
                    entry["eslesme"] = pc.article_match(page, rec)
                    entry["tam_metin_isaretleri"] = pc.fulltext_markers(page)
                    entry["makale_sayfasi_hakem_kesitleri"] = pc.peer_snippets(page, 2)
                    url = alt
        meta_pdf = (entry.get("tam_metin_isaretleri") or {}).get("pdf_meta")
        pdf_url = meta_pdf or rec.get("oa_pdf_url")
        if pdf_url:
            pdf_url = urllib.parse.urljoin(url or "", pdf_url)
            if pdf_url in ucache:
                stats["onbellek"] += 1
            else:
                ucache[pdf_url] = pc.pdf_probe(pdf_url, now_local(tz))
                stats["istek"] += 1
            entry["pdf"] = dict(ucache[pdf_url], kaynak="makale sayfası citation_pdf_url" if meta_pdf else "OpenAlex oa_pdf_url")
            if entry["pdf"].get("pdf"):
                # PDF'in bu makaleye ait olduğunu göstermek için tam dosya bir kez indirilir (raw/, değişmez).
                key = "pdfkimlik:" + pdf_url
                if key not in ucache:
                    res3, _ = pc.fetch_pdf(pdf_url, raw_dir, run_date, f"pdf_{cid}.pdf", now_local(tz), rec)
                    stats["istek"] += 1
                    ucache[key] = res3
                else:
                    stats["onbellek"] += 1
                entry["pdf_kimlik"] = ucache[key]
        # Dergi hakem politikası (dergi başına bir kez)
        jk = journal_key(rec)
        j = sk["dergiler"].setdefault(jk, {"dergi": rec.get("venue"), "adaylar": [], "kontroller": []})
        if cid not in j["adaylar"]:
            j["adaylar"].append(cid)
        cand_urls = []
        if curated.get(jk, {}).get("url"):
            cand_urls.append(("elle seçilmiş politika sayfası", curated[jk]["url"]))
        if entry["crossref_beyanlari"].get("aims_and_scope_url"):
            cand_urls.append(("Crossref yayıncı beyanı (aims_and_scope_url)", entry["crossref_beyanlari"]["aims_and_scope_url"]))
        for issn in rec.get("issn") or []:
            ed = ((doaj.get(issn) or {}).get("bibjson") or {}).get("editorial") or {}
            if ed.get("review_url"):
                cand_urls.append(("DOAJ kaydındaki review_url", ed["review_url"]))
                break
        for u in entry.get("politika_baglantilari", [])[:1]:
            cand_urls.append(("makale sayfasındaki politika bağlantısı", u))
        for k in j["kontroller"]:  # kesitler önbellekteki ham sayfadan yeniden çıkarılır (ağ yok)
            rp = k.get("raw_path")
            if rp and rawstore.verify(Path(rp), ucache.get(k["url"], {}).get("raw_sha256", "")):
                ct = ucache[k["url"]].get("content_type") or ""
                if "html" in ct:
                    k["hakem_kesitleri"] = pc.peer_snippets(pc.parse(Path(rp).read_bytes(), ct))
        if not any(k.get("hakem_kesitleri") for k in j["kontroller"]):
            done = {k["url"] for k in j["kontroller"]}
            for why, u in cand_urls:
                if u in done:
                    continue
                res, body = get_page(u, f"politika_{jk}.html")
                k = {"neden": why, **{x: res.get(x) for x in ("url", "final_url", "http", "engel", "hata", "raw_path", "zaman")}}
                if body and "html" in (res.get("content_type") or ""):
                    k["hakem_kesitleri"] = pc.peer_snippets(pc.parse(body, res["content_type"]))
                j["kontroller"].append(k)
                done.add(u)
                if k.get("hakem_kesitleri"):
                    break
        entry["dergi_anahtari"] = jk
        if locations and rec.get("openalex_id"):
            entry["alternatif_konumlar"] = _alt_locations(rec, url, pdf_url, ucache, stats, raw_dir, run_date, tz, cid)
        elif (sk["sayfalar"].get(cid) or {}).get("alternatif_konumlar"):
            # Bu çalıştırmada konumlar denetlenmedi: önceki sonuçlar (kendi kontrol tarihleriyle) korunur.
            entry["alternatif_konumlar"] = sk["sayfalar"][cid]["alternatif_konumlar"]
            entry["alternatif_konumlar_kaynagi"] = "önceki kontrol (bu çalıştırmada yenilenmedi)"
        sk["sayfalar"][cid] = entry
    sk["son_calisma"] = {"zaman": now_local(tz), **stats, "aday": len(ids)}
    f.write_text(json.dumps(sk, ensure_ascii=False, indent=1), encoding="utf-8")
    return sk
