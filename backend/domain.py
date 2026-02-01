from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class Chapter:
    id: int
    title: str
    content: str


@dataclass(frozen=True)
class Book:
    title: str
    author: str
    chapters: List[Chapter]


@dataclass(frozen=True)
class Block:
    id: str
    chapter_id: int
    text: str
    embedding: Optional[List[float]] = None
