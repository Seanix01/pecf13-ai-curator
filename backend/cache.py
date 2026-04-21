"""In-memory LRU response cache (из PEcf09).

Ключ = (student_level, SHA-256 от нормализованного query). Уровни считаются
разными ключами — ответ для beginner и advanced отличается.
"""
from __future__ import annotations

import hashlib
from collections import OrderedDict
from typing import Optional


class ResponseCache:
    def __init__(self, max_size: int = 512) -> None:
        self.max_size = max_size
        self._cache: OrderedDict[str, str] = OrderedDict()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _key(query: str, level: str) -> str:
        norm = " ".join(query.lower().split())
        return hashlib.sha256(f"{level}::{norm}".encode("utf-8")).hexdigest()

    def get(self, query: str, level: str) -> Optional[str]:
        k = self._key(query, level)
        if k in self._cache:
            self._cache.move_to_end(k)
            self.hits += 1
            return self._cache[k]
        self.misses += 1
        return None

    def set(self, query: str, level: str, response: str) -> None:
        k = self._key(query, level)
        self._cache[k] = response
        self._cache.move_to_end(k)
        if len(self._cache) > self.max_size:
            self._cache.popitem(last=False)

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {
            "size": len(self._cache),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round(self.hits / total * 100, 1) if total else 0.0,
        }
