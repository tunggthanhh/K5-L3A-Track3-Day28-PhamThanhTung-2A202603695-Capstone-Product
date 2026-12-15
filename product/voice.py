"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số", "không"}   # từ đệm hay gặp: "à", "thì", "không"...
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    m = _WRITTEN.search(transcript)
    if m:
        out.update(order_id=f"DH-{m.group(2)}", confidence=0.95, evidence=m.group(0), ask_back=False)
        return out
    low = transcript.lower()
    if "quên" in low or "quên mất" in low or "..." in low:
        return out
    pos = low.find("đê hát")
    if pos >= 0:
        tokens = re.findall(r"[^\s,.!?]+", low[pos + len("đê hát"):])
        digits: list[str] = []
        used: list[str] = []
        for tok in tokens:
            if tok in FILLERS and tok != "không":                 # bỏ từ đệm
                used.append(tok)
                continue
            if tok in WORD2DIGIT:
                digits.append(WORD2DIGIT[tok])
                used.append(tok)
            else:
                break
            if len(digits) == 3:
                break
        if digits:
            span = transcript[pos:pos + len("đê hát ") + len(" ".join(used))]
            out.update(order_id="DH-" + "".join(digits), confidence=0.8, evidence=span, ask_back=False)
    return out
