"""RAG over course materials: лекции (md с frontmatter) + FAQ (json).

Индекс FAISS с метаданными: module, lesson_id, title, level, type.
Поддерживает фильтры при поиске — например, «только PEcf-трек» или
«только уроки для advanced».
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable

import faiss
import frontmatter  # type: ignore
import numpy as np


def load_lectures(lectures_dir: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for path in sorted(lectures_dir.glob("*.md")):
        post = frontmatter.load(path)
        meta = dict(post.metadata)
        content = post.content.strip()
        # разбиваем длинные лекции на чанки по 1500 символов
        chunks = _chunk(content, chunk_size=1500, overlap=150)
        for idx, chunk in enumerate(chunks):
            items.append(
                {
                    "lesson_id": meta.get("lesson_id", path.stem),
                    "module": meta.get("module", "unknown"),
                    "title": meta.get("title", ""),
                    "level": meta.get("level", "intermediate"),
                    "type": meta.get("type", "lecture"),
                    "chunk_idx": idx,
                    "text": chunk,
                }
            )
    return items


def load_faq(faq_path: Path) -> list[dict[str, Any]]:
    with open(faq_path, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for qa in data:
        out.append(
            {
                "lesson_id": "FAQ",
                "module": qa.get("module", "general"),
                "title": qa["question"][:80],
                "level": qa.get("level", "beginner"),
                "type": "faq",
                "chunk_idx": 0,
                "text": f"Q: {qa['question']}\nA: {qa['answer']}",
            }
        )
    return out


def _chunk(text: str, chunk_size: int = 1500, overlap: int = 150) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    out: list[str] = []
    # режем по абзацам, чтобы не рвать слова/предложения
    paragraphs = re.split(r"\n\n+", text)
    buf = ""
    for p in paragraphs:
        if len(buf) + len(p) + 2 <= chunk_size:
            buf = (buf + "\n\n" + p) if buf else p
        else:
            if buf:
                out.append(buf)
            if len(p) > chunk_size:
                for i in range(0, len(p), chunk_size - overlap):
                    out.append(p[i : i + chunk_size])
                buf = ""
            else:
                buf = p
    if buf:
        out.append(buf)
    return out


def search(
    index: faiss.IndexFlatL2,
    metadata: np.ndarray,
    query_vec: np.ndarray,
    *,
    k: int = 5,
    module_filter: str | None = None,
    level_filter: str | None = None,
) -> list[dict[str, Any]]:
    """Ищет top-K с опциональными фильтрами по metadata.

    Реализация: берём больше кандидатов из FAISS, потом фильтруем в Python.
    Для 30-200 документов это быстрее, чем строить отдельный индекс на каждый срез.
    """
    pool = min(k * 4 if (module_filter or level_filter) else k, len(metadata))
    distances, idxs = index.search(query_vec, pool)

    results: list[dict[str, Any]] = []
    for i, dist in zip(idxs[0], distances[0]):
        if not (0 <= i < len(metadata)):
            continue
        item = dict(metadata[i])
        if module_filter and module_filter.lower() not in item.get("module", "").lower():
            continue
        if level_filter and item.get("level") != level_filter:
            continue
        item["distance"] = float(dist)
        results.append(item)
        if len(results) >= k:
            break
    return results


def load_index(index_path: Path, meta_path: Path) -> tuple[faiss.IndexFlatL2, np.ndarray]:
    if not index_path.exists() or not meta_path.exists():
        raise RuntimeError(
            f"FAISS index not found. Run `python -m backend.build_index` first."
        )
    return faiss.read_index(str(index_path)), np.load(meta_path, allow_pickle=True)
