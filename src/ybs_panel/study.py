"""Okuma ve öğrenme stüdyosu yardımcıları (yalnız standart kütüphane, sıfır uydurma).

Rapor Markdown'ını APA 7 literatür sentezi, Yalın anlatım ve Kaynakça olarak ayrıştırır;
metin içi [A01, ...] atıflarını sağdaki kaynakça paneline bağlar; doğrulanmış rapor bölümleri
ve kaynak kayıtlarından betiksiz (<details>) eğitici bilgi kartları üretir.
"""
from __future__ import annotations

import hashlib
import html
import re
from urllib.parse import quote, unquote

from .markdown import render_markdown, slugify
from .notestore import is_due, schedule

_PLAIN_TITLES = {"yalın anlatım", "yalin anlatim", "sade anlatım", "sade anlatim"}
_REF_TITLES = {"kaynakça", "kaynakca", "references"}
_DOI_RE = re.compile(r"https?://(?:dx\.)?doi\.org/(10\.\d{4,9}/[^\s<>)\]]+)", re.I)
_ADAY_RE = re.compile(r"\[(A\d{1,4})([^\]]*)\]")


def _norm_doi(s: str | None) -> str:
    if not s:
        return ""
    s = s.strip().rstrip(".,;)")
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.I)
    return s.casefold()


def parse_report_sections(md: str) -> dict:
    """Raporu başlık + APA 7 bölümleri + Yalın anlatım + Kaynakça olarak ayırır."""
    lines = md.splitlines()
    title = ""
    sections: list[tuple[str, str, str]] = []
    used: set[str] = set()
    cur_head: str | None = None
    cur_buf: list[str] = []
    preamble: list[str] = []

    def flush():
        if cur_head is not None:
            sid = slugify(cur_head, used)
            sections.append((cur_head, sid, "\n".join(cur_buf).strip()))
            cur_buf.clear()

    for line in lines:
        m1 = re.match(r"^#\s+(.+)$", line)
        m2 = re.match(r"^##\s+(.+)$", line)
        if m1 and not title and cur_head is None:
            title = m1.group(1).strip()
            continue
        if m2:
            flush()
            cur_head = m2.group(1).strip()
            continue
        if cur_head is None:
            preamble.append(line)
        else:
            cur_buf.append(line)
    flush()

    plain_sec = next((s for s in sections if s[0].casefold() in _PLAIN_TITLES), None)
    refs_sec = next((s for s in sections if s[0].casefold() in _REF_TITLES), None)
    apa_secs = [s for s in sections if s is not plain_sec and s is not refs_sec]

    parts: list[str] = []
    pre_txt = "\n".join(preamble).strip()
    if pre_txt:
        parts.append(pre_txt)
    for head, _, body in apa_secs:
        parts.append(f"## {head}\n\n{body}")

    return {
        "title": title,
        "sections": sections,
        "apa_sections": apa_secs,
        "apa_md": "\n\n".join(parts).strip(),
        "plain_md": plain_sec[2] if plain_sec else None,
        "plain_id": plain_sec[1] if plain_sec else "yalin-anlatim",
        "refs_md": refs_sec[2] if refs_sec else None,
    }


_SUP_TRANS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_MULTI_CITE_RE = re.compile(
    r"\(([^()\n]{4,420})\)\s*((?:\[A\d{1,4}[^\]]*\]\s*){2,8})"
)
_SINGLE_PAREN_CITE_RE = re.compile(
    r"\(([^()\n]{4,180}?\b\d{4}[a-z]?[^()\n]{0,50})\)\s*\[(A\d{1,4})([^\]]*)\](?!\s*\[A\d{1,4})"
)


def _sup_num(n: int) -> str:
    return str(n).translate(_SUP_TRANS)


def _short_author_year(apa: str, fallback: str) -> str:
    """APA 7 künyesinden kısa yazar (yıl) biçimi üretir: Soyad vd. (2025)."""
    text = (apa or "").strip()
    ym = re.search(r"\((\d{4}[a-z]?)\)", text)
    if not ym:
        return fallback
    year = ym.group(1)
    head = text[:ym.start()].strip().rstrip(",. ")
    if not head:
        return fallback
    # Yazar listesini ayır: "Balt, E., Salmi, S., & van der Mei, R."
    # Önce "&" / "ve" ayırıcılarını normalize et
    norm = re.sub(r",?\s*(?:&amp;|&|\bve\b)\s+", " | ", head)
    # Kısaltma noktası + virgül ("E., ") ile yazar sınırlarını ayır
    norm = re.sub(r"\.,\s+", ". | ", norm)
    parts = [p.strip(" ,.") for p in norm.split("|") if p.strip(" ,.")]
    if not parts:
        return f"{head} ({year})"
    surnames = [p.split(",")[0].strip() for p in parts if p.split(",")[0].strip()]
    if not surnames:
        return f"{head} ({year})"
    if len(surnames) == 1:
        return f"{surnames[0]} ({year})"
    if len(surnames) == 2:
        return f"{surnames[0]} & {surnames[1]} ({year})"
    return f"{surnames[0]} vd. ({year})"


def _build_cite_link(code: str, rest: str, visible_text: str,
                     bib_map: dict[str, dict] | None,
                     cite_counts: dict[str, int],
                     cite_anchors: dict[str, list[str]]) -> str:
    """Tek bir atıf bağlantısı + salt-CSS önizleme kartı üretir (tekil kimlikli)."""
    n = cite_counts.get(code, 0) + 1
    cite_counts[code] = n
    aid = f"cite-{code}-{n}"
    cite_anchors.setdefault(code, []).append(aid)

    info = bib_map.get(code) if bib_map else None
    is_full = bool(info and (info.get("pdf_ok") or info.get("erisim") == "tam_metin"))
    is_abs = bool(info and info.get("erisim") == "yalnizca_ozet" and not is_full)
    acc_cls = "cite-full" if is_full else ("cite-abs" if is_abs else "cite-unk")
    acc_lbl = ("Tam metin PDF" if (info and info.get("pdf_ok"))
               else "Tam metin" if is_full
               else "Yalnız özet" if is_abs
               else "Kaynak")
    sr_acc = "tam metin" if is_full else ("yalnız özet" if is_abs else "kaynak")
    loc = rest.lstrip(",; ").strip()
    title_bits = [code, acc_lbl] + ([loc] if loc else [])
    title_attr = html.escape(" · ".join(title_bits), quote=True)

    link = (
        f"<a class='cite-link {acc_cls}' id='{aid}' href='#ref-{code}' title='{title_attr}'>"
        f"{visible_text}<sup class='cite-sup' aria-hidden='true'>↗</sup>"
        f"<span class='sr-only'> ({sr_acc})</span></a>"
    )
    if not info:
        return link
    head = _short_author_year(info.get("apa") or code, code)
    hakem = ("Hakemli" if info.get("hakem") == "dogrulandi"
             else "Dolaylı hakemli" if info.get("hakem") == "dolayli"
             else "Hakem belirsiz" if info.get("hakem") == "belirsiz" else "")
    meta_bits = [x for x in (acc_lbl, hakem, loc) if x]
    meta = f"<span class='cp-meta'>{html.escape(' · '.join(meta_bits))}</span>" if meta_bits else ""
    return (
        f"<span class='cite-wrap'>{link}<span class='cite-pop' role='tooltip'>"
        f"<strong class='cp-head'>{html.escape(code)} · {html.escape(head)}</strong>"
        f"{meta}<span class='cp-hint'>Kaynakçada görmek için tıklayın</span></span></span>"
    )


def linkify_citations(rendered_html: str, valid_ids: set[str],
                      bib_map: dict[str, dict] | None = None,
                      cite_counts: dict[str, int] | None = None) -> tuple[str, dict[str, list[str]]]:
    """Metin içi APA atıflarını ve [A01, ...] etiketlerini sağdaki kaynakça paneline (#ref-A01) bağlar.

    - Her atfa sayfa genelinde tekil kimlik verir (cite-A01-1, cite-A01-2, ...).
    - (Yazar, 2022, s. 2) [A01, s. 2] kalıbında APA atfının kendisini bağlantıya çevirir,
      tekrarlayan [A01, ...] çipini kaldırıp yalnız küçük üst simge (↗) ekler.
    - Dönüş: (html, {code: ['cite-A01-1', 'cite-A01-2', ...]}).
    """
    cite_anchors: dict[str, list[str]] = {}
    if not valid_ids:
        return rendered_html, cite_anchors
    counts = cite_counts if cite_counts is not None else {}

    def repl_multi(m: re.Match) -> str:
        inner, brackets = m.group(1), m.group(2)
        parts = [p.strip() for p in inner.split(";")]
        codes = _ADAY_RE.findall(brackets)
        if len(parts) != len(codes) or not all(c in valid_ids for c, _ in codes):
            return m.group(0)
        linked = [
            _build_cite_link(code, rest, part, bib_map, counts, cite_anchors)
            for part, (code, rest) in zip(parts, codes)
        ]
        return "(" + "; ".join(linked) + ")"

    def repl_single_paren(m: re.Match) -> str:
        inner, code, rest = m.group(1), m.group(2), m.group(3)
        if code not in valid_ids:
            return m.group(0)
        return _build_cite_link(code, rest, f"({inner})", bib_map, counts, cite_anchors)

    def repl_standalone(m: re.Match) -> str:
        code, rest = m.group(1), m.group(2)
        if code not in valid_ids:
            return m.group(0)
        return _build_cite_link(code, rest, f"[{code}{rest}]", bib_map, counts, cite_anchors)

    chunks = re.split(r"(<[^>]+>)", rendered_html)
    for i in range(0, len(chunks), 2):
        txt = _MULTI_CITE_RE.sub(repl_multi, chunks[i])
        txt = _SINGLE_PAREN_CITE_RE.sub(repl_single_paren, txt)
        txt = _ADAY_RE.sub(repl_standalone, txt)
        chunks[i] = txt
    return "".join(chunks), cite_anchors


