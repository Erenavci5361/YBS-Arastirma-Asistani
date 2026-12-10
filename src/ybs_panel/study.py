"""Okuma ve öğrenme stüdyosu yardımcıları (yalnız standart kütüphane, sıfır uydurma).

Rapor Markdown'ını APA 7 literatür sentezi, Yalın anlatım ve Kaynakça olarak ayrıştırır;
metin içi [A01, ...] atıflarını sağdaki kaynakça paneline bağlar; doğrulanmış rapor bölümleri
ve kaynak kayıtlarından betiksiz (<details>) eğitici bilgi kartları üretir.
"""
from __future__ import annotations

import html
import re
from urllib.parse import quote

from .markdown import render_markdown, slugify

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


def linkify_citations(rendered_html: str, valid_ids: set[str]) -> str:
    """Metin içi [A01, s. 6–7] atıflarını sağdaki kaynakça paneline (#ref-A01) bağlar."""
    if not valid_ids:
        return rendered_html

    def repl(m: re.Match) -> str:
        code, rest = m.group(1), m.group(2)
        if code not in valid_ids:
            return m.group(0)
        label = f"[{code}{rest}]"
        return (f"<a class='cite-chip' href='#ref-{code}' "
                f"title='{code} kaynağını sağdaki kaynakçada gör'>{label}</a>")

    # Yalnız metin düğümlerinde değiştir (HTML etiketlerinin içindeki niteliklere dokunma)
    chunks = re.split(r"(<[^>]+>)", rendered_html)
    for i in range(0, len(chunks), 2):
        chunks[i] = _ADAY_RE.sub(repl, chunks[i])
    return "".join(chunks)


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
        first_author = item["apa"].split("(")[0].strip().rstrip(",.")
        ym = re.search(r"\((\d{4}[a-z]?)\)", item["apa"])
        short_lbl = f"{first_author} ({ym.group(1)})" if ym else item["aday_no"]
        cards.append({
            "kind": f"{item['aday_no']} · {erisim_lbl}",
            "tone": "kaynak",
            "question": f"{short_lbl} bu konuya ne katkı sunuyor?",
            "answer": (f"{item['baslik']} — {item['gerekce']}" if item.get("baslik") and item.get("gerekce") else why),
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
    return {"nodes": nodes, "total": total, "full": full_n, "abstract": abs_n, "peer": peer_n}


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


def render_study_studio(md_text: str, recs: list[dict], run_id: int | None,
                        report_meta_html: str = "", actions_html: str = "",
                        feynman: dict | None = None, progress: dict | None = None) -> str:
    """İki sütunlu Okuma & Öğrenme Stüdyosu HTML'i üretir:
    Sol: APA 7 Literatür Sentezi -> Yalın Anlatım -> Kısa Bilgi Kartları -> Kavram Haritası -> Kendini Sına -> Feynman Özeti
    Sağ (yapışkan): Kaynakça & DOI Doğrulama paneli.
    """
    parsed = parse_report_sections(md_text)
    bib = build_bibliography(parsed["refs_md"], recs, run_id)
    valid_ids = {b["aday_no"] for b in bib if b.get("aday_no")}

    apa_html, toc = render_markdown(parsed["apa_md"])
    apa_html = linkify_citations(apa_html, valid_ids)

    plain_html = ""
    if parsed["plain_md"]:
        p_body, _ = render_markdown(parsed["plain_md"])
        p_body = linkify_citations(p_body, valid_ids)
        plain_html = (
            f"<section class='plain-box' id='{html.escape(parsed['plain_id'])}' aria-labelledby='h-yalin'>"
            "<div class='plain-head'><h2 id='h-yalin'>Yalın anlatım</h2>"
            "<span class='badge ok'>Sadeleştirilmiş özet</span></div>"
            f"<div class='doc'>{p_body}</div></section>"
        )
    else:
        plain_html = ("<p class='small muted plain-missing'>Bu raporda ayrı bir Yalın anlatım bölümü bulunmuyor; "
                      "aşağıdaki bilgi kartları doğrudan bulgular ve kanıt sınırlarından oluşturuldu.</p>")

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

    cards = build_study_cards(parsed, bib, run_id, toc=toc)
    cards_html = ""
    if cards:
        card_items = []
        for c in cards:
            extra_doi = (f"<a class='link-more' href='{html.escape(c['doi_url'])}' target='_blank' "
                         "rel='noopener noreferrer'>DOI doğrula (yeni sekme)</a>") if c.get("doi_url") else ""
            tone = html.escape(c.get("tone") or "bulgu")
            card_items.append(
                f"<details class='flashcard fc-{tone}'>"
                f"<summary><span class='fc-kind'>{html.escape(c['kind'])}</span>"
                f"<span class='fc-q'>{html.escape(c['question'])}</span>"
                "<span class='fc-cue'>Cevabı gör</span></summary>"
                f"<div class='fc-body'><p>{html.escape(c['answer'])}</p>"
                f"<div class='fc-foot'><a class='link-more' href='{html.escape(c['anchor_href'])}'>"
                f"{html.escape(c['anchor_label'])}</a>{extra_doi}</div></div></details>"
            )
        cards_html = (
            "<section class='cards-sec' id='bilgi-kartlari' aria-labelledby='h-kartlar'>"
            "<div class='cards-head'><h2 id='h-kartlar'>Kısa bilgi kartları</h2>"
            f"<span class='small muted'>{len(cards)} aktif tekrar kartı · cevabı görmek için karta tıklayın</span></div>"
            f"<div class='cards-grid'>{''.join(card_items)}</div></section>"
        )

    # Kavram & Kanıt İlişki Haritası
    cmap = build_concept_map(parsed, toc, bib)
    concept_html = ""
    if cmap["nodes"] or cmap["total"]:
        ev_bar = ""
        if cmap["total"]:
            full_pct = round(100 * cmap["full"] / cmap["total"]) if cmap["total"] else 0
            ev_bar = (
                "<div class='evidence-bar'>"
                f"<div class='ev-stats'><span><strong>{cmap['total']}</strong> kaynak</span>"
                f"<span><strong>{cmap['full']}</strong> tam metin</span>"
                f"<span><strong>{cmap['abstract']}</strong> yalnız özet</span>"
                + (f"<span><strong>{cmap['peer']}</strong> hakemli doğrulandı</span>" if cmap["peer"] else "")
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
                f"<a class='cn-title' href='#{html.escape(n['sid'])}'>{html.escape(n['title'])}</a></div>"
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
                f"<a class='link-more' href='{html.escape(q['href'])}'>{html.escape(q['href_label'])}</a></div></details>"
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
        feynman_html = (
            "<section class='feynman-sec' id='feynman-ozet' aria-labelledby='h-feynman'>"
            "<div class='cards-head'><h2 id='h-feynman'>Kendi cümlelerinle özetle (Feynman)</h2>"
            "<span class='small muted'>Konuyu gerçekten özümsediğini test et</span></div>"
            "<ol class='feynman-steps'><li>Konuyu tek cümlede tanımla.</li>"
            "<li>Aklında kalan en güçlü bulguyu yaz.</li>"
            "<li>Bu bulgunun en önemli kanıt sınırını ekle.</li></ol>"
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

    # Hızlı bölüm atlama çubuğu
    jump_links = [f"<a href='#{sid}'>{html.escape(t)}</a>" for lvl, sid, t in toc if lvl == 2]
    if parsed["plain_md"]:
        jump_links.append(f"<a href='#{html.escape(parsed['plain_id'])}'>Yalın anlatım</a>")
    if cards:
        jump_links.append("<a href='#bilgi-kartlari'>Bilgi kartları</a>")
    if concept_html:
        jump_links.append("<a href='#kavram-haritasi'>Kavram haritası</a>")
    if quiz_html:
        jump_links.append("<a href='#kendini-sina'>Kendini sına</a>")
    if feynman_html:
        jump_links.append("<a href='#feynman-ozet'>Kendi özetim</a>")
    jump_links.append("<a class='only-narrow' href='#kaynakca'>Kaynakça ve DOI</a>")
    jump_bar = (f"<nav class='jumpbar' aria-label='Bölümler'>{''.join(jump_links)}</nav>") if jump_links else ""

    # Sağ yapışkan Kaynakça & DOI Doğrulama paneli
    bib_rows = []
    doi_count = sum(1 for b in bib if b.get("doi_url"))
    for b in bib:
        ref_id = f" id='ref-{b['aday_no']}'" if b.get("aday_no") else ""
        code_tag = f"<span class='bib-code'>{html.escape(b['aday_no'])}</span>" if b.get("aday_no") else ""
        badges = []
        if b.get("hakem") == "dogrulandi":
            badges.append("<span class='badge ok'>Hakemli</span>")
        elif b.get("hakem") == "dolayli":
            badges.append("<span class='badge'>Hakemli (dolaylı)</span>")
        elif b.get("hakem") == "belirsiz":
            badges.append("<span class='badge warn'>Hakem belirsiz</span>")
        if b.get("pdf_ok"):
            badges.append("<span class='badge ok'>Tam metin PDF</span>")
        elif b.get("erisim") == "yalnizca_ozet":
            badges.append("<span class='badge'>Yalnız özet</span>")
        elif b.get("erisim") == "tam_metin":
            badges.append("<span class='badge'>Tam metin</span>")

        apa_rendered, _ = render_markdown(b["apa"])
        apa_inner = re.sub(r"^<p[^>]*>|</p>$", "", apa_rendered.strip())
        links = []
        if b.get("doi_url"):
            links.append(f"<a class='btn btn-sm' href='{html.escape(b['doi_url'])}' target='_blank' "
                         f"rel='noopener noreferrer'>DOI doğrula (yeni sekme)</a>")
        if b.get("source_url"):
            links.append(f"<a class='link-more' href='{html.escape(b['source_url'])}'>Kaynak ve not</a>")
        if b.get("pdf_url"):
            links.append(f"<a class='link-more' href='{html.escape(b['pdf_url'])}' target='_blank' "
                         "rel='noopener'>PDF</a>")
        bib_rows.append(
            f"<li class='bib-item'{ref_id}>"
            f"<div class='bib-top'>{code_tag}<span class='bib-badges'>{''.join(badges)}</span></div>"
            f"<p class='bib-apa'>{apa_inner}</p>"
            + (f"<div class='bib-links'>{''.join(links)}</div>" if links else "")
            + "</li>"
        )

    bib_panel = (
        "<aside class='bib-panel' id='kaynakca' aria-labelledby='h-kaynakca'>"
        "<div class='bib-head'><h2 id='h-kaynakca'>Kaynakça ve DOI doğrulama</h2>"
        f"<p class='small muted'>{len(bib)} kaynak · {doi_count} DOI bağlantısı</p></div>"
        + (f"<ol class='bib-list'>{''.join(bib_rows)}</ol>" if bib_rows
           else "<p class='empty'>Bu raporda kayıtlı kaynakça bulunamadı.</p>")
        + (f"<div class='bib-foot'><a class='btn' href='/kaynaklar/{run_id}'>Tüm kaynaklar ve notlarım</a></div>"
           if run_id else "")
        + "</aside>"
    )

    # Okuma metrik şeridi (gerçek metin ve kaynakça verisinden)
    words = len(re.findall(r"\S+", md_text))
    read_min = max(1, round(words / 210))
    metrics = [
        ("Okuma süresi", f"~{read_min} dk"),
        ("Kaynak", f"{cmap['total']} ({cmap['full']} tam metin)"),
        ("Hakemli", f"{cmap['peer']}/{cmap['total']}" if cmap["total"] else "—"),
        ("Bilgi kartı", str(len(cards))),
    ]
    metric_strip = (
        "<dl class='metric-strip' aria-label='Çalışma özeti'>"
        + "".join(f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>" for k, v in metrics)
        + "</dl>"
    )

    # Kişisel öğrenme durumu düğmeleri (Okudum / Tekrar et)
    prog_html = ""
    if progress and run_id:
        cur_d = progress.get("durum") or ""
        p_csrf = progress.get("csrf") or ""
        p_ret = progress.get("return_to") or "/"
        p_rev = int(progress.get("rev") or 0)
        ok_next = "" if cur_d == "okudum" else "okudum"
        tk_next = "" if cur_d == "tekrar" else "tekrar"
        ok_lbl = "✓ Okundu" if cur_d == "okudum" else "Okudum olarak işaretle"
        tk_lbl = "↻ Tekrar listesinde" if cur_d == "tekrar" else "Tekrar listesine al"
        prog_html = (
            "<div class='progress-toggles' aria-label='Öğrenme durumu'>"
            f"<form method='post' action='/durum/{run_id}'>{p_csrf}"
            f"<input type='hidden' name='rev' value='{p_rev}'>"
            f"<input type='hidden' name='geri' value='{html.escape(p_ret)}'>"
            f"<input type='hidden' name='durum' value='{ok_next}'>"
            f"<button class='btn btn-sm{' active-ok' if cur_d == 'okudum' else ''}' type='submit'>{ok_lbl}</button></form>"
            f"<form method='post' action='/durum/{run_id}'>{p_csrf}"
            f"<input type='hidden' name='rev' value='{p_rev}'>"
            f"<input type='hidden' name='geri' value='{html.escape(p_ret)}'>"
            f"<input type='hidden' name='durum' value='{tk_next}'>"
            f"<button class='btn btn-sm{' active-warn' if cur_d == 'tekrar' else ''}' type='submit'>{tk_lbl}</button></form>"
            "</div>"
        )

    title_html = f"<h2 class='studio-title'>{html.escape(parsed['title'])}</h2>" if parsed["title"] else ""
    left_col = (
        f"<div class='studio-main'>{report_meta_html}{title_html}{metric_strip}{prog_html}{actions_html}{jump_bar}"
        f"{terms_html}<article class='doc studio-apa' aria-label='APA 7 literatür sentezi'>{apa_html}</article>"
        f"{plain_html}{cards_html}{concept_html}{quiz_html}{feynman_html}</div>"
    )
    return f"<div class='studio-grid'>{left_col}{bib_panel}</div>"
