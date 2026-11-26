"""Deterministik değerlendirme: aday üst verisi + uygunluk (eleyici) + sayfa kontrolü -> kaynak türü,
hakem kontrolü, erişim durumu ve kural tabanlı karar önerisi. Ağ çağrısı yapmaz.

Hakem durumu anlamları (promptcontract.md §2):
- dogrulandi : derginin KENDİ politika sayfası dış hakem sürecini belirtiyor (bağlantı + kontrol tarihiyle).
               Dergi düzeyindedir; makaleye özgü hakem raporu görülmemiştir.
- dolayli    : yalnız dizin/yayıncı beyanı (DOAJ review_process, Crossref peerreview_statement, JUFO/Norveç
               kaydı) veya politika sayfası erişim engeli nedeniyle okunamadı.
- belirsiz   : dayanak bulunamadı ya da kaynak dergi makalesi değil (bildiri, tez, kitap, depo kaydı).
DOAJ'da bulunmamak hakemsizlik kanıtı sayılmaz.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .. import pdf_kimlik

INDEX_NAMES = {"jufo-1": "JUFO 1", "jufo-2": "JUFO 2", "jufo-3": "JUFO 3", "norway-1": "Norveç kanal kaydı 1",
               "norway-2": "Norveç kanal kaydı 2", "doaj": "DOAJ", "tr-dizin": "TR Dizin", "erih-plus": "ERIH PLUS"}
CONF_RX = re.compile(r"aisel\.aisnet\.org/(ecis|pacis|amcis|icis|wi|hicss|mcis)\d*|context=(ecis|pacis|amcis|icis)|"
                     r"/Nokobit/|toknowpress\.net/ISBN|asrcconference", re.I)


def source_type(rec: dict, page: dict) -> tuple[str, str]:
    url = " ".join(filter(None, [rec.get("landing_url"), rec.get("oa_url"), rec.get("oa_landing_url"),
                                 ((page.get("makale_sayfasi") or {}).get("final_url"))]))
    meta_types = " ".join((page.get("tam_metin_isaretleri") or {}).get("makale_turu_meta") or [])
    if "student-papers" in url:
        return "ogrenci_tezi", "Bağlantı Lund Üniversitesi öğrenci çalışmaları arşivinde (student-papers)."
    if CONF_RX.search(url) or "conferencePaper" in meta_types:
        why = "Bağlantı konferans bildirisi arşivinde"
        if "aisel" in url and "Journal of the Association" in (rec.get("venue") or ""):
            why += "; OpenAlex yayın yerini yanlışlıkla 'Journal of the AIS' olarak gösteriyor (dizin kayıtları dergiye ait, bildiriye değil)"
        return "konferans_bildirisi", why + "."
    if rec.get("raw_type") in ("book", "book-chapter") or "cds.cern.ch" in url:
        return "kitap", "Kayıt kitap/kılavuz (CERN belge sunucusu veya kitap türü)."
    if "osti.gov" in url:
        return "rapor", "OSTI teknik rapor kaydı."
    if "zenodo" in url or (rec.get("venue") or "").startswith(("Zenodo", "Neliti", "RePEc")):
        return "depo_kaydi", "Açık depo kaydı (Zenodo/Neliti/RePEc); dergi makalesi olduğu gösterilmedi."
    if "aaltodoc" in url or "diva-portal" in url or "citeseerx" in url:
        return "belirsiz", "Kurumsal depo/dizin kaydı; yayın türü (tez/bildiri/makale) doğrulanmadı."
    cr = (page.get("crossref_beyanlari") or {}).get("crossref_tur")
    cr_venue = ((rec.get("dogrulama") or {}).get("crossref") or {}).get("dergi_crossref")
    if "Procedia" in (cr_venue or ""):
        return "konferans_bildirisi", f"Crossref yayın yeri '{cr_venue}' (bildiri kitabı)."
    if cr == "journal-article" and rec.get("venue"):
        return "dergi_makalesi", "Crossref türü journal-article ve yayın yeri dergi (tür etiketi hakem kanıtı değildir)."
    if cr == "journal-article" and cr_venue:
        return "dergi_makalesi", (f"Yayın yeri yalnız Crossref'te: '{cr_venue}' (OpenAlex'te yayın yeri yok; "
                                  "tür etiketi hakem kanıtı değildir).")
    if rec.get("venue_type") == "journal" and rec.get("venue"):
        return "dergi_makalesi", "OpenAlex yayın yeri türü dergi (Crossref kaydı yok/okunmadı)."
    return "belirsiz", "Yayın yeri belirtilmemiş; yayın türü doğrulanamadı."


def peer(rec: dict, page: dict, journal: dict, stype: str) -> dict:
    basis: list[dict] = []
    cb = page.get("crossref_beyanlari") or {}
    for k in journal.get("kontroller", []):
        if k.get("hakem_kesitleri"):
            basis.append({"tur": "dergi_politikasi", "kaynak": k["neden"], "url": k.get("final_url") or k["url"],
                          "tarih": k.get("zaman"), "bulgu": k["hakem_kesitleri"][0]})
            break
    blocked = [k for k in journal.get("kontroller", []) if k.get("engel") or (k.get("http") or 0) >= 400]
    if cb.get("peerreview_statement"):
        basis.append({"tur": "yayinci_beyani", "kaynak": "Crossref assertion (yayıncı yatırdı)",
                      "url": cb.get("aims_and_scope_url"), "tarih": page.get("kontrol_tarihi"),
                      "bulgu": cb["peerreview_statement"]})
    dates = {k: cb[k] for k in ("received", "revised", "accepted") if cb.get(k)}
    if dates:
        basis.append({"tur": "makale_izi", "kaynak": "Crossref assertion (yayıncı yatırdı)", "url": None,
                      "tarih": page.get("kontrol_tarihi"),
                      "bulgu": "Editoryal tarihler: " + ", ".join(f"{k}={v}" for k, v in dates.items())
                               + " (hakem raporunun kendisi değildir)"})
    ev = (rec.get("peer_review_evidence") or "")
    if "DOAJ dergi kaydı" in ev:
        basis.append({"tur": "dizin", "kaynak": "DOAJ dergi kaydı (review_process)", "url": None,
                      "tarih": page.get("kontrol_tarihi"), "bulgu": ev})
    idx = [INDEX_NAMES[x] for x in rec.get("venue_listed_in") or [] if x in INDEX_NAMES and x != "doaj"]
    if idx and stype == "dergi_makalesi":
        basis.append({"tur": "dizin", "kaynak": "OpenAlex kaynak kaydı (listed_in)", "url": None,
                      "tarih": page.get("kontrol_tarihi"), "bulgu": ", ".join(idx)})
    kinds = {b["tur"] for b in basis}
    manual = [k.get("url") for k in blocked]
    if stype != "dergi_makalesi":
        status = "belirsiz"
        unc = {"konferans_bildirisi": "Konferans bildirisi: konferansın hakem süreci bu taramada belgelenmedi; "
                                      "sözleşme kapsamı hakemli dergi makalesi.",
               "ogrenci_tezi": "Öğrenci tezi: hakemli yayın değil."}.get(stype, f"Kaynak türü '{stype}': dergi hakem süreci uygulanamaz/doğrulanamadı.")
    elif "dergi_politikasi" in kinds:
        status = "dogrulandi"
        unc = "Dergi düzeyinde: derginin politika sayfası hakem sürecini belirtiyor; makaleye özgü hakem raporu görülmedi."
    elif kinds & {"yayinci_beyani", "dizin", "makale_izi"}:
        status = "dolayli"
        unc = ("Yalnız dizin/yayıncı beyanı; derginin politika sayfası okunamadı"
               + (" (erişim engeli; elle açılmalı)" if manual else "") + ". Makaleye özgü kesin kanıt değildir.")
    else:
        status = "belirsiz"
        unc = "Hakem süreci için dayanak bulunamadı (DOAJ'da olmamak hakemsizlik kanıtı değildir)" + (
            "; politika sayfası erişim engeli verdi, elle açılmalı." if manual else ".")
    return {"durum": status, "dayanaklar": basis, "belirsizlik": unc, "elle_kontrol": [u for u in manual if u]}


def _pdf_valid(k: dict) -> bool:
    """Doğrulamalı indirme durumu 'indirildi' olmayan (veya geçersiz işaretlenmiş) PDF tam metin sayılmaz."""
    return bool(k.get("pdf_imza")) and k.get("durum", "indirildi") == "indirildi" and not k.get("gecersiz")


def _identity(pk: dict, rec: dict, raw_root: Path | None) -> tuple["pdf_kimlik.Verdict | None", str | None]:
    """(kimlik kararı, kullanılamama nedeni). fetch-extract ile aynı kural (pdf_kimlik.decide).
    raw/ kökü verildiğinde (CLI) PDF yalnız yerel dosya gerçekten kullanılabiliyorsa değerlendirilir; saklı
    kimlik kanıtı veya bayraklar dosyanın varlığını kanıtlamaz. raw/ kökü yoksa (eski çağrı) kayıt bayrakları."""
    if raw_root is None:
        return (pdf_kimlik.decide(pk, rec) if _pdf_valid(pk) else None), None
    if pk.get("durum", "indirildi") != "indirildi" or pk.get("gecersiz") \
            or not (pk.get("pdf_imza") or pk.get("raw_path")):
        return None, None                                # PDF kaydı yok veya indirme başarısız
    body, why = pdf_kimlik.local_pdf(pk, raw_root)
    if body is None:
        return None, f"yerel PDF kullanılamıyor ({why}); saklı kimlik kanıtı tek başına yetmez"
    return pdf_kimlik.decide(pk, rec, body), None


def access(rec: dict, page: dict, dayanak: str, raw_root: Path | None = None) -> dict:
    eslesme = page.get("eslesme") or {}
    ft = page.get("tam_metin_isaretleri") or {}
    pk = page.get("pdf_kimlik") or {}
    ms = page.get("makale_sayfasi") or {}
    version = rec.get("oa_version")
    host = (ms.get("final_url") or ms.get("url") or "")
    preprint = "ssrn" in host or version == "submittedVersion"
    out = {"duzey": None, "baglanti": None, "eslesme": None, "surum": None, "not": None, "elle_kontrol": []}
    pkv, pk_unusable = _identity(pk, rec, raw_root)
    if pkv and pkv.ok:
        out.update(duzey="tam_metin", baglanti=pk.get("final_url") or pk.get("url"), eslesme=pkv.gerekce)
    elif ft.get("html_tam_metin") and eslesme.get("eslesir"):
        out.update(duzey="tam_metin", baglanti=ms.get("final_url") or ms.get("url"),
                   eslesme=f"HTML tam metin ({', '.join(ft.get('bolumler') or [])}; {ft.get('kelime')} kelime); eşleşme: {eslesme.get('dayanak')}")
    if out["duzey"] is None:
        for alt in page.get("alternatif_konumlar") or []:
            ak, at, ae = alt.get("pdf_kimlik") or {}, alt.get("tam_metin_isaretleri") or {}, alt.get("eslesme") or {}
            akv, _ = _identity(ak, rec, raw_root)
            if akv and akv.ok:
                out.update(duzey="tam_metin", baglanti=ak.get("final_url") or ak.get("url"),
                           eslesme=f"Alternatif OA konumu ({alt.get('kaynak')}): {akv.gerekce}")
                version = alt.get("surum") or version
                break
            if at.get("html_tam_metin") and ae.get("eslesir"):
                out.update(duzey="tam_metin", baglanti=alt.get("landing_url"),
                           eslesme=f"Alternatif OA konumu ({alt.get('kaynak')}): HTML tam metin; eşleşme {ae.get('dayanak')}")
                version = alt.get("surum") or version
                break
    if out["duzey"] == "tam_metin":
        out["surum"] = {"publishedVersion": "yayıncı sürümü", "acceptedVersion": "kabul edilmiş yazar sürümü",
                        "submittedVersion": "OpenAlex: gönderilmiş sürüm / ön baskı (dergi sürümü değil; sayfa ve ifade farklı olabilir)"
                        }.get(version, "sürüm belirtilmemiş")
        if "ssrn" in (out["baglanti"] or ""):
            out["surum"] = "SSRN ön baskısı (dergi sürümü değil)"
        out["not"] = "Yasal açık erişim; dosya raw/'da, içerik henüz okunmadı."
        return out
    out["duzey"] = "yalnizca_ozet" if dayanak == "baslik_ozet" else "yalnizca_kunye"
    why = []
    for label, r in (("makale sayfası", ms), ("PDF", page.get("pdf") or {})):
        if r.get("engel") or (r.get("http") or 0) >= 400:
            why.append(f"{label} {r.get('http')}")
            out["elle_kontrol"].append(r.get("url"))
    if pk.get("durum", "indirildi") != "indirildi":
        label = "PDF doğrulanamadı" if pk.get("durum") == "ayristirici_dogrulamasi_yok" else "PDF geçersiz"
        why.append(f"{label} ({pk.get('durum')}): {pk.get('hata') or ''}".strip())
    elif pk_unusable:
        why.append(f"PDF kaydı var ama {pk_unusable}")
        out["elle_kontrol"].append(pk.get("url"))
    elif pkv is not None and not pkv.ok:
        why.append(f"PDF indirildi ama {pkv.gerekce[0].lower()}{pkv.gerekce[1:]}")
        out["elle_kontrol"].append(pk.get("url"))
    if preprint and rec.get("is_oa"):
        why.append("açık sürüm ön baskı/gönderilmiş sürüm" + (" (SSRN)" if "ssrn" in host else ""))
    if ms.get("http") == 200 and not ft.get("html_tam_metin") and not pk:
        why.append("açılış sayfasında tam metin yok")
    if not rec.get("is_oa"):
        why.append("OpenAlex: açık erişim yok")
    out["not"] = "; ".join(why) or "Yasal açık erişim tam metin doğrulanamadı."
    out["elle_kontrol"] = [u for u in out["elle_kontrol"] if u]
    return out


RULES = """Kural tabanlı öneri (eleyici gerekçeli olarak değiştirebilir; değişiklik kayıtlanır):
1. uygunluk yok/düşük -> Hariç (içerik gerekçesi).
2. özet yok/geçersiz -> İnsana Sor (yalnız başlıkla kesin karar verilmez).
3. öğrenci tezi, kitap, rapor, depo kaydı -> Hariç (sözleşme: hakemli dergi makalesi); tür belirsiz -> İnsana Sor.
4. konferans bildirisi -> İnsana Sor (kapsam kararı kullanıcıda).
5. dergi makalesi + hakem dogrulandi/dolayli -> doğrudan SSBI (yüksek/orta), genel BI (yüksek), kuramsal (orta) Dahil;
   genel BI (orta) İnsana Sor.