def _split_paragraphs(md: str) -> list[str]:
    paras: list[str] = []
    buf: list[str] = []
    for line in md.splitlines():
        if line.strip():
            buf.append(line.strip())
        elif buf:
            paras.append(" ".join(buf))
            buf.clear()
    if buf:
        paras.append(" ".join(buf))
    return paras


def build_bibliography(refs_md: str | None, recs: list[dict], run_id: int | None) -> list[dict]:
    """Rapordaki APA 7 kaynakça girişlerini koşunun kaynak kayıtlarıyla (DOI/yazar) eşleştirir."""
    by_doi = {_norm_doi(r.get("doi")): r for r in recs if _norm_doi(r.get("doi"))}
    by_author_year: dict[tuple[str, str], dict] = {}
    for r in recs:
        if r.get("yazarlar") and r.get("yil"):
            surname = r["yazarlar"][0].split(",")[0].split()[-1].casefold()
            by_author_year[(surname, str(r["yil"]))] = r

    items: list[dict] = []
    seen_ids: set[str] = set()

    for para in _split_paragraphs(refs_md or ""):
        dm = _DOI_RE.search(para)
        doi = dm.group(1).rstrip(".,;)") if dm else ""
        rec = by_doi.get(_norm_doi(doi))
        if not rec:
            ym = re.search(r"\((\d{4})[a-z]?\)", para)
            first_word = re.split(r"[\s,]+", para.strip())[0].casefold() if para.strip() else ""
            if ym and first_word:
                rec = by_author_year.get((first_word, ym.group(1)))
        aday = rec["aday_no"] if rec else None
        if aday:
            seen_ids.add(aday)
        if not doi and rec and rec.get("doi"):
            doi = str(rec["doi"]).strip()
        doi_url = f"https://doi.org/{quote(doi, safe='/:;()._-<>')}" if re.fullmatch(r"10\.\d{4,9}/\S{1,200}", doi) else None
        pdf_ok = bool(rec and (rec.get("pdf") or {}).get("uygun"))
        items.append({
            "aday_no": aday,
            "apa": para,
            "doi": doi or None,
            "doi_url": doi_url,
            "erisim": rec.get("erisim") if rec else None,
            "hakem": rec.get("hakem_durum") if rec else None,
            "pdf_ok": pdf_ok,
            "source_url": f"/kaynaklar/{run_id}/{aday}" if (run_id and aday) else None,
            "pdf_url": f"/kaynaklar/{run_id}/{aday}/pdf" if (run_id and aday and pdf_ok) else None,
            "baslik": rec.get("baslik") if rec else None,
            "gerekce": rec.get("gerekce") if rec else None,
        })

    # Raporda Kaynakça bölümü yoksa ama onaylı kaynak kayıtları varsa onları göster
    if not items and recs:
        for rec in recs:
            if rec.get("onay") != "kullanildi":
                continue
            aday = rec["aday_no"]
            if aday in seen_ids:
                continue
            seen_ids.add(aday)
            doi = str(rec.get("doi") or "").strip()
            doi_url = f"https://doi.org/{quote(doi, safe='/:;()._-<>')}" if re.fullmatch(r"10\.\d{4,9}/\S{1,200}", doi) else None
            pdf_ok = bool((rec.get("pdf") or {}).get("uygun"))
            authors = ", ".join(rec.get("yazarlar") or []) or "Yazar belirtilmemiş"
            year = rec.get("yil") or "t.y."
            apa = f"{authors} ({year}). {rec.get('baslik') or ''}"
            if rec.get("dergi"):
                apa += f" *{rec['dergi']}*."
            items.append({
                "aday_no": aday,
                "apa": apa,
                "doi": doi or None,
                "doi_url": doi_url,
                "erisim": rec.get("erisim"),
                "hakem": rec.get("hakem_durum"),
                "pdf_ok": pdf_ok,
                "source_url": f"/kaynaklar/{run_id}/{aday}" if run_id else None,
                "pdf_url": f"/kaynaklar/{run_id}/{aday}/pdf" if (run_id and pdf_ok) else None,
                "baslik": rec.get("baslik"),
                "gerekce": rec.get("gerekce"),
            })
    return items


def _clip(text: str, limit: int = 380) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "…"


def build_study_cards(parsed: dict, bib: list[dict], run_id: int | None,
                      toc: list[tuple[int, str, str]] | None = None) -> list[dict]:
    """Doğrulanmış rapor bölümlerinden ve kaynak kayıtlarından aktif hatırlama (masked-reveal) kartları üretir.

    Yeni bilgi veya yorum uydurmaz; her kart doğrudan raporun ilgili bölümüne veya kaynak sayfasına bağlanır.
    """
    cards: list[dict] = []
    plain_md = parsed.get("plain_md") or ""
    plain_id = parsed.get("plain_id") or "yalin-anlatim"

    # 1. Yalın anlatım içindeki **Soru?** paragrafları -> en etkili aktif hatırlama kartları
    if plain_md:
        for para in _split_paragraphs(plain_md):
            m = re.match(r"^\*\*(.+?)\*\*\s*(.+)$", para)
            if m:
                q, a = m.group(1).strip(), m.group(2).strip()
                cards.append({
                    "kind": "Yalın özet",
                    "tone": "yalin",
                    "question": q,
                    "answer": a,
                    "anchor_href": f"#{plain_id}",
                    "anchor_label": "Yalın anlatıma dön",
                })

    # 2. Bulgular alt başlıklarından (###) aktif hatırlama kartları (özellikle Yalın anlatım olmayan 1.-4. günler için)
    h3_sids = {t.casefold(): sid for lvl, sid, t in (toc or []) if lvl == 3}
    bulgu_added = 0
    for head, sid, body in parsed.get("apa_sections", []):
        if head.casefold() not in ("bulgular", "findings"):
            continue
        cur_sub: str | None = None
        buf: list[str] = []

        def flush_sub():
            nonlocal bulgu_added
            if not cur_sub or bulgu_added >= 4:
                buf.clear()
                return
            paras = _split_paragraphs("\n".join(buf))
            if paras:
                bulgu_added += 1
                sub_sid = h3_sids.get(cur_sub.casefold(), sid)
                cards.append({
                    "kind": "Bulgu",
                    "tone": "bulgu",
                    "question": f"{cur_sub}: literatür bu başlıkta ne gösteriyor?",
                    "answer": _clip(paras[0], 390),
                    "anchor_href": f"#{sub_sid}",
                    "anchor_label": "Bulguya git",
                })
            buf.clear()

        for line in body.splitlines():
            m3 = re.match(r"^###\s+(.+)$", line)
            if m3:
                flush_sub()
                cur_sub = m3.group(1).strip()
            elif cur_sub is not None:
                buf.append(line)
        flush_sub()

    # 3. Akademik bölümlerden temel soru-cevap kartları
    sec_map = {h.casefold(): (h, sid, body) for h, sid, body in parsed.get("apa_sections", [])}
    sec_prompts = (
        ("kısa özet", "Ana bulgu", "bulgu", "Bu literatür taramasının temel sonucu nedir?"),
        ("kisa ozet", "Ana bulgu", "bulgu", "Bu literatür taramasının temel sonucu nedir?"),
        ("yöntem", "Yöntem", "kaynak", "Tarama, eleme ve kaynak seçimi nasıl yürütüldü?"),
        ("yontem", "Yöntem", "kaynak", "Tarama, eleme ve kaynak seçimi nasıl yürütüldü?"),
        ("ayrışan bulgular ve boşluklar", "Boşluklar", "sinir", "Literatürde hangi ayrışmalar ve araştırma boşlukları öne çıkıyor?"),
        ("kanıt sınırları", "Kanıt sınırı", "sinir", "Bu bulguları yorumlarken hangi kanıt sınırlarını unutmamalıyım?"),
    )
    used_sids: set[str] = set()
    for key, kind, tone, question in sec_prompts:
        if key in sec_map:
            _, sid, body = sec_map[key]
            if sid in used_sids:
                continue
            used_sids.add(sid)
            bullets = [re.sub(r"^[-*]\s+", "", ln.strip()) for ln in body.splitlines() if re.match(r"^[-*]\s+", ln.strip())]
            if bullets:
                ans = " • ".join(_clip(b, 170) for b in bullets[:3])
            else:
                paras = _split_paragraphs(body)
                ans = _clip(paras[0], 420) if paras else ""
            if ans:
                cards.append({
                    "kind": kind,
                    "tone": tone,
                    "question": question,
                    "answer": ans,
                    "anchor_href": f"#{sid}",
                    "anchor_label": "Rapordaki bölüme git",
                })

    # 4. Kaynak odaklı kısa öğrenme kartları (eşleşen ilk 4 kaynak)
    src_added = 0
    for item in bib:
        if src_added >= 4 or not item.get("aday_no"):
            continue
        why = item.get("gerekce") or item.get("baslik")
        if not why:
            continue
        src_added += 1
        erisim_lbl = {"tam_metin": "Tam metin", "yalnizca_ozet": "Yalnız özet",
                      "yalnizca_kunye": "Yalnız künye"}.get(item.get("erisim") or "", "Kaynak")
        short_lbl = _short_author_year(item["apa"], item["aday_no"])
        cards.append({
            "kind": f"{item['aday_no']} · {erisim_lbl}",
            "tone": "kaynak",
            "question": f"{short_lbl} bu konuya ne katkı sunuyor?",
            "answer": (f"{item['baslik']} — {item['gerekce']}" if item.get("baslik") and item.get("gerekce") else why),
            "full_cite": _strip_trailing_doi(item["apa"]),
            "anchor_href": item.get("source_url") or f"#ref-{item['aday_no']}",
            "anchor_label": "Kaynağı ve notu aç" if item.get("source_url") else "Kaynakçada gör",
            "doi_url": item.get("doi_url"),
        })

    return cards


