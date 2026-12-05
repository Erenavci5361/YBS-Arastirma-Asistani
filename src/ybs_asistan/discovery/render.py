"""work/<run>/ altındaki JSON'lardan okunabilir Markdown üretir (panelde görüntülenir)."""
from __future__ import annotations

import json
from pathlib import Path

ACCESS_TR = {"tam_metin": "Tam metin (yasal OA)", "yalnizca_ozet": "Yalnız özet", "yalnizca_kunye": "Yalnız künye"}
PEER_TR = {"dogrulandi": "Doğrulandı", "dolayli": "Dolaylı kanıt", "belirsiz": "Belirsiz", "hayir": "Hayır"}
DECISION_TR = {"dahil": "Dahil", "haric": "Hariç", "insana_sor": "İnsana Sor"}


def _cell(x) -> str:
    s = "" if x is None else str(x)
    return s.replace("|", "\\|").replace("\n", " ")


def _authors(a: list[str], n: int = 3) -> str:
    if not a:
        return "belirtilmemiş"
    return ", ".join(a[:n]) + (" vd." if len(a) > n else "")


def render_scan_log(work: Path) -> Path:
    log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
    lines = ["# Tarama kaydı", "", f"- Başlangıç: {log['baslangic']}  ·  Bitiş: {log.get('bitis')}",
             f"- Yeni ağ isteği: {log.get('istek_sayisi')}  ·  Önbellekten: {log.get('onbellekten', 0)}  ·  Tekil kayıt: {log.get('tekil_kayit')}  ·  "
             f"Havuza alınan: {log.get('havuza_alinan')}  ·  Havuz dışı: {log.get('havuz_disi')}  ·  "
             f"Tekrar birleşen: {log.get('tekrar_birlesen')}", "",
             "| # | Servis | Dil | Arama ifadesi | Alan | Yıl | Toplam sonuç | Alınan | Maliyet $ | Zaman | Amaç |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in log["sorgular"]:
        lines.append("| " + " | ".join(_cell(x) for x in (
            s["id"], s["servis"], s["dil"], f"`{s['ifade']}`", s.get("alan") or "query.bibliographic",
            f"{s['yil'][0]}–{s['yil'][1]}", s.get("sonuc_sayisi", "KAPSAM DIŞI" if s.get("kapsam_disi") else "HATA"), s.get("alinan", 0),
            s.get("maliyet_usd"), s["zaman"] + (" (önbellek)" if s.get("onbellek") else ""), s.get("amac"))) + " |")
    pf = [s for s in log["sorgular"] if s.get("on_filtre")]
    if pf:
        lines += ["", "## Ön-filtre (betik, yalnız Boolean desteklemeyen servisler)"]
        lines += [f"- {s['id']}: desen {s['on_filtre']} → {s['on_filtre_elenen']} kayıt elendi, {s['havuza_aday']} kaldı" for s in pf]
    lines += ["", "Not: Crossref 'Toplam sonuç' değeri Boolean eşleşme değil, ilgililik sıralı tüm eşleşmelerin sayısıdır."]
    if log.get("uyarilar"):
        lines += ["", "## Uyarılar", *[f"- {u}" for u in log["uyarilar"]]]
    if log.get("hatalar"):
        lines += ["", "## Hatalar", *[f"- {h}" for h in log["hatalar"]]]
    d = log.get("dogrulama")
    if d:
        lines += ["", "## Doğrulama adımı", f"- {d['baslangic']} → {d.get('bitis')}",
                  f"- Crossref DOI sorgusu: {d['crossref_istek']} · DOAJ dergi sorgusu: {d['doaj_istek']} · "
                  f"OA bağlantı kontrolü: {d['baglanti_kontrol']} · önbellekten: {d.get('onbellek_kullanim', 0)}"]
        lines += [f"- Hata: {h}" for h in d.get("hatalar", [])]
    notes = [f"- {s['id']}: {s['not']}" for s in log["sorgular"] if s.get("not")]
    if notes:
        lines += ["", "## Kaynak verisindeki notlar (uygulanmadı)", *notes]
    lines += ["", "Ham API yanıtları `raw/` altında; yol ve SHA-256 değerleri `tarama_kaydi.json` içinde."]
    out = work / "tarama_kaydi.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def render_candidates(work: Path) -> Path:
    cands = json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
    eleme_file = work / "eleme.json"
    eleme = {e["aday_no"]: e for e in json.loads(eleme_file.read_text(encoding="utf-8"))} if eleme_file.exists() else {}
    lines = ["# Aday makaleler", "",
             "Künye alanları OpenAlex/Crossref üst verisinden alınmıştır; boş alan = kaynakta belirtilmemiş.",
             "Hakem durumu dergi düzeyindedir. Erişim: tam metin henüz indirilmedi/okunmadı.", "",
             "| No | Karar | Yazar(lar) | Yıl | Başlık | Yayın yeri | DOI | Hakem | Erişim | Temel |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for c in cands:
        e = eleme.get(c["aday_no"], {})
        doi = f"[{c['doi']}](https://doi.org/{c['doi']})" if c.get("doi") else "yok"
        lines.append("| " + " | ".join(_cell(x) for x in (
            c["aday_no"], DECISION_TR.get(e.get("karar"), "—"), _authors(c.get("authors", [])), c.get("year"),
            c.get("title"), c.get("venue") or "belirtilmemiş", doi,
            PEER_TR.get(c.get("peer_review_status"), "—"), ACCESS_TR.get(c.get("access_level"), "—"),
            "evet" if c.get("temel_kaynak_adayi") else "")) + " |")
    lines += ["", "## Ayrıntılar", ""]
    for c in cands:
        e = eleme.get(c["aday_no"], {})
        v = c.get("dogrulama") or {}
        cr = v.get("crossref") or {}
        lines += [f"### {c['aday_no']} — {c.get('title')}", "",
                  f"- Yazarlar: {', '.join(c.get('authors') or []) or 'belirtilmemiş'}",
                  f"- Yıl / tür / dil: {c.get('year')} / {c.get('work_type')} ({c.get('raw_type')}) / {c.get('language') or 'belirtilmemiş'}",
                  f"- Yayın yeri: {c.get('venue') or 'belirtilmemiş'} · Cilt/Sayı/Sayfa: {c.get('volume') or '-'}/{c.get('issue') or '-'}/{c.get('pages') or '-'} · Yayıncı: {c.get('publisher') or 'belirtilmemiş'}",
                  f"- DOI: {c.get('doi') or 'yok'} · OpenAlex: {c.get('openalex_id') or '-'} · Atıf (OpenAlex): {c.get('cited_by_count')}",
                  f"- Crossref doğrulaması: " + (
                      "DOI yok" if not c.get("doi") else
                      f"bulundu={cr.get('bulundu')}, başlık={cr.get('baslik_eslesir')}, yıl={cr.get('yil_eslesir')}"
                      f" (Crossref: {cr.get('yil_crossref')}), dergi={cr.get('dergi_eslesir')}, ilk yazar={cr.get('ilk_yazar_eslesir')}"
                      + (f", hata: {cr.get('hata')}" if cr.get("hata") else "")),
                  f"- Hakem durumu: **{PEER_TR.get(c.get('peer_review_status'), '—')}** — {c.get('peer_review_evidence')}",
                  f"- Erişim: **{ACCESS_TR.get(c.get('access_level'), '—')}** — {c.get('access_note')}"
                  + (f" Bağlantı: {c.get('oa_pdf_url') or c.get('oa_url')}" if c.get("access_level") == "tam_metin" else ""),
                  f"- Bulunduğu sorgular: {', '.join(f'{f['sorgu']}#{f['sira']}' for f in c.get('found_via', []))}",
                  f"- Özet kaynağı: {c.get('abstract_source') or 'özet yok'}"]
        if e:
            lines.append(f"- **Eleme: {DECISION_TR.get(e['karar'])}** — {e['gerekce']}")
            if e.get("not"):
                lines.append(f"- Not: {e['not']}")
        lines.append("")
    out = work / "adaylar.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


CRITERIA = """## Eleme ölçütleri (promptcontract.md §2)
- **Dahil**: araştırma sorusunun en az bir alt boyutuna (karar hızı, karar kalitesi, kullanıcı özerkliği,
  veri okuryazarlığı, veri yönetişimi) doğrudan katkı + hakemli dergi + hakem durumu `dogrulandi` veya `dolayli`.
- **İnsana Sor**: içerik ilgili ama hakem kanıtı `belirsiz`, yayın yeri/üst veri tutarsız ya da yalnız künye.
- **Hariç**: konu dışı, hakemli dergi makalesi değil (kitap, tez, depo raporu), üst veri tutarsız veya
  özette karar sonucuna dair içerik yok.
- Kararlar yalnız künye ve özete dayanır; özette olmayan yöntem/bulgu alanı doldurulmamıştır."""


def render_screening(work: Path) -> Path:
    cands = {c["aday_no"]: c for c in json.loads((work / "adaylar.json").read_text(encoding="utf-8"))}
    eleme = json.loads((work / "eleme.json").read_text(encoding="utf-8"))
    by = {k: [e for e in eleme if e["karar"] == k] for k in DECISION_TR}
    lines = ["# Eleme", "", f"Dahil: {len(by['dahil'])} · İnsana Sor: {len(by['insana_sor'])} · Hariç: {len(by['haric'])} "
             f"(toplam {len(eleme)})", "", CRITERIA, ""]
    ozet = work / "eleme_ozet.md"
    if ozet.exists():
        lines += [ozet.read_text(encoding="utf-8").strip(), ""]

    def row(e):
        c = cands[e["aday_no"]]
        return (f"- **{e['aday_no']}** {_authors(c.get('authors', []), 2)} ({c.get('year')}). {c.get('title')}. "
                f"*{c.get('venue') or 'yayın yeri belirtilmemiş'}*. Hakem: {PEER_TR.get(c.get('peer_review_status'))}; "
                f"erişim: {ACCESS_TR.get(c.get('access_level'))}. Alt soru: {', '.join(e.get('alt_soru') or []) or '-'}"
                + (" · **temel kaynak**" if e.get("temel") else "") + (" · derleme" if e.get("derleme") else "")
                + f"  \n  Gerekçe: {e['gerekce']}" + (f"  \n  Not: {e['not']}" if e.get("not") else ""))
    lines += ["## Dahil", *[row(e) for e in by["dahil"]], "",
              "## İnsana Sor (öncelik sırasıyla)", *[row(e) for e in sorted(by["insana_sor"], key=lambda e: e.get("oncelik", 9))], "",
              "## Hariç", *[row(e) for e in by["haric"]], ""]
    out = work / "eleme.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# Kanıt grubu kimlikleri (eleme.json) tarihsel olarak koşu #1'den gelir ve değişmez; görünen etiketler
# konudan bağımsızdır. Özet sütunları ve tablo hücreleri bu tek sıralı eşlemeyi kullanır.
EVIDENCE_GROUPS = (("dogrudan_ssbi", "Doğrudan kanıt"), ("genel_bi", "Genel bağlam"),
                   ("kuramsal", "Tanım/kuram"), ("kapsam_disi", "Kapsam dışı"))
GROUP_TR = dict(EVIDENCE_GROUPS)
# Rol kimlikleri (eleme.json) de tarihsel adlarını korur; görünen etiketler konudan bağımsızdır.
ROLE_TR = {"cekirdek_ssbi": "çekirdek", "destekleyici_ssbi": "destekleyici",
           "baglam_genel_bi": "yalnız bağlam", "tanim_kuram": "tanım/kuram"}
TYPE_TR = {"dergi_makalesi": "dergi makalesi", "konferans_bildirisi": "konferans bildirisi", "ogrenci_tezi": "öğrenci tezi",
           "kitap": "kitap", "rapor": "rapor", "depo_kaydi": "depo kaydı", "belirsiz": "tür belirsiz"}


def _peer_cell(v: dict) -> str:
    if not v.get("kontrol_edildi"):
        return "Kontrol edilmedi (uygunluk düşük/yok)."
    hk = v["hakem"]
    parts = [f"**{PEER_TR.get(hk['durum'], hk['durum'])}** ({TYPE_TR.get(v['kaynak_turu'], v['kaynak_turu'])})"]
    for b in hk["dayanaklar"]:
        when = (b.get("tarih") or "")[:10]
        link = f" <{b['url']}>" if b.get("url") else ""
        parts.append(f"{b['tur']}: {b['bulgu'][:160]}{link} [{when}]")
    parts.append(f"Belirsizlik: {hk['belirsizlik']}")
    return " · ".join(parts)


def _access_cell(v: dict) -> str:
    er = v["erisim"]
    s = f"**{ACCESS_TR.get(er['duzey'], er['duzey'])}**"
    if er.get("duzey") == "tam_metin":
        s += f" — {er.get('eslesme')}; {er.get('surum')} <{er.get('baglanti')}>"
    elif er.get("not"):
        s += f" — {er['not']}"
    if er.get("elle_kontrol"):
        s += " · Elle açın: " + " ".join(f"<{u}>" for u in er["elle_kontrol"][:2])
    return s


def render_review(work: Path) -> Path:
    """Tek tablo: sabit kimlik, künye, kanıt grubu, uygunluk gerekçesi, hakem dayanağı/belirsizliği, erişim, karar."""
    cands = {c["aday_no"]: c for c in json.loads((work / "adaylar.json").read_text(encoding="utf-8"))}
    deg = json.loads((work / "degerlendirme.json").read_text(encoding="utf-8"))
    rules, deg = deg["kurallar"], deg["kayitlar"]
    eleme = {e["aday_no"]: e for e in json.loads((work / "eleme.json").read_text(encoding="utf-8"))}
    order_k = {"dahil": 0, "insana_sor": 1, "haric": 2}
    order_g = {g: i for i, (g, _) in enumerate(EVIDENCE_GROUPS)}
    order_r = {"cekirdek_ssbi": 0, "destekleyici_ssbi": 1, "tanim_kuram": 2, "baglam_genel_bi": 3}
    ids = sorted(eleme, key=lambda k: (order_k[eleme[k]["karar"]], order_r.get(eleme[k].get("rol"), 9),
                                       eleme[k].get("oncelik", 0), order_g[eleme[k]["kanit_grubu"]], int(k[1:])))
    from collections import Counter
    cnt = Counter((eleme[k]["karar"], eleme[k]["kanit_grubu"]) for k in ids)
    lines = ["# Kaynak inceleme tablosu", "",
             "Sentez değildir. Kararlar künye + özete dayanır; hakem durumu dergi düzeyindedir, makaleye özgü hakem "
             "raporu görülmemiştir. Kimlikler `kimlik_kaydi.json` ile sabittir (yeniden sıralamada değişmez).", "",
             "| Karar | " + " | ".join(lbl for _, lbl in EVIDENCE_GROUPS) + " | Toplam |",
             "|---|" + "---|" * len(EVIDENCE_GROUPS) + "---|"]
    for kk in ("dahil", "insana_sor", "haric"):
        row = [cnt.get((kk, g), 0) for g, _ in EVIDENCE_GROUPS]
        lines.append(f"| {DECISION_TR[kk]} | " + " | ".join(map(str, row)) + f" | {sum(row)} |")
    ozet = work / "eleme_ozet.md"
    if ozet.exists():
        lines += ["", ozet.read_text(encoding="utf-8").strip()]
    lines += ["", "## Karar kuralları", "```", rules, "```", "",
              "## Tablo", "",
              "| Kimlik | Karar | Kanıt grubu | Başlık | Yazarlar | Yıl | Dergi / yayın yeri | DOI | Uygunluk gerekçesi | Hakem kontrolü: dayanak ve belirsizlik | Erişim |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in ids:
        c, e, v = cands[k], eleme[k], deg[k]
        dec = DECISION_TR[e["karar"]]
        if e["karar"] == "dahil" and e.get("rol") in ROLE_TR:  # rol eksik/bilinmiyorsa yalnız "Dahil"
            dec += f" ({ROLE_TR[e['rol']]})"
        if e["karar"] == "insana_sor":
            dec += f" (öncelik {e.get('oncelik')})"
        cr_venue = ((c.get("dogrulama") or {}).get("crossref") or {}).get("dergi_crossref")
        venue = c.get("venue") or (f"OpenAlex: belirtilmemiş; Crossref: {cr_venue}" if cr_venue else "belirtilmemiş")
        if cr_venue and c.get("venue") and _differs_soft(cr_venue, c["venue"]):
            venue += f" (Crossref: {cr_venue})"
        doi = f"[{c['doi']}](https://doi.org/{c['doi']})" if c.get("doi") else "yok"
        why = e["gerekce"] + (f" **Not:** {e['not']}" if e.get("not") else "")
        lines.append("| " + " | ".join(_cell(x) for x in (
            k, dec, GROUP_TR[e["kanit_grubu"]], c.get("title"), ", ".join(c.get("authors") or []) or "belirtilmemiş",
            c.get("year"), venue, doi, why, _peer_cell(v), _access_cell(v))) + " |")
    changed = [(k, h) for k in ids for h in eleme[k].get("gecmis", []) if h["eski_karar"] != h["yeni_karar"]]
    lines += ["", "## Karar değişiklikleri", "",
              "| Kimlik | Eski karar | Eski gerekçe | Yeni karar | Neden |", "|---|---|---|---|---|"]
    lines += ["| " + " | ".join(_cell(x) for x in (k, DECISION_TR[h["eski_karar"]], h["eski_gerekce"],
                                                    DECISION_TR[h["yeni_karar"]], h["neden"])) + " |" for k, h in changed]
    lines += ["", "Kararı değişmeyen yeniden değerlendirmelerin eski gerekçeleri `eleme.json` → `gecmis` alanındadır."]
    manual = [(k, u) for k in ids if eleme[k]["karar"] != "haric"
              for u in dict.fromkeys(deg[k]["erisim"].get("elle_kontrol", []) + deg[k]["hakem"].get("elle_kontrol", []))]
    lines += ["", "## Elle açılacak bağlantılar (otomatik istek engellendi; aşılmaya çalışılmadı)", ""]
    lines += [f"- {k}: <{u}>" for k, u in manual]
    out = work / "kaynak_inceleme.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _differs_soft(a: str, b: str) -> bool:
    import html as _h
    import re as _re
    n = lambda x: _re.sub(r"[^a-z0-9]", "", _h.unescape(x).lower().replace("&", "and"))
    return n(a) != n(b)
