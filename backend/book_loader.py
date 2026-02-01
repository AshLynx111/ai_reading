from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from .domain import Book, Chapter
from .text_utils import normalize_text


# 目录解析规则：匹配以“第”开头，中间是数字或中文数字，以“章”或“节”结尾的行
# 支持：第1章、第一章、第 1 章、第十二节 等
_CHAPTER_TITLE_RE = re.compile(r"^\s*第\s*([0-9一二三四五六七八九十百千]+)\s*[章节][ 　]*([^\n\r]*)$")


def _parse_title_author(lines: List[str]) -> Tuple[str, str, int]:
    non_empty = [(i, ln.strip()) for i, ln in enumerate(lines) if ln.strip()]
    if not non_empty:
        return "未命名书籍", "未知作者", 0

    first_i, title = non_empty[0]
    title = title.strip("《》").strip()

    author = "未知作者"
    start_idx = first_i + 1
    if len(non_empty) >= 2:
        second_i, second = non_empty[1]
        start_idx = second_i + 1
        if "作者" in second:
            author = second.split("：")[-1].split(":")[-1].strip() or second.strip()
        else:
            author = second.strip()

    return title or "未命名书籍", author or "未知作者", start_idx


def load_book_from_txt(path: str | Path) -> Book:
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    text = normalize_text(raw)
    lines = text.split("\n")

    title, author, body_start = _parse_title_author(lines)
    body_lines = lines[body_start:]

    chapter_starts: List[Tuple[int, str]] = []
    for idx, ln in enumerate(body_lines):
        m = _CHAPTER_TITLE_RE.match(ln.strip())
        if m:
            chapter_title = ("第" + m.group(1) + "章 " + (m.group(2) or "").strip()).strip()
            chapter_starts.append((idx, chapter_title))

    chapters: List[Chapter] = []

    def collect_content(start_line: int, end_line: int) -> str:
        content = "\n".join(body_lines[start_line:end_line]).strip()
        return normalize_text(content)

    if chapter_starts:
        preface = collect_content(0, chapter_starts[0][0]).strip()
        if preface:
            preface_title = "前言"
            preface_lines = [ln.strip() for ln in preface.split("\n") if ln.strip()]
            if preface_lines and len(preface_lines[0]) <= 20:
                preface_title = preface_lines[0]
                preface = "\n".join(preface_lines[1:]).strip() or preface
            chapters.append(Chapter(id=0, title=preface_title, content=preface))

        for i, (start_idx, ch_title) in enumerate(chapter_starts):
            content_start = start_idx + 1
            content_end = chapter_starts[i + 1][0] if i + 1 < len(chapter_starts) else len(body_lines)
            content = collect_content(content_start, content_end)
            chapters.append(Chapter(id=i + 1, title=ch_title, content=content))
    else:
        content = normalize_text("\n".join(body_lines))
        chapters.append(Chapter(id=1, title="正文", content=content))

    return Book(title=title, author=author, chapters=chapters)