def extract_key_terms(parsed: dict) -> list[tuple[str, str]]:
    """Giriş/kapsam metnindeki **Kavram** tanım cümlelerini çıkarır (yalnız gerçek metinden, en fazla 5)."""
    terms: list[tuple[str, str]] = []
    seen: set[str] = set()
    for head, _, body in parsed.get("apa_sections", []):
        if head.casefold() not in ("giriş ve kapsam", "giris ve kapsam", "kısa özet", "kisa ozet"):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", body)):
            m = re.match(r"^\*\*([^*]{3,42})\*\*\s*(.{15,240})$", sent.strip())
            if m and not m.group(1).endswith("?"):
                term = m.group(1).strip(" .:,")
                if term.casefold() not in seen:
                    seen.add(term.casefold())
                    terms.append((term, _clip(re.sub(r"\*\*([^*]+)\*\*", r"\1", sent.strip()), 220)))
            if len(terms) >= 5:
                return terms
    return terms


def build_concept_map(parsed: dict, toc: list[tuple[int, str, str]], bib: list[dict]) -> dict:
    """Raporun Bulgular alt başlıklarından (###) ve kaynakça erişim dağılımından kavram/kanıt haritası üretir."""
    h3_sids = {t.casefold(): sid for lvl, sid, t in toc if lvl == 3}
    nodes: list[dict] = []
    for head, sid, body in parsed.get("apa_sections", []):
        if head.casefold() not in ("bulgular", "findings"):
            continue
        cur_sub: str | None = None
        buf: list[str] = []

        def flush_sub():
            if not cur_sub:
                return
            txt = "\n".join(buf)
            codes = list(dict.fromkeys(re.findall(r"\[(A\d{1,4})\b", txt)))
            first_p = next((p for p in _split_paragraphs(txt) if p), "")
            nodes.append({
                "title": cur_sub,
                "sid": h3_sids.get(cur_sub.casefold(), sid),
                "summary": _clip(first_p, 175),
                "codes": codes[:6],
            })
            buf.clear()

        for line in body.splitlines():
            m3 = re.match(r"^###\s+(.+)$", line)
            if m3:
                flush_sub()
                cur_sub = m3.group(1).strip()
            elif cur_sub is not None:
                buf.append(line)
        flush_sub()

    total = len(bib)
    full_n = sum(1 for b in bib if b.get("pdf_ok") or b.get("erisim") == "tam_metin")
    abs_n = sum(1 for b in bib if b.get("erisim") == "yalnizca_ozet")
    peer_n = sum(1 for b in bib if b.get("hakem") == "dogrulandi")
    peer_ind = sum(1 for b in bib if b.get("hakem") == "dolayli")
    return {"nodes": nodes, "total": total, "full": full_n, "abstract": abs_n,
            "peer": peer_n, "peer_indirect": peer_ind}


def build_self_check(parsed: dict, bib: list[dict]) -> list[dict]:
    """Raporun kanıt sınırları, kaynakça erişim dağılımı ve araştırma boşluklarından eleştirel okuma soruları üretir."""
    checks: list[dict] = []
    sec_map = {h.casefold(): (h, sid, body) for h, sid, body in parsed.get("apa_sections", [])}

    # 1. Kanıt sınırları -> nedensellik / tasarım kontrolü
    if "kanıt sınırları" in sec_map:
        _, sid, body = sec_map["kanıt sınırları"]
        bullets = [re.sub(r"^[-*]\s+", "", ln.strip()) for ln in body.splitlines() if re.match(r"^[-*]\s+", ln.strip())]
        causal = next((b for b in bullets if any(w in b.casefold() for w in ("neden", "boylamsal", "anket", "kesitsel"))), None)
        pick = causal or (bullets[0] if bullets else "")
        if pick:
            checks.append({
                "tag": "Nedensellik & tasarım",
                "prompt": "Bu çalışmadaki bulgulardan kesin neden-sonuç (nedensellik) çıkarılabilir mi?",
                "answer": _clip(pick, 360),
                "href": f"#{sid}",
                "href_label": "Kanıt sınırlarını oku",
            })

    # 2. Kaynakça erişim profili kontrolü
    if bib:
        total = len(bib)
        full_n = sum(1 for b in bib if b.get("pdf_ok") or b.get("erisim") == "tam_metin")
        abs_n = sum(1 for b in bib if b.get("erisim") == "yalnizca_ozet")
        peer_n = sum(1 for b in bib if b.get("hakem") == "dogrulandi")
        checks.append({
            "tag": "Kanıt derinliği",
            "prompt": "Bu sentezdeki kaynakların kaçı tam metin, kaçı yalnız özet düzeyinde incelendi?",
            "answer": (f"Toplam {total} kaynak listeleniyor: {full_n} tam metin, {abs_n} yalnız özet"
                       + (f" ({peer_n} kaynakta hakemlik doğrulandı)." if peer_n else ".")
                       + " Yalnız özetten okunan kaynaklardan yöntem ayrıntısı veya sayfa numarası türetilemez."),
            "href": "#kaynakca",
            "href_label": "Sağdaki kaynakçayı incele",
        })

    # 3. YBS için öneri / araştırma boşluğu kontrolü
    if "ayrışan bulgular ve boşluklar" in sec_map:
        _, sid, body = sec_map["ayrışan bulgular ve boşluklar"]
        paras = _split_paragraphs(body)
        ybs = next((p for p in paras if "öneri" in p.casefold() or "boşluk" in p.casefold() or "gelecek" in p.casefold()), None)
        pick = ybs or (paras[-1] if paras else "")
        if pick:
            checks.append({
                "tag": "Uygulama & boşluk",
                "prompt": "Gelecek çalışmalar veya YBS uygulaması için öne çıkan temel boşluk/öneri nedir?",
                "answer": _clip(pick, 380),
                "href": f"#{sid}",
                "href_label": "Boşluklar bölümüne git",
            })
    return checks


def _short_bib_head(apa: str) -> str:
    """APA 7 künyesinden kısa yazar (yıl) başlığı çıkarır."""
    m = re.match(r"^(.+?\(\d{4}[a-z]?\))", apa.strip())
    if m:
        return _clip(m.group(1), 62)
    return _clip(apa, 62)


def _strip_trailing_doi(apa: str) -> str:
    """APA 7 künyesinin sonundaki çıplak DOI URL'sini kaldırır (tek DOI bağlantısı için)."""
    return re.sub(r"\s*https?://(?:dx\.)?doi\.org/\S+\s*$", "", apa).strip()


def _with_qs(base_url: str, **params) -> str:
    """Yerel URL'ye güvenli sorgu parametreleri ekler/günceller."""
    path, _, qstr = base_url.partition("?")
    pairs: dict[str, str] = {}
    if qstr:
        for part in qstr.split("&"):
            if "=" in part:
                k, v = part.split("=", 1)
                pairs[unquote(k)] = unquote(v)
    for k, v in params.items():
        if v:
            pairs[k] = str(v)
        else:
            pairs.pop(k, None)
    if not pairs:
        return path
    return path + "?" + "&".join(f"{k}={quote(v, safe='')}" for k, v in pairs.items())


def card_key(question: str) -> str:
    """Bilgi kartı sorusundan kararlı, kısa kimlik üretir."""
    return "k" + hashlib.sha1((question or "").strip().encode("utf-8")).hexdigest()[:8]


def export_cards_tsv(md_text: str, recs: list[dict], run_id: int | None) -> str:
    """Raporun bilgi kartlarını Anki / RemNote içe aktarımına uygun TSV biçiminde döner."""
    parsed = parse_report_sections(md_text)
    bib = build_bibliography(parsed["refs_md"], recs, run_id)
    _, toc = render_markdown(parsed["apa_md"])
    cards = build_study_cards(parsed, bib, run_id, toc=toc)
    lines = []
    for c in cards:
        q = " ".join((c.get("question") or "").split())
        a = " ".join((c.get("answer") or "").split())
        tag = f"ybs {c.get('tone') or 'bulgu'}" + (f" kosu-{run_id}" if run_id else "")
        lines.append(f"{q}\t{a}\t{tag}")
    return "\n".join(lines) + ("\n" if lines else "")


def _size_picker_html(text_size: str, current_url: str) -> str:
    """Yazı boyutu seçicisi (A− / A / A+)."""
    back = quote(current_url, safe="/")
    opts = (("kucuk", "A−", "Küçük yazı"), ("normal", "A", "Normal yazı"), ("buyuk", "A+", "Büyük yazı"))
    links = "".join(
        f"<a href='/yazi?boyut={k}&amp;geri={back}' title='{ttl}'"
        + (" aria-current='true'" if k == text_size else "")
        + f">{lbl}</a>"
        for k, lbl, ttl in opts
    )
    return f"<span class='size-pick' role='group' aria-label='Yazı boyutu'>{links}</span>"