5b. hakem dayanağı YALNIZ derginin kendi beyanıysa (dizin kaydı, yayıncı beyanı veya makale izi yok) yalnız
   doğrudan SSBI (yüksek) Dahil; diğerleri İnsana Sor (doğrulanabilirlik düşük; hakemsizlik iddiası değildir).
6. dergi makalesi + hakem belirsiz -> İnsana Sor."""


def suggest(u: dict, stype: str, hk: dict) -> tuple[str, str]:
    lvl, grp = u["uygunluk"], u["grup"]
    if lvl in ("yok", "dusuk"):
        return "haric", "K1"
    if u["dayanak"] != "baslik_ozet":
        return "insana_sor", "K2"
    if stype in ("ogrenci_tezi", "kitap", "rapor", "depo_kaydi"):
        return "haric", "K3"
    if stype == "belirsiz":
        return "insana_sor", "K3"
    if stype == "konferans_bildirisi":
        return "insana_sor", "K4"
    if hk["durum"] in ("dogrulandi", "dolayli"):
        kinds = {b["tur"] for b in hk["dayanaklar"]}
        only_self = kinds == {"dergi_politikasi"}
        if only_self and not (grp == "dogrudan_ssbi" and lvl == "yuksek"):
            return "insana_sor", "K5b"
        if grp == "dogrudan_ssbi" or (grp == "genel_bi" and lvl == "yuksek") or grp == "kuramsal":
            return "dahil", "K5"
        return "insana_sor", "K5"
    return "insana_sor", "K6"


def derive(work: Path, raw_root: Path | None = None) -> dict:
    cands = {c["aday_no"]: c for c in json.loads((work / "adaylar.json").read_text(encoding="utf-8"))}
    uy = json.loads((work / "uygunluk.json").read_text(encoding="utf-8"))["kayitlar"]
    skf = work / "sayfa_kontrol.json"
    sk = json.loads(skf.read_text(encoding="utf-8")) if skf.exists() else {"sayfalar": {}, "dergiler": {}}
    out = {}
    for cid, rec in cands.items():
        u = uy[cid]
        page = sk["sayfalar"].get(cid, {})
        journal = sk["dergiler"].get(page.get("dergi_anahtari"), {})
        stype, why = source_type(rec, page)
        hk = peer(rec, page, journal, stype) if page else {
            "durum": "belirsiz", "dayanaklar": [], "elle_kontrol": [],
            "belirsizlik": "Uygunluk düşük/yok olduğu için hakem ve erişim kontrolü yapılmadı (ağ çağrısı sınırlandı)."}
        er = access(rec, page, u["dayanak"], raw_root) if page else {
            "duzey": "yalnizca_ozet" if u["dayanak"] == "baslik_ozet" else "yalnizca_kunye",
            "not": "Erişim kontrolü yapılmadı (uygunluk düşük/yok).", "elle_kontrol": []}
        karar, kural = suggest(u, stype, hk)
        out[cid] = {"kaynak_turu": stype, "kaynak_turu_dayanak": why, "hakem": hk, "erisim": er,
                    "oneri": karar, "kural": kural, "kontrol_edildi": bool(page)}
    return out


def apply(work: Path, raw_root: Path | None = None) -> dict:
    """derive() sonucunu degerlendirme.json'a yazar ve adaylar.json'daki hakem/erişim alanlarını günceller
    (DB ve panel aynı değerleri gösterir). Eski değerler 'onceki_hakem'/'onceki_erisim' olarak saklanır."""
    d = derive(work, raw_root)
    (work / "degerlendirme.json").write_text(json.dumps({"kurallar": RULES, "kayitlar": d}, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    f = work / "adaylar.json"
    cands = json.loads(f.read_text(encoding="utf-8"))
    for c in cands:
        v = d[c["aday_no"]]
        if not v["kontrol_edildi"]:
            continue
        if "onceki_hakem" not in c:
            c["onceki_hakem"] = [c.get("peer_review_status"), c.get("peer_review_evidence")]
            c["onceki_erisim"] = [c.get("access_level"), c.get("access_note")]
        hk, er = v["hakem"], v["erisim"]
        c["peer_review_status"] = hk["durum"]
        c["peer_review_evidence"] = "; ".join(f"{b['tur']}: {b['bulgu']}" for b in hk["dayanaklar"])[:900] + f" | Belirsizlik: {hk['belirsizlik']}"
        c["access_level"] = er["duzey"]
        c["access_note"] = " ".join(filter(None, [er.get("eslesme"), er.get("surum"), er.get("not")]))
        if er.get("baglanti"):
            c["oa_url"] = er["baglanti"]
        c["kaynak_turu"] = v["kaynak_turu"]
    f.write_text(json.dumps(cands, ensure_ascii=False, indent=2), encoding="utf-8")
    return d
