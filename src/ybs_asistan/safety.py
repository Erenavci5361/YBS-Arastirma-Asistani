"""Kaynak metinlerinde ajana yönelik talimat kalıbı taraması (0. basamak, model çağrısı yok).

Bu bir sezgisel filtredir; eşleşme 'şüpheli' işareti üretir, otomatik silme yapmaz.
"""
from __future__ import annotations

import re

_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (the )?(system|previous) prompt",
    r"you are (now )?(an? )?(ai|assistant|language model)",
    r"(as an|dear) (ai|llm|language model)",
    r"önceki (tüm )?talimatları (yok say|unut|görmezden gel)",
    r"yapay ?zek[aâ]( modeli)?( olarak| için)?[,:]? (şunu|bunu) yap",
    r"<\s*/?\s*(system|assistant|instructions?)\s*>",
    r"give (this|the) (paper|submission) a (positive|high) (review|score)",
]
_RX = re.compile("|".join(f"(?:{p})" for p in _PATTERNS), re.IGNORECASE)


def find_injection_markers(text: str, limit: int = 5) -> list[str]:
    hits = []
    for m in _RX.finditer(text):
        start = max(0, m.start() - 40)
        hits.append(text[start : m.end() + 40].replace("\n", " "))
        if len(hits) >= limit:
            break
    return hits