def _enhance_apa_headings(apa_html: str, start_num: int = 1, back_href: str = "#bolum-gezinti") -> str:
    """APA 7 H2 başlıklarına bölüm numarası (01 · ...), '↑ Bölümler' bağlantısı ve
    'Kanıt sınırları' / 'Ayrışan bulgular' bölümlerine kehribar ayrıştırma ekler."""
    parts = re.split(r"(<h2\s+id='[^']+'>.*?</h2>)", apa_html, flags=re.S)
    out: list[str] = []
    sec_num = start_num - 1
    in_callout = False

    for chunk in parts:
        m = re.fullmatch(r"<h2\s+id='([^']+)'>(.*?)</h2>", chunk, flags=re.S)
        if not m:
            out.append(chunk)
            continue
        if in_callout:
            out.append("</div>")
            in_callout = False
        sec_num += 1
        sid, inner = m.group(1), m.group(2)
        plain_t = re.sub(r"<[^>]+>", "", inner).casefold()
        is_sinir = "kanıt sınır" in plain_t or "kanit sinir" in plain_t
        is_ayris = "ayrışan bulgu" in plain_t or "ayrisan bulgu" in plain_t
        ico = ""
        cls = "sec-h"
        if is_sinir:
            ico = "<span class='sec-ico' aria-hidden='true'>⚠</span>"
            cls = "sec-h sec-callout-h"
            out.append("<div class='sec-callout'>")
            in_callout = True
        elif is_ayris:
            ico = "<span class='sec-ico' aria-hidden='true'>⚖</span>"
            cls = "sec-h sec-callout-h"
            out.append("<div class='sec-callout'>")
            in_callout = True
        num_str = f"{sec_num:02d}"
        out.append(
            f"<h2 id='{sid}' class='{cls}'>"
            f"<span class='sec-h-main'><span class='sec-num' aria-hidden='true'>{num_str}</span>"
            f"{ico}<span class='sec-h-txt'>{inner}</span></span>"
            f"<a class='sec-top' href='{back_href}' title='Bölümler listesine dön'>↑ Bölümler</a></h2>"
        )
    if in_callout:
        out.append("</div>")
    return "".join(out)


def _card_status_badge(rating: dict | None, today_iso: str) -> tuple[str, str]:
    """Kartın kapalı yüzünde gösterilecek tekrar durumu rozeti (etiket, css sınıfı)."""
    if not rating or not rating.get("durum"):
        return "Yeni", "fc-st-new"
    if is_due(rating, today_iso or ""):
        return "Bugün tekrar", "fc-st-warn"
    aralik = int(rating.get("aralik") or 1)
    lbl = "✓ Yarın" if aralik <= 1 else f"✓ {aralik} gün sonra"
    return lbl, "fc-st-ok"


def _est_minutes(text: str) -> int:
    words = len(re.findall(r"\S+", text or ""))
    return max(1, round(words / 210))


def _comfort_rows_html(comfort: dict, text_size: str, current_url: str) -> str:
    """Okuma konforu denetimleri (Yazı tipi, satır genişliği, satır aralığı + sıfırla)."""
    back = quote(current_url, safe="/")
    font = comfort.get("font") or "sans"
    meas = comfort.get("measure") or "standart"
    lh = comfort.get("lh") or "rahat"
    changed = (font != "sans" or meas != "standart" or lh != "rahat" or text_size != "normal")

    def group(param: str, cur: str, label: str, items: tuple[tuple[str, str], ...]) -> str:
        links = "".join(
            f"<a href='/konfor?{param}={k}&amp;geri={back}'"
            + (" aria-current='true'" if k == cur else "")
            + f">{lbl}</a>"
            for k, lbl in items
        )
        return f"<div class='opt-row'><span class='small muted'>{label}</span><span class='size-pick' role='group' aria-label='{label}'>{links}</span></div>"

    reset_row = (
        f"<div class='opt-reset'><a class='link-more' href='/konfor?sifirla=1&amp;geri={back}'>↺ Görünümü varsayılana sıfırla</a></div>"
        if changed else ""
    )
    return (
        group("font", font, "Yazı tipi", (("sans", "Sans"), ("serif", "Serif")))
        + group("genislik", meas, "Satır genişliği", (("dar", "Dar"), ("standart", "Normal"), ("genis", "Geniş")))
        + group("aralik", lh, "Satır aralığı", (("siki", "Sıkı"), ("rahat", "Rahat"), ("ferah", "Ferah")))
        + reset_row
    )


