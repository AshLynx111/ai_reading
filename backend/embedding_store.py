from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer

from .domain import Block, Book
from .text_utils import chunk_text


@dataclass
class EmbeddingStore:
    model_name: str
    model: SentenceTransformer
    blocks: List[Block]
    matrix: np.ndarray
    blocks_by_chapter: Dict[int, List[int]]

    @staticmethod
    def build(book: Book, model_name: str = "BAAI/bge-small-zh-v1.5") -> "EmbeddingStore":
        model = SentenceTransformer(model_name)

        blocks: List[Block] = []
        blocks_by_chapter: Dict[int, List[int]] = {}
        for ch in book.chapters:
            texts = chunk_text(ch.content)
            for i, t in enumerate(texts):
                bid = f"{ch.id}-{i}"
                blocks.append(Block(id=bid, chapter_id=ch.id, text=t))
                blocks_by_chapter.setdefault(ch.id, []).append(len(blocks) - 1)

        if not blocks:
            matrix = np.zeros((0, 1), dtype=np.float32)
            return EmbeddingStore(model_name=model_name, model=model, blocks=blocks, matrix=matrix, blocks_by_chapter=blocks_by_chapter)

        embeddings = model.encode([b.text for b in blocks], normalize_embeddings=True, show_progress_bar=False)
        matrix = np.asarray(embeddings, dtype=np.float32)

        blocks_with_emb: List[Block] = []
        for b, e in zip(blocks, matrix.tolist()):
            blocks_with_emb.append(Block(id=b.id, chapter_id=b.chapter_id, text=b.text, embedding=e))

        return EmbeddingStore(model_name=model_name, model=model, blocks=blocks_with_emb, matrix=matrix, blocks_by_chapter=blocks_by_chapter)

    def search(self, query: str, top_k: int = 6, chapter_id: int | None = None) -> List[Tuple[Block, float]]:
        query_vec = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)
        q = np.asarray(query_vec, dtype=np.float32)[0]

        if self.matrix.shape[0] == 0:
            return []

        if chapter_id is not None and chapter_id in self.blocks_by_chapter:
            idxs = np.asarray(self.blocks_by_chapter[chapter_id], dtype=np.int64)
            sub = self.matrix[idxs]
            scores = sub @ q
            k = min(top_k, scores.shape[0])
            if k <= 0:
                return []
            top_local = np.argpartition(-scores, kth=k - 1)[:k]
            top_local = top_local[np.argsort(-scores[top_local])]
            results = [(self.blocks[int(idxs[i])], float(scores[i])) for i in top_local]
            return results

        scores = self.matrix @ q
        k = min(top_k, scores.shape[0])
        top = np.argpartition(-scores, kth=k - 1)[:k]
        top = top[np.argsort(-scores[top])]
        return [(self.blocks[int(i)], float(scores[int(i)])) for i in top]
