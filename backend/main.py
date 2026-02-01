from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .app_state import AppState
from .llm_client import call_llm
from .schemas import (
    BookSummaryResponse,
    ChatRequest,
    ChatResponse,
    ChapterDetail,
    ChapterListItem,
    Citation,
    QuizResponse,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

app = FastAPI(title="微信读书 AI 书伴 Demo", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

state: Optional[AppState] = None


@app.on_event("startup")
async def _startup() -> None:
    global state
    state = AppState.load_from_disk(PROJECT_ROOT)


def _require_state() -> AppState:
    if state is None:
        raise HTTPException(status_code=503, detail="服务尚未就绪")
    return state


@app.get("/api/chapters", response_model=List[ChapterListItem])
async def list_chapters() -> List[ChapterListItem]:
    s = _require_state()
    await s.ensure_chapter_summaries()
    return [
        ChapterListItem(id=ch["id"], title=ch["title"], summary=s.chapter_summaries.get(ch["id"], ""))
        for ch in s.chapters
    ]


@app.get("/api/chapters/{chapter_id}", response_model=ChapterDetail)
async def get_chapter(chapter_id: int) -> ChapterDetail:
    s = _require_state()
    ch = next((c for c in s.chapters if c["id"] == chapter_id), None)
    if not ch:
        raise HTTPException(status_code=404, detail="章节不存在")
    await s.ensure_chapter_summaries()
    return ChapterDetail(
        id=ch["id"],
        title=ch["title"],
        content=ch["content"],
        summary=s.chapter_summaries.get(ch["id"], ""),
    )


@app.get("/api/book/summary", response_model=BookSummaryResponse)
async def get_book_summary() -> BookSummaryResponse:
    s = _require_state()
    summary = await s.get_book_summary()
    return BookSummaryResponse(title=s.book_title, author=s.book_author, summary=summary)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    s = _require_state()
    chapter_id = req.chapterId
    hits = s.store.search(req.question, top_k=8, chapter_id=chapter_id)
    if chapter_id is not None and len(hits) < 4:
        hits = s.store.search(req.question, top_k=8, chapter_id=None)

    citations: List[Citation] = []
    excerpts: List[str] = []
    for i, (b, score) in enumerate(hits[:6], start=1):
        text = b.text.strip()
        citations.append(Citation(chapterId=b.chapter_id, text=text))
        excerpts.append(f"[片段{i}]（chapterId={b.chapter_id}，score={score:.3f}）\n{text}")

    system_msg = (
        "你是一个资深的非虚构类书籍阅读助手。你的任务是基于提供的【原文片段】回答用户的问题。\n\n"
        "【输出格式要求（非常重要）】：\n"
        "1. 结构化输出：严禁输出大段未排版的文字。请多使用 **加粗** 强调核心关键词，使用 - 或 1. 列表来拆解复杂信息。\n"
        "2. 层次分明：段落要短小精悍。如果回答较长，请使用 ### 小标题 进行分段。\n"
        "3. 视觉高效：确保用户一眼就能扫视到关键结论和核心逻辑。\n\n"
        "【能力要求】：\n"
        "1. 逻辑严密：整合多个片段的信息，给出有深度的总结和分析。\n"
        "2. 诚实守信：如果原文片段中确实没有相关信息，请明确告知用户。\n"
        "3. 引用规范：在回答中自然地引用片段内容。\n"
        "4. 语气亲和：以一种引导阅读、共同探讨的语气进行中文回答。"
    )

    history_messages: List[Dict[str, Any]] = []
    for h in req.history[-8:]:
        history_messages.append({"role": h.role, "content": h.content})

    user_msg = (
        "【待参考的原文片段】\n"
        + "\n\n".join(excerpts)
        + "\n\n"
        + "【用户的问题】\n"
        + req.question.strip()
        + "\n\n"
        + "【回答指南】\n"
        + "请先进行深入思考（Reasoning），结合上述片段给出详尽且有洞见的回答。如果片段提到了具体的案例或方法论，请重点展开。"
    )

    messages = [{"role": "system", "content": system_msg}] + history_messages + [{"role": "user", "content": user_msg}]
    answer = (await call_llm(messages, temperature=0.6)).strip()
    return ChatResponse(answer=answer, citations=citations)


@app.get("/api/quiz", response_model=QuizResponse)
async def get_quiz(
    scope: str = Query(..., pattern="^(book|chapter)$"),
    chapterId: Optional[int] = None,
) -> QuizResponse:
    s = _require_state()
    if scope == "chapter" and chapterId is None:
        raise HTTPException(status_code=400, detail="scope=chapter 时必须提供 chapterId")
    quiz = await s.generate_quiz(scope=scope, chapter_id=chapterId)
    return QuizResponse(choiceQuestions=quiz.get("choiceQuestions") or [], openQuestions=quiz.get("openQuestions") or [])