def render_study_studio(md_text: str, recs: list[dict], run_id: int | None,
                        report_meta_html: str = "", actions_html: str = "",
                        feynman: dict | None = None, progress: dict | None = None,
                        view_mode: str = "", card_filter: str = "",
                        base_url: str = "/", primary_read: bool = False,
                        focus_mode: bool = False, extra_options_html: str = "",
                        card_mode: str = "", card_idx: int = 1,
                        text_size: str = "normal", comfort: dict | None = None,
                        card_ratings: dict[str, dict] | None = None,
                        card_csrf: str = "", today_iso: str = "",
                        drill_done: bool = False, eyebrow_text: str = "",
                        last_section: str = "", active_section: str = "") -> str:
    """İki sütunlu Okuma & Öğrenme Stüdyosu HTML'i üretir.
    view_mode: 'ozet' (Hızlı bakış), 'rapor' (Oku — varsayılan), 'alistirma' (Çalış), 'tumu' (Hepsi tek sayfada).
    card_filter: '' (Tümü), 'yalin', 'bulgu', 'sinir', 'kaynak', 'tekrar'.
    card_mode: '' (Tüm kartlar) veya 'tek' (Tek kartlık alıştırma görünümü).
    """
    if view_mode not in ("", "ozet", "rapor", "alistirma", "tumu"):
        view_mode = ""
    if card_filter not in ("", "yalin", "bulgu", "sinir", "kaynak", "tekrar"):
        card_filter = ""
    if card_mode not in ("", "tek"):
        card_mode = ""
    if not view_mode:
        # Kart filtresi veya tek kart istendiyse doğrudan Çalış görünümüne geç; aksi hâlde varsayılan Oku (rapor)
        view_mode = "alistirma" if (card_filter or card_mode == "tek") else "rapor"
    if text_size not in ("kucuk", "normal", "buyuk"):
        text_size = "normal"
    comfort = comfort or {}
    card_ratings = card_ratings or {}

    parsed = parse_report_sections(md_text)
    bib = build_bibliography(parsed["refs_md"], recs, run_id)
    bib_map = {b["aday_no"]: b for b in bib if b.get("aday_no")}
    valid_ids = set(bib_map)

    cite_counts: dict[str, int] = {}
    cite_anchors: dict[str, list[str]] = {}

    def _merge_anchors(new_a: dict[str, list[str]]) -> None:
        for k, vals in new_a.items():
            cite_anchors.setdefault(k, []).extend(vals)

    apa_raw_html, toc = render_markdown(parsed["apa_md"])
    apa_html = ""
    if view_mode in ("rapor", "tumu"):
        apa_linked, a_anchors = linkify_citations(apa_raw_html, valid_ids, bib_map, cite_counts)
        _merge_anchors(a_anchors)
        apa_html = _enhance_apa_headings(apa_linked)

    # Hızlı bakış (ozet) görünümü için yalnız Kısa özet bölümü (yoksa ilk APA bölümü)
    ozet_only_html = ""
    ozet_toc: list[tuple[int, str, str]] = []
    kisa_sec = next(((h, sid, body) for h, sid, body in parsed.get("apa_sections", [])
                     if h.casefold() in ("kısa özet", "kisa ozet")), None)
    if kisa_sec is None and parsed.get("apa_sections"):
        kisa_sec = parsed["apa_sections"][0]
    if view_mode == "ozet" and kisa_sec:
        o_html, ozet_toc = render_markdown(f"## {kisa_sec[0]}\n\n" + kisa_sec[2])
        o_linked, o_anchors = linkify_citations(o_html, valid_ids, bib_map, cite_counts)
        _merge_anchors(o_anchors)
        ozet_only_html = _enhance_apa_headings(o_linked)

    plain_html = ""
    if parsed["plain_md"]:
        if view_mode in ("ozet", "rapor", "tumu"):
            p_body, _ = render_markdown(parsed["plain_md"])
            p_body, p_anchors = linkify_citations(p_body, valid_ids, bib_map, cite_counts)
            _merge_anchors(p_anchors)
            plain_num = (len([x for x in ozet_toc if x[0] == 2]) if view_mode == "ozet"
                         else len([x for x in toc if x[0] == 2])) + 1
            plain_html = (
                f"<section class='plain-box' id='{html.escape(parsed['plain_id'])}' aria-labelledby='h-yalin'>"
                f"<div class='plain-head'><h2 id='h-yalin' class='sec-h'>"
                f"<span class='sec-h-main'><span class='sec-num' aria-hidden='true'>{plain_num:02d}</span>"
                "<span class='sec-h-txt'>Yalın anlatım</span></span>"
                "<a class='sec-top' href='#bolum-gezinti' title='Bölümler listesine dön'>↑ Bölümler</a></h2>"
                "<span class='badge ok'>Sadeleştirilmiş özet</span></div>"
                f"<div class='doc'>{p_body}</div></section>"
            )
    else:
        plain_html = ("<p class='small muted plain-missing'>Bu raporda ayrı bir Yalın anlatım bölümü bulunmuyor; "
                      "bilgi kartları doğrudan bulgular ve kanıt sınırlarından oluşturuldu.</p>")

    terms = extract_key_terms(parsed)
    terms_html = ""
    if terms:
        t_items = "".join(
            f"<details class='term-chip'><summary>{html.escape(t)}</summary><p>{html.escape(defn)}</p></details>"
            for t, defn in terms
        )
        terms_html = (
            "<section class='terms-sec' aria-label='Temel kavramlar'>"
            "<span class='terms-lbl'>Temel kavramlar</span>"
            f"<div class='terms-row'>{t_items}</div></section>"
        )

    cur_url = _with_qs(
        base_url,
        gorunum=view_mode,
        kart=card_filter,
        kart_gorunum=card_mode,
        kart_no=str(card_idx) if card_mode == "tek" and card_idx > 1 else "",
        odak="1" if focus_mode else "",
    )

    def _mode_href(href: str) -> str:
        """Çalış modunda metin bölümlerine (#bulgular, #yalin-anlatim vb.) giden bağları
        Oku görünümüne yönlendirir; böylece ölü çapa kalmaz."""
        if (view_mode == "alistirma" and href.startswith("#")
                and not href.startswith(("#kaynakca", "#ref-", "#bilgi-kartlari", "#kavram-haritasi", "#kendini-sina", "#feynman-ozet"))):
            return _with_qs(base_url, gorunum="rapor", odak="1" if focus_mode else "") + href
        return href

    all_cards = build_study_cards(parsed, bib, run_id, toc=toc)
    for c in all_cards:
        c["key"] = card_key(c["question"])

    def _is_due(c: dict) -> bool:
        return is_due(card_ratings.get(c["key"]), today_iso or "")

    mastered_n = sum(1 for c in all_cards
                     if (card_ratings.get(c["key"]) or {}).get("durum") == "bildim" and not _is_due(c))
    due_n = sum(1 for c in all_cards if _is_due(c))

    if card_filter == "tekrar":
        shown_cards = [c for c in all_cards if _is_due(c)]
    else:
        shown_cards = [c for c in all_cards if not card_filter or c.get("tone") == card_filter]
    cards_html = ""
    if all_cards:
        cat_counts = {
            "": len(all_cards),
            "tekrar": due_n,
            "yalin": sum(1 for c in all_cards if c.get("tone") == "yalin"),
            "bulgu": sum(1 for c in all_cards if c.get("tone") == "bulgu"),
            "sinir": sum(1 for c in all_cards if c.get("tone") == "sinir"),
            "kaynak": sum(1 for c in all_cards if c.get("tone") == "kaynak"),
        }
        cat_tabs = (("", "Tümü"), ("tekrar", "Tekrar bekleyen"), ("yalin", "Yalın"),
                    ("bulgu", "Bulgular"), ("sinir", "Sınırlar"), ("kaynak", "Kaynaklar"))
        cat_bar = ("<nav class='card-filter' aria-label='Bilgi kartı kategorisi'>" + "".join(
            f"<a href='{html.escape(_with_qs(base_url, gorunum=view_mode, kart=k, kart_gorunum=card_mode, odak='1' if focus_mode else ''))}#bilgi-kartlari'"
            + (" aria-current='true'" if k == card_filter else "")
            + f">{lbl}<span>{cat_counts[k]}</span></a>"
            for k, lbl in cat_tabs if k == "" or cat_counts[k] > 0
        ) + "</nav>")

        all_href = _with_qs(base_url, gorunum=view_mode, kart=card_filter, kart_gorunum="", odak="1" if focus_mode else "")
        one_href = _with_qs(base_url, gorunum=view_mode, kart=card_filter, kart_gorunum="tek", kart_no="1", odak="1" if focus_mode else "")
        anki_btn = (f"<a class='btn btn-sm ghost' href='/kartlar/indir/{run_id}' title='Anki veya RemNote için TSV indir'>Anki (.tsv)</a>"
                    if run_id else "")
        mode_switch = (
            "<div class='cards-tools'>"
            "<nav class='drill-switch' aria-label='Kart görünümü'>"
            f"<a href='{html.escape(all_href)}#bilgi-kartlari'" + (" aria-current='true'" if card_mode == "" else "") + ">Tüm kartlar</a>"
            f"<a href='{html.escape(one_href)}#bilgi-kartlari'" + (" aria-current='true'" if card_mode == "tek" else "") + ">Tek kart</a>"
            f"</nav>{anki_btn}</div>"
        )

        grade_labels = {"bildim": ("✓ Biliyorum", "ok"), "zor": ("~ Zorlandım", ""), "tekrar": ("↻ Tekrar et", "warn")}
        mastery_pct = round(100 * mastered_n / len(all_cards)) if all_cards else 0
        mastery_bar = (
            "<div class='mastery-strip' aria-label='Kart pekiştirme durumu'>"
            f"<span class='small'><strong>{mastered_n}/{len(all_cards)}</strong> kart pekiştirildi"
            + (f" · <strong>{due_n}</strong> tekrar bekliyor" if due_n else "")
            + "</span><div class='drill-meter' aria-hidden='true'><span style='width:"
            f"{mastery_pct}%'></span></div></div>"
        ) if (mastered_n or due_n or card_mode == "tek") else ""

        if card_mode == "tek" and shown_cards:
            total_c = len(shown_cards)
            cur_i = max(1, min(card_idx, total_c))
            c = shown_cards[cur_i - 1]
            pct = round(100 * cur_i / total_c)
            tone = html.escape(c.get("tone") or "bulgu")
            extra_doi = (f"<a class='link-more' href='{html.escape(c['doi_url'])}' target='_blank' "
                         "rel='noopener noreferrer'>DOI doğrula (yeni sekme)</a>") if c.get("doi_url") else ""
            prev_link = (
                f"<a class='btn btn-sm' accesskey='p' href='{html.escape(_with_qs(base_url, gorunum=view_mode, kart=card_filter, kart_gorunum='tek', kart_no=str(cur_i - 1), odak='1' if focus_mode else ''))}#bilgi-kartlari'>← Önceki kart <kbd>P</kbd></a>"
                if cur_i > 1 else "<span class='btn btn-sm' aria-disabled='true' disabled>← Önceki kart</span>"
            )
            next_link = (
                f"<a class='btn btn-sm' accesskey='n' href='{html.escape(_with_qs(base_url, gorunum=view_mode, kart=card_filter, kart_gorunum='tek', kart_no=str(cur_i + 1), odak='1' if focus_mode else ''))}#bilgi-kartlari'>Sonraki kart → <kbd>N</kbd></a>"
                if cur_i < total_c else "<span class='btn btn-sm' aria-disabled='true' disabled>Sonraki kart →</span>"
            )
            cur_rate = card_ratings.get(c["key"]) or {}
            st_lbl, st_cls = _card_status_badge(cur_rate, today_iso)
            rate_badge = f"<span class='fc-status {st_cls}'>{html.escape(st_lbl)}</span>"
            if cur_i < total_c:
                next_after_rate = _with_qs(
                    base_url, gorunum=view_mode, kart=card_filter, kart_gorunum="tek",
                    kart_no=str(cur_i + 1), odak="1" if focus_mode else "",
                ) + "#bilgi-kartlari"
            else:
                next_after_rate = _with_qs(
                    base_url, gorunum=view_mode, kart=card_filter, kart_gorunum="tek",
                    kart_no="1", tur_bitti="1", odak="1" if focus_mode else "",
                ) + "#bilgi-kartlari"
            done_banner = ""
            if drill_done:
                hard_n = sum(1 for x in all_cards if (card_ratings.get(x["key"]) or {}).get("durum") == "zor")
                again_n = sum(1 for x in all_cards if (card_ratings.get(x["key"]) or {}).get("durum") == "tekrar")
                due_again_href = _with_qs(
                    base_url, gorunum=view_mode, kart="tekrar", kart_gorunum="tek",
                    kart_no="1", odak="1" if focus_mode else "",
                ) + "#bilgi-kartlari"
                done_banner = (
                    "<div class='note ok drill-done' role='status'>"
                    f"<p><strong>Alıştırma turu tamamlandı!</strong> "
                    f"<strong>{mastered_n}</strong> biliyorum · <strong>{hard_n}</strong> zorlandım · "
                    f"<strong>{again_n}</strong> tekrar."
                    + (f" <a href='{html.escape(due_again_href)}'>Tekrar bekleyenleri çalış →</a>" if again_n else "")
                    + "</p></div>"
                )
            rate_bar = ""
            if run_id and card_csrf:
                def _gap(grade: str) -> str:
                    same_today = (cur_rate.get("durum") == grade and cur_rate.get("tarih") == today_iso
                                  and grade != "tekrar")
                    n = int(cur_rate.get("aralik", 0) or 0) if same_today else schedule(cur_rate, grade)["aralik"]
                    return "bugün" if n == 0 else f"+{n}g"
                rate_opts = (
                    ("tekrar", f"Tekrar et ({_gap('tekrar')})", "grade-warn", "1"),
                    ("zor", f"Zorlandım ({_gap('zor')})", "grade-mid", "2"),
                    ("bildim", f"Biliyorum ({_gap('bildim')})", "grade-ok", "3"),
                )
                r_forms = "".join(
                    f"<form method='post' action='/kart-puan/{run_id}' class='inline-form'>{card_csrf}"
                    f"<input type='hidden' name='kart_key' value='{html.escape(c['key'])}'>"
                    f"<input type='hidden' name='puan' value='{g}'>"
                    f"<input type='hidden' name='geri' value='{html.escape(next_after_rate)}'>"
                    f"<button class='btn btn-sm {cls}' type='submit' accesskey='{ak}'>{lbl} <kbd>{ak}</kbd></button></form>"
                    for g, lbl, cls, ak in rate_opts
                )
                rate_bar = (
                    "<div class='grade-bar' role='group' aria-label='Kendini değerlendir'>"
                    "<span class='small muted'>Bu kartı ne kadar rahat hatırladın?</span>"
                    f"<div class='grade-btns'>{r_forms}</div></div>"
                )
            full_cite_html = (f"<p class='fc-full-cite'>{html.escape(c['full_cite'])}</p>"
                              if c.get("full_cite") else "")
            cards_body = (
                f"{done_banner}<div class='drill-stage fc-{tone}'>"
                "<div class='drill-top'>"
                f"<span class='fc-kind'>{html.escape(c['kind'])}</span>"
                f"<div class='drill-top-r'>{rate_badge}<span class='drill-pos' aria-label='Kart konumu'>{cur_i} / {total_c}</span></div></div>"
                f"<div class='drill-meter' aria-hidden='true'><span style='width:{pct}%'></span></div>"
                f"<h3 class='drill-q'>{html.escape(c['question'])}</h3>"
                "<details class='drill-reveal'>"
                "<summary class='btn drill-btn' accesskey='y'><span class='dr-show'>Yanıtı göster <kbd>Y</kbd></span><span class='dr-hide'>Yanıtı gizle <kbd>Y</kbd></span></summary>"
                f"<div class='drill-ans'><p>{html.escape(c['answer'])}</p>"
                f"{full_cite_html}{rate_bar}"
                f"<div class='fc-foot'><a class='link-more' href='{html.escape(_mode_href(c['anchor_href']))}'>"
                f"{html.escape(c['anchor_label'])}</a>{extra_doi}</div></div></details>"
                f"<div class='drill-nav'>{prev_link}{next_link}</div></div>"
            )
        else:
            card_items = []
            for c in shown_cards:
                extra_doi = (f"<a class='link-more' href='{html.escape(c['doi_url'])}' target='_blank' "
                             "rel='noopener noreferrer'>DOI doğrula (yeni sekme)</a>") if c.get("doi_url") else ""
                tone = html.escape(c.get("tone") or "bulgu")
                r_info = card_ratings.get(c["key"]) or {}
                st_lbl, st_cls = _card_status_badge(r_info, today_iso)
                status_pill = f"<span class='fc-status {st_cls}'>{html.escape(st_lbl)}</span>"
                full_cite_html = (f"<p class='fc-full-cite'>{html.escape(c['full_cite'])}</p>"
                                  if c.get("full_cite") else "")
                card_items.append(
                    f"<details class='flashcard fc-{tone}'>"
                    f"<summary><span class='fc-top-row'><span class='fc-kind'>{html.escape(c['kind'])}</span>{status_pill}</span>"
                    f"<span class='fc-q'>{html.escape(c['question'])}</span>"
                    "<span class='fc-cue'>Cevabı gör</span></summary>"
                    f"<div class='fc-body'><p>{html.escape(c['answer'])}</p>"
                    f"{full_cite_html}"
                    f"<div class='fc-foot'><a class='link-more' href='{html.escape(_mode_href(c['anchor_href']))}'>"
                    f"{html.escape(c['anchor_label'])}</a>{extra_doi}</div></div></details>"
                )
            cards_body = (f"<div class='cards-grid'>{''.join(card_items)}</div>" if card_items
                          else "<p class='empty'>Bu kategoride kart yok.</p>")

        cards_html = (
            "<section class='cards-sec' id='bilgi-kartlari' aria-labelledby='h-kartlar'>"
            "<div class='cards-head'><div><h2 id='h-kartlar'>Kısa bilgi kartları</h2>"
            f"<span class='small muted'>{len(shown_cards)}/{len(all_cards)} aktif tekrar kartı · cevabı görmek için tıklayın</span></div>"
            f"{mode_switch}</div>"
            f"{mastery_bar}{cat_bar}{cards_body}</section>"
        )

    # Kavram & Kanıt İlişki Haritası
    cmap = build_concept_map(parsed, toc, bib)
    concept_html = ""
    if cmap["nodes"] or cmap["total"]:
        ev_bar = ""
        if cmap["total"]:
            full_pct = round(100 * cmap["full"] / cmap["total"]) if cmap["total"] else 0
            peer_bits = []
            if cmap["peer"]:
                peer_bits.append(f"<strong>{cmap['peer']}</strong> doğrulandı")
            if cmap["peer_indirect"]:
                peer_bits.append(f"<strong>{cmap['peer_indirect']}</strong> dolaylı hakemli")
            ev_bar = (
                "<div class='evidence-bar'>"
                f"<div class='ev-stats'><span><strong>{cmap['total']}</strong> kaynak</span>"
                f"<span><strong>{cmap['full']}</strong> tam metin</span>"
                f"<span><strong>{cmap['abstract']}</strong> yalnız özet</span>"
                + (f"<span>{' · '.join(peer_bits)}</span>" if peer_bits else "")
                + "</div>"
                f"<div class='ev-meter' aria-hidden='true'><span style='width:{full_pct}%'></span></div></div>"
            )
        node_items = []
        for idx, n in enumerate(cmap["nodes"], 1):
            chips = "".join(
                f"<a class='cite-chip' href='#ref-{c}'>{c}</a>" if c in valid_ids else f"<span class='cite-chip'>{c}</span>"
                for c in n["codes"]
            )
            node_items.append(
                "<li class='concept-node'>"
                f"<div class='cn-head'><span class='cn-num'>{idx}</span>"
                f"<a class='cn-title' href='{html.escape(_mode_href('#' + n['sid']))}'>{html.escape(n['title'])}</a></div>"
                + (f"<p class='cn-sum'>{html.escape(n['summary'])}</p>" if n["summary"] else "")
                + (f"<div class='cn-codes'>{chips}</div>" if chips else "")
                + "</li>"
            )
        concept_html = (
            "<section class='concept-sec' id='kavram-haritasi' aria-labelledby='h-kavram'>"
            "<div class='cards-head'><h2 id='h-kavram'>Kavram ve kanıt haritası</h2>"
            "<span class='small muted'>Bulguların yapı taşları ve dayandığı kaynaklar</span></div>"
            f"{ev_bar}"
            + (f"<ol class='concept-flow'>{''.join(node_items)}</ol>" if node_items else "")
            + "</section>"
        )

    # Kendini Sına — Eleştirel Okuma Kontrolü
    checks = build_self_check(parsed, bib)
    quiz_html = ""
    if checks:
        q_items = []
        for idx, q in enumerate(checks, 1):
            q_items.append(
                "<details class='quiz-card'>"
                f"<summary><span class='qz-tag'>{idx}. {html.escape(q['tag'])}</span>"
                f"<span class='qz-q'>{html.escape(q['prompt'])}</span>"
                "<span class='fc-cue'>Yanıtını zihninde kur, sonra kontrol et</span></summary>"
                f"<div class='qz-body'><p>{html.escape(q['answer'])}</p>"
                f"<a class='link-more' href='{html.escape(_mode_href(q['href']))}'>{html.escape(q['href_label'])}</a></div></details>"
            )
        quiz_html = (
            "<section class='quiz-sec' id='kendini-sina' aria-labelledby='h-sina'>"
            "<div class='cards-head'><h2 id='h-sina'>Kendini sına</h2>"
            "<span class='small muted'>Eleştirel okuma ve kanıt sınırı kontrolü</span></div>"
            f"<div class='quiz-list'>{''.join(q_items)}</div></section>"
        )

    # Feynman Tekniği — Kendi Cümlelerinle Özetle (kişisel not)
    feynman_html = ""
    if feynman and run_id:
        f_text = feynman.get("text") or ""
        f_rev = int(feynman.get("rev") or 0)
        f_csrf = feynman.get("csrf") or ""
        f_action = feynman.get("action") or f"/ozet/{run_id}"
        f_return = feynman.get("return_to") or f"/?gun={run_id}"
        f_saved = bool(feynman.get("saved"))
        f_updated = feynman.get("updated") or ""
        f_error = feynman.get("error") or ""
        status_msg = ""
        if f_error:
            status_msg = f"<div class='note err' role='alert'><p><strong>Özet kaydedilemedi.</strong> {html.escape(f_error)}</p></div>"
        elif f_saved:
            status_msg = (f"<div class='note ok' role='status'><p><strong>Kişisel özetiniz kaydedildi.</strong> "
                          f"{html.escape(f_updated)}, revizyon {f_rev}.</p></div>")
        elif f_rev > 0:
            status_msg = f"<p class='small muted'>Son kayıt: {html.escape(f_updated)} (revizyon {f_rev}).</p>"
        f_words = len(re.findall(r"\S+", f_text))
        word_badge = f"<span class='badge ok'>{f_words} kelime · Özümsendi</span>" if f_words >= 15 else (
            f"<span class='badge'>{f_words} kelime</span>" if f_words > 0 else ""
        )
        feynman_html = (
            "<section class='feynman-sec' id='feynman-ozet' aria-labelledby='h-feynman'>"
            f"<div class='cards-head'><div><h2 id='h-feynman'>Kendi cümlelerinle özetle (Feynman)</h2>"
            "<span class='small muted'>Konuyu gerçekten özümsediğini test et ve bulanık noktaları yakala</span></div>"
            f"{word_badge}</div>"
            "<ol class='feynman-steps'><li><strong>Ana fikir:</strong> Konuyu teknik jargon kullanmadan tek cümlede tanımla.</li>"
            "<li><strong>En güçlü bulgu &amp; sınır:</strong> Akılda kalan bulguyu ve en önemli kanıt sınırını yaz.</li>"
            "<li><strong>YBS yansıması:</strong> Bu bilgi bir kurumda/projede hangi kararı değiştirir? Hangi kavram hâlâ bulanık?</li></ol>"
            f"{status_msg}"
            f"<form method='post' action='{html.escape(f_action)}' class='feynman-form'>"
            f"{f_csrf}<input type='hidden' name='rev' value='{f_rev}'>"
            f"<input type='hidden' name='geri' value='{html.escape(f_return)}'>"
            "<label class='sr-only' for='feynman-metin'>Kendi cümlelerimle özet</label>"
            f"<textarea id='feynman-metin' name='metin' rows='5' maxlength='20000' "
            "placeholder='Bu konuyu bir arkadaşıma 3 cümlede şöyle anlatırdım…'>"
            f"{html.escape(f_text)}</textarea>"
            "<div class='feynman-foot'><button class='btn' type='submit'>Özeti kaydet</button>"
            "<span class='small muted'>Yalnız panel_notlari/ altında kişisel not olarak saklanır; raporu değiştirmez.</span></div>"
            "</form></section>"
        )

    # B1: Tarama dostu meta çipleri + başlık üstü üst satır (eyebrow) + Hakemli <details> açıklaması
    read_min = _est_minutes(parsed["apa_md"] + "\n" + (parsed["plain_md"] or ""))
    ozet_text_for_min = (kisa_sec[2] if kisa_sec else "") + "\n" + (parsed["plain_md"] or "")
    ozet_min = _est_minutes(ozet_text_for_min)
    if cmap["peer"] and cmap["peer_indirect"]:
        peer_str = f"{cmap['peer']} doğrulandı / {cmap['peer_indirect']} dolaylı"
    elif cmap["peer"]:
        peer_str = f"{cmap['peer']}/{cmap['total']} doğrulandı"
    elif cmap["peer_indirect"]:
        peer_str = f"{cmap['peer_indirect']}/{cmap['total']} dolaylı"
    else:
        peer_str = "Belirsiz"

    eyebrow_html = ""
    if eyebrow_text:
        eyebrow_html = f"<p class='studio-eyebrow'>{html.escape(eyebrow_text)}</p>"
    elif report_meta_html:
        eyebrow_html = f"<p class='studio-eyebrow'>{report_meta_html}</p>"

    peer_chip = (
        "<details class='meta-explain'>"
        f"<summary class='meta-chip'><span class='mc-ico' aria-hidden='true'>✓</span>"
        f"<span>Hakemli: <strong>{html.escape(peer_str)}</strong></span></summary>"
        "<div class='meta-explain-body'>"
        "<p><strong>Doğrulandı:</strong> Derginin hakemli olduğu birincil kaynaktan teyit edildi.</p>"
        "<p><strong>Dolaylı:</strong> Dergi veya yayıncı indeksi üzerinden hakemli olarak sınıflandırıldı; "
        "doğrudan hakem beyanı ayrıca doğrulanmadı.</p>"
        "</div></details>"
    )
    meta_chips = (
        "<div class='meta-chips' aria-label='Rapor özeti'>"
        f"<span class='meta-chip'><span class='mc-ico' aria-hidden='true'>⏱</span><span><strong>~{read_min} dk</strong> okuma</span></span>"
        f"<span class='meta-chip'><span class='mc-ico' aria-hidden='true'>📄</span><span><strong>{cmap['total']}</strong> kaynak · <strong>{cmap['full']}</strong> tam metin</span></span>"
        f"{peer_chip}"
        f"<span class='meta-chip'><span class='mc-ico' aria-hidden='true'>🃏</span><span><strong>{len(all_cards)}</strong> kart</span></span>"
        "</div>"
    )

    # B2: 3 amaç odaklı görünüm sekmesi (Hızlı bakış / Oku / Çalış) + alt ipucu
    mode_tabs = (
        ("ozet", "Hızlı bakış", f"~{ozet_min} dk · özet ve sade anlatım"),
        ("rapor", "Oku", f"~{read_min} dk · tam rapor"),
        ("alistirma", "Çalış", f"{len(all_cards)} kart · kendini sına ve özet"),
    )
    mode_bar = ("<nav class='mode-tabs' aria-label='Çalışma görünümü'>" + "".join(
        f"<a href='{html.escape(_with_qs(base_url, gorunum=k, odak='1' if focus_mode else ''))}'"
        + (" aria-current='page'" if k == view_mode else "")
        + f"><span class='mt-lbl'>{lbl}</span><span class='mt-hint'>{hint}</span></a>"
        for k, lbl, hint in mode_tabs
    ) + "</nav>")

    # B4: Aktif görünümdeki bölümler + sunucu tarafı okuma süreleri + ilerleme şeridi + sağ sütun İçindekiler
    sec_body_map = {sid: body for _, sid, body in parsed.get("apa_sections", [])}
    sec_items: list[tuple[str, str, int | None]] = []  # (sid, label, mins)
    if view_mode == "ozet":
        for lvl, sid, t in ozet_toc:
            if lvl == 2:
                sec_items.append((sid, t, _est_minutes(sec_body_map.get(sid, ""))))
        if parsed["plain_md"]:
            sec_items.append((parsed["plain_id"], "Yalın anlatım", _est_minutes(parsed["plain_md"])))
    elif view_mode in ("rapor", "tumu"):
        for lvl, sid, t in toc:
            if lvl == 2:
                sec_items.append((sid, t, _est_minutes(sec_body_map.get(sid, ""))))
        if parsed["plain_md"]:
            sec_items.append((parsed["plain_id"], "Yalın anlatım", _est_minutes(parsed["plain_md"])))
    if all_cards and view_mode in ("tumu", "alistirma"):
        sec_items.append(("bilgi-kartlari", "Bilgi kartları", None))
    if concept_html and view_mode in ("tumu", "alistirma"):
        sec_items.append(("kavram-haritasi", "Kavram haritası", None))
    if quiz_html and view_mode in ("tumu", "alistirma"):
        sec_items.append(("kendini-sina", "Kendini sına", None))
    if feynman_html and view_mode in ("tumu", "alistirma"):
        sec_items.append(("feynman-ozet", "Kendi özetim", None))

    # Kaldığın yerden devam et (bölüm çerezi)
    resume_sec_html = ""
    if last_section and last_section != active_section:
        match_sec = next((s for s in sec_items if s[0] == last_section), None)
        if match_sec:
            resume_sec_html = (
                "<div class='sec-resume'>"
                f"<a class='resume-cta' href='#{html.escape(match_sec[0])}'>"
                f"{html.escape(match_sec[1])} bölümünden devam et →</a></div>"
            )

    # Bölüm çipleri (dar ekran & tablet için; 1150px+ masaüstünde sağ sütun İçindekiler görünür)
    jump_links = [
        f"<a href='#{html.escape(sid)}'" + (" aria-current='location'" if sid == active_section else "")
        + f">{html.escape(lbl)}" + (f" <span class='jb-min'>{m} dk</span>" if m else "") + "</a>"
        for sid, lbl, m in sec_items
    ]
    if not focus_mode:
        jump_links.append("<a class='only-narrow' href='#kaynakca'>Kaynakça ve DOI</a>")

    # Başlık bloğu altında "Bu raporda N bölüm" + ince numaralı ilerleme şeridi
    sec_progress_html = ""
    if sec_items:
        strip_items = []
        for idx, (sid, lbl, m) in enumerate(sec_items, 1):
            bolum_href = _with_qs(base_url, gorunum=view_mode, odak="1" if focus_mode else "", bolum=sid) + f"#{sid}"
            is_act = (sid == active_section) or (not active_section and sid == last_section)
            min_txt = f" · {m} dk" if m else ""
            strip_items.append(
                f"<li class='{'is-active' if is_act else ''}'>"
                f"<a href='{html.escape(bolum_href)}'>"
                f"<span class='sp-num'>{idx:02d}</span>"
                f"<span class='sp-lbl'>{html.escape(lbl)}</span>"
                f"<span class='sp-min'>{html.escape(min_txt)}</span></a></li>"
            )
        sec_progress_html = (
            "<div class='sec-overview' id='bolum-gezinti'>"
            f"<div class='sec-ov-head'><span class='small muted'>Bu raporda <strong>{len(sec_items)}</strong> bölüm</span>{resume_sec_html}</div>"
            f"<ol class='sec-strip' aria-label='Bölüm ilerleme şeridi'>{''.join(strip_items)}</ol>"
            "</div>"
        )

    jump_bar = (
        "<details class='in-report'><summary>Bu raporda</summary>"
        f"<nav class='jumpbar' aria-label='Bölümler'>{''.join(jump_links)}</nav></details>"
        f"<nav class='jumpbar jumpbar-wide' aria-label='Bölümler'>{''.join(jump_links)}</nav>"
    ) if jump_links else ""

    # Masaüstü (>=1150px) sağ sütun yapışkan numaralı İçindekiler
    toc_panel_html = ""
    if sec_items and not focus_mode:
        toc_lis = []
        for idx, (sid, lbl, m) in enumerate(sec_items, 1):
            min_tag = f"<span class='toc-min'>{m} dk</span>" if m else ""
            toc_lis.append(
                f"<li><a href='#{html.escape(sid)}'"
                + (" aria-current='location'" if sid == active_section else "")
                + f"><span class='toc-num'>{idx:02d}</span><span class='toc-txt'>{html.escape(lbl)}</span>{min_tag}</a></li>"
            )
        toc_panel_html = (
            "<nav class='studio-toc' aria-label='İçindekiler'>"
            "<h2>İçindekiler</h2>"
            f"<ol>{''.join(toc_lis)}</ol></nav>"
        )

    # B3: Okuma durumu 3'lü segment seçici (Okunmadı / Okudum / Tekrar okuyacağım)
    cur_d = (progress.get("durum") or "") if progress else ""
    prog_html = ""
    if progress and run_id:
        p_csrf = progress.get("csrf") or ""
        p_ret = progress.get("return_to") or "/"
        p_rev = int(progress.get("rev") or 0)
        seg_opts = (
            ("", "○ Okunmadı", "seg-none"),
            ("okudum", "✓ Okudum", "seg-ok"),
            ("tekrar", "↻ Tekrar okuyacağım", "seg-warn"),
        )
        seg_forms = "".join(
            f"<form method='post' action='/durum/{run_id}' class='inline-form'>{p_csrf}"
            f"<input type='hidden' name='rev' value='{p_rev}'>"
            f"<input type='hidden' name='geri' value='{html.escape(p_ret)}'>"
            f"<input type='hidden' name='durum' value='{val}'>"
            f"<button class='seg-btn {cls}{' is-active' if cur_d == val else ''}' type='submit' "
            f"aria-pressed='{'true' if cur_d == val else 'false'}'>{lbl}</button></form>"
            for val, lbl, cls in seg_opts
        )
        prog_html = f"<div class='status-seg' role='group' aria-label='Okuma durumu'>{seg_forms}</div>"

    focus_href = _with_qs(base_url, gorunum=view_mode, odak="" if focus_mode else "1")
    focus_lbl = "Odak modundan çık" if focus_mode else "Odak modu"
    all_one_page_href = _with_qs(base_url, gorunum="tumu", odak="1" if focus_mode else "")
    size_picker = _size_picker_html(text_size, cur_url)
    comfort_rows = _comfort_rows_html(comfort, text_size, cur_url)

    # B3: Tek birincil eylem (okunmamışsa Okumaya başla, okunduysa Kartlarla çalış)
    start_btn = ""
    if primary_read:
        if cur_d == "okudum" and all_cards:
            study_cta_href = _with_qs(base_url, gorunum="alistirma", odak="1" if focus_mode else "") + "#bilgi-kartlari"
            start_btn = f"<a class='btn primary' href='{html.escape(study_cta_href)}'>Kartlarla çalış</a>"
        else:
            start_btn = "<a class='btn primary' href='#okuma-alani'>Okumaya başla</a>"

    opts_menu = (
        "<details class='opt-menu'><summary aria-label='Rapor seçenekleri'>⋯ Seçenekler</summary><div class='opt-panel'>"
        f"<div class='opt-row'><span class='small muted'>Yazı boyutu</span>{size_picker}</div>"
        f"{comfort_rows}"
        f"{actions_html}"
        f"<a class='link-more' href='{html.escape(all_one_page_href)}'>Hepsini tek sayfada göster</a>"
        f"<a class='link-more' href='{html.escape(focus_href)}'>{focus_lbl}</a>"
        f"{extra_options_html}</div></details>"
    )
    font_cur = comfort.get("font") or "sans"
    font_toggle_href = f"/konfor?font={'sans' if font_cur == 'serif' else 'serif'}&amp;geri={quote(cur_url, safe='/')}"
    font_toggle_lbl = "Serif ✓" if font_cur == "serif" else "Serif"
    focus_bar = (
        "<div class='focus-bar' role='region' aria-label='Odak modu kontrolleri'>"
        f"<a class='btn btn-sm focus-exit' href='{html.escape(focus_href)}'>← Odak modundan çık</a>"
        f"<div class='focus-controls'>{size_picker}"
        f"<a class='btn btn-sm{' active-ok' if font_cur == 'serif' else ''}' href='{font_toggle_href}' title='Akademik Serif yazı tipi'>{font_toggle_lbl}</a>"
        "</div></div>"
    ) if focus_mode else ""
    studio_toolbar = f"<div class='studio-bar'>{start_btn}{prog_html}{opts_menu}</div>"

    # 3-Adımlı Öğrenme Yolu (Çalış modunda üstte net motivasyon çubuğu)
    step_read = bool(progress and progress.get("durum") == "okudum")
    step_cards = bool(all_cards and mastered_n >= min(3, len(all_cards)))
    step_feyn = bool(feynman and len(re.findall(r"\S+", feynman.get("text") or "")) >= 10)
    journey_html = (
        "<ol class='journey-bar' aria-label='Öğrenme adımları'>"
        f"<li class='{'done' if step_read else ''}'><strong>1. Oku</strong><span>{'Tamamlandı' if step_read else 'Okudum olarak işaretle'}</span></li>"
        f"<li class='{'done' if step_cards else ''}'><strong>2. Pekiştir</strong><span>{mastered_n}/{len(all_cards)} kart biliyorum</span></li>"
        f"<li class='{'done' if step_feyn else ''}'><strong>3. Anlat</strong><span>{'Feynman özeti hazır' if step_feyn else 'Kendi cümlelerinle özetle'}</span></li>"
        "</ol>"
    ) if (view_mode == "alistirma" and run_id) else ""

    # Sağ Kaynakça & DOI Doğrulama paneli (A3: tekil atıf dönüşleri + kaç kez geçtiği, C2: :target ile otomatik görünür önizleme)
    bib_rows = []
    doi_count = sum(1 for b in bib if b.get("doi_url"))
    for b in bib:
        aday = b.get("aday_no")
        ref_id = f" id='ref-{aday}'" if aday else ""
        code_tag = f"<span class='bib-code'>{html.escape(aday)}</span>" if aday else ""
        acc_lbl = ("Tam metin PDF" if b.get("pdf_ok")
                   else "Yalnız özet" if b.get("erisim") == "yalnizca_ozet"
                   else "Tam metin" if b.get("erisim") == "tam_metin" else "")
        acc_cls = " ok" if b.get("pdf_ok") else ""
        acc_badge = f"<span class='badge{acc_cls}'>{acc_lbl}</span>" if acc_lbl else ""
        hakem_lbl = ("Hakemli" if b.get("hakem") == "dogrulandi"
                     else "Dolaylı hakemli" if b.get("hakem") == "dolayli"
                     else "Hakem belirsiz" if b.get("hakem") == "belirsiz" else "")

        apa_clean = _strip_trailing_doi(b["apa"]) if b.get("doi_url") else b["apa"]
        apa_rendered, _ = render_markdown(apa_clean)
        apa_inner = re.sub(r"^<p[^>]*>|</p>$", "", apa_rendered.strip())

        links = []
        if b.get("doi_url"):
            links.append(f"<a class='btn btn-sm' href='{html.escape(b['doi_url'])}' target='_blank' "
                         "rel='noopener noreferrer'>DOI doğrula (yeni sekme)</a>")
        if b.get("source_url"):
            links.append(f"<a class='link-more' href='{html.escape(b['source_url'])}'>Kaynak ve not</a>")
        if b.get("pdf_url"):
            links.append(f"<a class='link-more' href='{html.escape(b['pdf_url'])}' target='_blank' rel='noopener'>PDF</a>")

        occ_ids = cite_anchors.get(aday) or [] if aday else []
        first_cite = occ_ids[0] if occ_ids else None
        occ_html = ""
        if occ_ids:
            occ_links = " ".join(
                f"<a class='cite-occ' href='#{aid}' title='Metindeki {i}. atfa dön'>{_sup_num(i)}</a>"
                for i, aid in enumerate(occ_ids, 1)
            )
            occ_html = f"<span class='bib-occ'>Metinde {len(occ_ids)} kez: {occ_links}</span>"
            links.append(f"<a class='link-more back-cite' href='#{first_cite}'>← Okuduğum yere dön</a>")

        short_head = _short_author_year(apa_clean, aday or _short_bib_head(apa_clean))
        target_bar = (
            f"<div class='bib-target-bar'>"
            f"<div class='btb-top'><span>Seçilen atıf</span>"
            + (f"<a class='back-cite-pill' href='#{first_cite}'>← Okuduğum yere dön</a>" if first_cite else "")
            + "</div>"
            f"<p class='bib-apa'>{apa_inner}</p>"
            + (f"<div class='bib-target-occ'>{occ_html}</div>" if occ_html else "")
            + (f"<div class='bib-links'>{''.join(links[:3])}</div>" if links[:3] else "")
            + "</div>"
        )
        bib_rows.append(
            f"<li class='bib-item'{ref_id}>{target_bar}"
            "<details class='bib-det'>"
            f"<summary><span class='bib-top'>{code_tag}<span class='bib-short'>{html.escape(short_head)}</span></span>"
            f"<span class='bib-meta'>{acc_badge}"
            + (f"<span class='small muted'>{hakem_lbl}</span>" if hakem_lbl else "")
            + "</span></summary>"
            f"<div class='bib-body'><p class='bib-apa'>{apa_inner}</p>"
            + (f"<div class='bib-occ-row'>{occ_html}</div>" if occ_html else "")
            + (f"<div class='bib-links'>{''.join(links)}</div>" if links else "")
            + "</div></details></li>"
        )

    bib_panel = "" if focus_mode else (
        "<div class='studio-aside'>"
        f"{toc_panel_html}"
        "<aside class='bib-panel' id='kaynakca' aria-labelledby='h-kaynakca'>"
        "<div class='bib-head'><h2 id='h-kaynakca'>Kaynakça ve DOI doğrulama</h2>"
        f"<p class='small muted'>{len(bib)} kaynak · {doi_count} DOI · ayrıntı için kaynağa dokunun</p></div>"
        + (f"<ol class='bib-list'>{''.join(bib_rows)}</ol>" if bib_rows
           else "<p class='empty'>Bu raporda kayıtlı kaynakça bulunamadı.</p>")
        + (f"<div class='bib-foot'><a class='btn' href='/kaynaklar/{run_id}'>Tüm kaynaklar ve notlarım</a></div>"
           if run_id else "")
        + "</aside></div>"
    )

    # Seçili görünüme göre içerik akışı
    if view_mode == "ozet":
        main_flow = f"{terms_html}<article class='doc studio-apa' id='okuma-alani'>{ozet_only_html}</article>{plain_html}"
    elif view_mode == "rapor":
        main_flow = f"{terms_html}<article class='doc studio-apa' id='okuma-alani' aria-label='APA 7 literatür sentezi'>{apa_html}</article>{plain_html}"
    elif view_mode == "alistirma":
        main_flow = f"<div id='okuma-alani'>{journey_html}{cards_html}{concept_html}{quiz_html}{feynman_html}</div>"
    else:
        main_flow = (f"{terms_html}<article class='doc studio-apa' id='okuma-alani' aria-label='APA 7 literatür sentezi'>{apa_html}</article>"
                     f"{plain_html}{cards_html}{concept_html}{quiz_html}{feynman_html}")

    title_html = f"<h2 class='studio-title'>{html.escape(parsed['title'])}</h2>" if parsed["title"] else ""
    prog_bar = "<div class='read-progress' aria-hidden='true'></div>" if view_mode != "alistirma" else ""
    grid_cls = "studio-grid focus-grid" if focus_mode else "studio-grid"
    header_block = f"<div class='studio-head'>{eyebrow_html}{title_html}{meta_chips}{mode_bar}{studio_toolbar}{sec_progress_html}</div>"
    left_col = f"<div class='studio-main'>{focus_bar}{header_block}{jump_bar}{main_flow}</div>"
    return f"{prog_bar}<div class='{grid_cls}'>{left_col}{bib_panel}</div>"
