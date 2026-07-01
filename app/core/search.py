from __future__ import annotations

from typing import Any

from app.core.db import Database


def search_poems(db: Database, query: str) -> list[dict[str, Any]]:
    if not query.strip():
        return []
    return db.search(query)
