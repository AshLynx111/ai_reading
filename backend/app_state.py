from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from .book_loader import load_book_from_txt
from .embedding_store import EmbeddingStore
from .fallbacks import simple_summary, simulated_quiz
from .llm_client import call_llm, llm_is_configured


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0 or end <= start:
        return None
    candidate = text[start : end + 1].strip()
    try:
        return json.loads(candidate)
    except Exception:
        candidate = re.sub(r",(\s*[}\]])", r"\1", candidate)
        try:
            return json.loads(candidate)
        except Exception:
            return None


def _book_full_text(chapters: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for ch in chapters:
        parts.append(ch["title"])
        parts.append(ch["content"])
    return "\n\n".join([p.strip() for p in parts if p and p.strip()])


@dataclass
class AppState:
    book_title: str
    book_author: str
    chapters: List[Dict[str, Any]]
    store: EmbeddingStore
    book_summary: Optional[str] = None
    chapter_summaries: Dict[int, str] = field(default_factory=dict)
    _summary_lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    @staticmethod
    def load_from_disk(project_root: Path) -> "AppState":
        load_dotenv(project_root / ".env")
        book = load_book_from_txt(project_root / "data" / "book.txt")
        store = EmbeddingStore.build(book)
        chapters = [{"id": ch.id, "title": ch.title, "content": ch.content} for ch in book.chapters]
        return AppState(book_title=book.title, book_author=book.author, chapters=chapters, store=store)

    async def ensure_chapter_summaries(self) -> None:
        missing = [ch for ch in self.chapters if ch["id"] not in self.chapter_summaries]
        if not missing:
            return
        async with self._summary_lock:
            missing = [ch for ch in self.chapters if ch["id"] not in self.chapter_summaries]
            for ch in missing:
                self.chapter_summaries[ch["id"]] = await self._generate_chapter_summary(ch["title"], ch["content"])

    async def get_book_summary(self) -> str:
        if self.book_summary:
            return self.book_summary
        async with self._summary_lock:
            if self.book_summary:
                return self.book_summary
            self.book_summary = await self._generate_book_summary()
            return self.book_summary

    async def _generate_chapter_summary(self, chapter_title: str, content: str) -> str:
        if not llm_is_configured():
            return simple_summary(content, target_chars=120)
        prompt = (
            "请为下面这本书的一个章节生成中文摘要，要求：\n"
            "- 50～150 字\n"
            "- 只基于给定章节内容，不要编造\n"
            "- 直接输出摘要正文，不要输出标题或多余格式\n\n"
            f"【章节标题】{chapter_title}\n"
            f"【章节内容】\n{content}"
        )
        text = (await call_llm([{"role": "user", "content": prompt}], temperature=0.3)).strip()
        if text.startswith("【调用失败") or not text:
            return simple_summary(content, target_chars=120)
        return text

    async def _generate_book_summary(self) -> str:
        full_text = _book_full_text(self.chapters)
        if not llm_is_configured():
            return simple_summary(full_text, target_chars=420)
        prompt = (
            "请为下面这本中文非虚构书生成中文摘要，要求：\n"
            "- 300～500 字\n"
            "- 概括全书的核心观点与结构\n"
            "- 只基于给定正文，不要编造\n"
            "- 直接输出摘要正文，不要输出标题或多余格式\n\n"
            f"【书名】{self.book_title}\n"
            f"【作者】{self.book_author}\n"
            f"【正文】\n{full_text}"
        )
        text = (await call_llm([{"role": "user", "content": prompt}], temperature=0.3)).strip()
        if text.startswith("【调用失败") or not text:
            return simple_summary(full_text, target_chars=420)
        return text

    async def generate_quiz(self, scope: str, chapter_id: Optional[int]) -> Dict[str, Any]:
        if not llm_is_configured():
            label = "整本书" if scope == "book" else f"第{chapter_id}章"
            return simulated_quiz(label)

        if scope == "book":
            source_text = _book_full_text(self.chapters)
            scope_label = "整本书"
        else:
            ch = next((c for c in self.chapters if c["id"] == int(chapter_id or -1)), None)
            source_text = (ch or {}).get("content") or ""
            scope_label = f"章节 {chapter_id}"

        prompt = (
            "你是出题助手，请基于给定文本生成测验题，并严格输出 JSON（不要包含任何解释文字）。\n"
            "JSON 结构必须是：\n"
            '{ "choiceQuestions": [ { "question": "...", "options": ["A","B","C","D"], "answer": "A|B|C|D", "explanation": "..." } ],'
            '  "openQuestions": [ { "question": "...", "answerPoints": ["...","..."] } ] }\n'
            "要求：\n"
            "- choiceQuestions：3～5 题，单选，每题 4 个选项\n"
            "- openQuestions：2～3 题，简答题给出 3～6 条要点\n"
            "- 题目必须覆盖文本核心信息，不要编造文本没有的具体事实\n"
            f"- 当前范围：{scope_label}\n\n"
            f"【文本】\n{source_text}"
        )

        raw = (await call_llm([{"role": "user", "content": prompt}], temperature=0.4)).strip()
        if raw.startswith("【调用失败") or not raw:
            return simulated_quiz(scope_label)
        obj = _extract_json_object(raw)
        if not isinstance(obj, dict) or "choiceQuestions" not in obj or "openQuestions" not in obj:
            return simulated_quiz(scope_label)
        return obj
