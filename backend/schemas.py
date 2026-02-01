from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ChapterListItem(BaseModel):
    id: int
    title: str
    summary: str = ""


class ChapterDetail(BaseModel):
    id: int
    title: str
    content: str
    summary: str = ""


class BookSummaryResponse(BaseModel):
    title: str
    author: str
    summary: str


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str
    history: List[ChatHistoryItem] = Field(default_factory=list)
    chapterId: Optional[int] = None


class Citation(BaseModel):
    chapterId: int
    text: str


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]


class QuizResponse(BaseModel):
    choiceQuestions: List[Dict[str, Any]]
    openQuestions: List[Dict[str, Any]]
