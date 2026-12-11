"""Güvenli Markdown -> HTML (yalnız standart kütüphane). Kaynak metin güvenilmez kabul edilir: her şey kaçışlanır,
ham HTML/betik çalıştırılmaz, bağlantılar yalnız http(s) ve sayfa içi (#) olabilir."""
from __future__ import annotations

import html
import re

_SLUG_TR = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")


def slugify(text: str, used: set[str]) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.translate(_SLUG_TR).lower()).strip("-") or "bolum"
    base, n = s, 2
    while s in used:
        s, n = f"{base}-{n}", n + 1
    used.add(s)
    return s


def _inline(text: str) -> str:
    """Satır içi: önce tümü kaçışlanır; yalnız **kalın**, *italik*, `kod`, [metin](http/#) ve çıplak http(s) bağlantıları."""
    keep: list[str] = []

    def hold(s: str) -> str:
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"
    t = html.escape(text, quote=True)
    t = re.sub(r"`([^`]+)`", lambda m: hold(f"<code>{m.group(1)}</code>"), t)
    t = re.sub(r"\[([^\]]+)\]\(((?:https?://|#)[^)\s]+)\)",
               lambda m: hold(f"<a href='{m.group(2)}'" + ("" if m.group(2).startswith("#") else " rel='noopener noreferrer'")
                              + f">{m.group(1)}</a>"), t)
    t = re.sub(r"(?<![\w/=])(https?://[^\s<>\x00]+?)([.,;:)]?)(?=\s|$|<)",
               lambda m: hold(f"<a href='{m.group(1)}' rel='noopener noreferrer'>{m.group(1)}</a>") + m.group(2), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)([^*]+?)\*(?![\w*])", r"<em>\1</em>", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], t)


def render_markdown(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    """(html, içindekiler). Başlık, paragraf, iç içe liste, alıntı, tablo, kod bloğu. Ham HTML kaçışlanır."""
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used: set[str] = set()
    para: list[str] = []
    table: list[str] = []
    quote_buf: list[str] = []
    lists: list[tuple[int, str]] = []
    state = {"refs": False}

    def close_lists(to: int = -1):
        while lists and lists[-1][0] > to:
            out.append(f"</li></{lists.pop()[1]}>")

    def flush_para():
        if para:
            cls = " class='ref'" if state["refs"] else ""
            out.append(f"<p{cls}>{_inline(' '.join(para))}</p>")
            para.clear()

    def flush_table():
        if table:
            rows = [r for r in table if not re.fullmatch(r"\|?[\s:|-]+\|?", r)]
            if rows:
                cells = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
                head, *body = cells
                out.append("<div class='table-wrap' role='region' tabindex='0' aria-label='Tablo (yatay kaydırılabilir)'><table><thead><tr>" + "".join(f"<th scope='col'>{_inline(c)}</th>" for c in head)
                           + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
                           + "</tbody></table></div>")
            table.clear()

    def flush_quote():
        if quote_buf:
            out.append(f"<blockquote><p>{_inline(' '.join(quote_buf))}</p></blockquote>")
            quote_buf.clear()

    def flush_all():
        flush_para(); flush_table(); flush_quote(); close_lists()

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush_all()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(lines[i + 1:j]))}</code></pre>")
            i = j + 1
            continue
        if line.startswith("|"):
            flush_para(); flush_quote(); close_lists()
            table.append(line)
            i += 1
            continue
        flush_table()
        m = re.match(r"(#{1,4})\s+(.*)", line)
        lm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", line)
        if m:
            flush_all()
            level, text = len(m.group(1)), m.group(2).strip()
            sid = slugify(text, used)
            state["refs"] = text.lower() in ("kaynakça", "kaynakca", "references")
            out.append(f"<h{level} id='{sid}'>{_inline(text)}</h{level}>")
            if level in (2, 3):
                toc.append((level, sid, text))
        elif line.startswith(">"):
            flush_para(); close_lists()
            quote_buf.append(line.lstrip(">").strip())
        elif lm:
            flush_para(); flush_quote()
            ind, tag = len(lm.group(1)), ("ol" if lm.group(2)[0].isdigit() else "ul")
            if lists and ind > lists[-1][0]:
                out.append(f"<{tag}><li>")
                lists.append((ind, tag))
            else:
                close_lists(ind)
                if lists and lists[-1][0] == ind and lists[-1][1] == tag:
                    out.append("</li><li>")
                else:
                    close_lists(ind - 1)
                    out.append(f"<{tag}><li>")
                    lists.append((ind, tag))
            out.append(_inline(lm.group(3)))
        elif line.strip() and lists and line.startswith(" "):
            out.append(" " + _inline(line.strip()))
        elif line.strip():
            flush_quote(); close_lists()
            para.append(line.strip())
        else:
            flush_para(); flush_quote()
            if not (i + 1 < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i + 1])):
                close_lists()
        i += 1
    flush_all()
    return "\n".join(out), toc


