from __future__ import annotations

import re
from typing import Iterable, List


_SENTENCE_SEP = re.compile(r"(?<=[。！？!?])\s+")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    return "\n".join(lines).strip()


def chunk_text(text: str, max_chars: int = 520, overlap_chars: int = 80) -> List[str]:
    text = normalize_text(text)
    if not text:
        return []

    sentences = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        sentences.extend([s.strip() for s in _SENTENCE_SEP.split(para) if s.strip()])

    chunks: List[str] = []
    buf = ""
    for s in sentences:
        if not buf:
            buf = s
            continue
        if len(buf) + 1 + len(s) <= max_chars:
            buf = buf + " " + s
        else:
            chunks.append(buf)
            if overlap_chars > 0:
                tail = buf[-overlap_chars:]
                buf = (tail + " " + s).strip()
            else:
                buf = s

    if buf:
        chunks.append(buf)

    return [c.strip() for c in chunks if c.strip()]


def first_non_empty(lines: Iterable[str]) -> str:
    for ln in lines:
        s = ln.strip()
        if s:
            return s
    return ""
