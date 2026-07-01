from __future__ import annotations

from datetime import date, datetime
from contextlib import closing
from pathlib import Path
import random
import sqlite3
from typing import Any

from app.core.parser import ParsedSongCi


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self) -> None:
        with closing(self.connect()) as conn, conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS poets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    dynasty TEXT NOT NULL,
                    bio TEXT NOT NULL DEFAULT '',
                    UNIQUE(name, dynasty)
                );

                CREATE TABLE IF NOT EXISTS poems (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author_id INTEGER NOT NULL REFERENCES poets(id) ON DELETE CASCADE,
                    dynasty TEXT NOT NULL,
                    content TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    translation TEXT NOT NULL DEFAULT '',
                    UNIQUE(title, author_id, content)
                );

                CREATE TABLE IF NOT EXISTS user_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    poem_id INTEGER NOT NULL UNIQUE REFERENCES poems(id) ON DELETE CASCADE,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE
                );

                CREATE TABLE IF NOT EXISTS poem_tags (
                    poem_id INTEGER NOT NULL REFERENCES poems(id) ON DELETE CASCADE,
                    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
                    PRIMARY KEY (poem_id, tag_id)
                );

                CREATE TABLE IF NOT EXISTS favorites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    poem_id INTEGER NOT NULL UNIQUE REFERENCES poems(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS poems_fts USING fts5(
                    title,
                    content,
                    content='poems',
                    content_rowid='id'
                );
                """
            )

    def import_parsed(self, parsed: ParsedSongCi) -> None:
        with closing(self.connect()) as conn, conn:
            self._import_parsed(conn, parsed)

    def replace_parsed(self, parsed: ParsedSongCi) -> None:
        with closing(self.connect()) as conn, conn:
            conn.execute("DELETE FROM poem_tags")
            conn.execute("DELETE FROM tags")
            conn.execute("DELETE FROM favorites")
            conn.execute("DELETE FROM user_notes")
            conn.execute("DELETE FROM poems")
            conn.execute("DELETE FROM poets")
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('poets', 'poems', 'user_notes', 'tags', 'favorites')")
            self._import_parsed(conn, parsed)

    def get_metadata(self, key: str) -> str | None:
        with closing(self.connect()) as conn, conn:
            row = conn.execute("SELECT value FROM metadata WHERE key = ?", (key,)).fetchone()
            return str(row["value"]) if row else None

    def set_metadata(self, key: str, value: str) -> None:
        with closing(self.connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO metadata(key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value
                """,
                (key, value),
            )

    def _import_parsed(self, conn: sqlite3.Connection, parsed: ParsedSongCi) -> None:
            poet_ids: dict[tuple[str, str], int] = {}
            for poet in parsed.poets:
                conn.execute(
                    """
                    INSERT INTO poets(name, dynasty, bio)
                    VALUES (?, ?, ?)
                    ON CONFLICT(name, dynasty) DO UPDATE SET bio=excluded.bio
                    """,
                    (poet.name, poet.dynasty, poet.bio),
                )
                poet_ids[(poet.name, poet.dynasty)] = self._get_poet_id(conn, poet.name, poet.dynasty)

            for poem in parsed.poems:
                poet_id = poet_ids.get((poem.author_name, poem.dynasty))
                if poet_id is None:
                    conn.execute(
                        "INSERT OR IGNORE INTO poets(name, dynasty, bio) VALUES (?, ?, '')",
                        (poem.author_name, poem.dynasty),
                    )
                    poet_id = self._get_poet_id(conn, poem.author_name, poem.dynasty)
                conn.execute(
                    """
                    INSERT INTO poems(title, author_id, dynasty, content, notes, translation)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(title, author_id, content) DO UPDATE SET
                        notes=excluded.notes,
                        translation=excluded.translation
                    """,
                    (poem.title, poet_id, poem.dynasty, poem.content, poem.notes, poem.translation),
                )
            conn.execute("INSERT INTO poems_fts(poems_fts) VALUES('rebuild')")

    def list_poets(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn, conn:
            return self._rows(
                conn.execute("SELECT id, name, dynasty, bio FROM poets ORDER BY dynasty, id")
            )

    def get_poet(self, poet_id: int) -> dict[str, Any] | None:
        with closing(self.connect()) as conn, conn:
            row = conn.execute(
                "SELECT id, name, dynasty, bio FROM poets WHERE id = ?",
                (poet_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_poems(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn, conn:
            return self._rows(
                conn.execute(
                    """
                    SELECT poems.id, poems.title, poems.dynasty, poems.content,
                           poets.name AS author_name
                    FROM poems
                    JOIN poets ON poets.id = poems.author_id
                    ORDER BY poems.id
                    """
                )
            )

    def list_poems_by_poet(self, poet_id: int) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn, conn:
            return self._rows(
                conn.execute(
                    """
                    SELECT poems.id, poems.title, poems.dynasty, poems.content,
                           poets.name AS author_name
                    FROM poems
                    JOIN poets ON poets.id = poems.author_id
                    WHERE poets.id = ?
                    ORDER BY poems.id
                    """,
                    (poet_id,),
                )
            )

    def get_poem(self, poem_id: int) -> dict[str, Any] | None:
        with closing(self.connect()) as conn, conn:
            row = conn.execute(
                """
                SELECT poems.id, poems.title, poems.dynasty, poems.content, poems.notes,
                       poems.translation, poets.name AS author_name,
                       EXISTS(SELECT 1 FROM favorites WHERE poem_id = poems.id) AS is_favorite
                FROM poems
                JOIN poets ON poets.id = poems.author_id
                WHERE poems.id = ?
                """,
                (poem_id,),
            ).fetchone()
            return dict(row) if row else None

    def set_favorite(self, poem_id: int, enabled: bool) -> None:
        with closing(self.connect()) as conn, conn:
            if enabled:
                conn.execute("INSERT OR IGNORE INTO favorites(poem_id) VALUES (?)", (poem_id,))
            else:
                conn.execute("DELETE FROM favorites WHERE poem_id = ?", (poem_id,))

    def list_favorites(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn, conn:
            return self._rows(
                conn.execute(
                    """
                    SELECT poems.id, poems.title, poems.dynasty, poems.content,
                           poets.name AS author_name
                    FROM favorites
                    JOIN poems ON poems.id = favorites.poem_id
                    JOIN poets ON poets.id = poems.author_id
                    ORDER BY favorites.id DESC
                    """
                )
            )

    def add_tag(self, poem_id: int, name: str) -> None:
        tag_name = self._normalize_tag_name(name)
        if not tag_name:
            return
        with closing(self.connect()) as conn, conn:
            conn.execute("INSERT OR IGNORE INTO tags(name) VALUES (?)", (tag_name,))
            tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (tag_name,)).fetchone()["id"]
            conn.execute(
                "INSERT OR IGNORE INTO poem_tags(poem_id, tag_id) VALUES (?, ?)",
                (poem_id, tag_id),
            )

    def remove_tag(self, poem_id: int, name: str) -> None:
        tag_name = self._normalize_tag_name(name)
        with closing(self.connect()) as conn, conn:
            conn.execute(
                """
                DELETE FROM poem_tags
                WHERE poem_id = ?
                  AND tag_id = (SELECT id FROM tags WHERE name = ?)
                """,
                (poem_id, tag_name),
            )

    def list_tags_for_poem(self, poem_id: int) -> list[str]:
        with closing(self.connect()) as conn, conn:
            rows = conn.execute(
                """
                SELECT tags.name
                FROM poem_tags
                JOIN tags ON tags.id = poem_tags.tag_id
                WHERE poem_tags.poem_id = ?
                ORDER BY tags.name
                """,
                (poem_id,),
            )
            return [row["name"] for row in rows]

    def list_poems_by_tag(self, name: str) -> list[dict[str, Any]]:
        tag_name = self._normalize_tag_name(name)
        if not tag_name:
            return []
        with closing(self.connect()) as conn, conn:
            return self._rows(
                conn.execute(
                    """
                    SELECT poems.id, poems.title, poems.dynasty, poems.content,
                           poets.name AS author_name
                    FROM poem_tags
                    JOIN tags ON tags.id = poem_tags.tag_id
                    JOIN poems ON poems.id = poem_tags.poem_id
                    JOIN poets ON poets.id = poems.author_id
                    WHERE tags.name = ?
                    ORDER BY poems.id
                    """,
                    (tag_name,),
                )
            )

    def save_note(self, poem_id: int, content: str) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with closing(self.connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO user_notes(poem_id, content, created_at)
                VALUES (?, ?, ?)
                ON CONFLICT(poem_id) DO UPDATE SET
                    content=excluded.content,
                    created_at=excluded.created_at
                """,
                (poem_id, content, now),
            )

    def get_note(self, poem_id: int) -> dict[str, Any] | None:
        with closing(self.connect()) as conn, conn:
            row = conn.execute(
                "SELECT id, poem_id, content, created_at FROM user_notes WHERE poem_id = ?",
                (poem_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_daily_recommendation(self, today: date | None = None) -> dict[str, Any] | None:
        today = today or date.today()
        poems = self.list_poems()
        if not poems:
            return None
        index = today.toordinal() % len(poems)
        return self.get_poem(poems[index]["id"])

    def get_random_recommendation(self, exclude_id: int | None = None) -> dict[str, Any] | None:
        poems = self.list_poems()
        if exclude_id is not None and len(poems) > 1:
            poems = [poem for poem in poems if int(poem["id"]) != exclude_id]
        if not poems:
            return None
        return self.get_poem(int(random.choice(poems)["id"]))

    def search(self, query: str) -> list[dict[str, Any]]:
        term = query.strip()
        if not term:
            return []
        with closing(self.connect()) as conn, conn:
            rows = self._rows(conn.execute(
                """
                SELECT poems.id, poems.title, poems.dynasty, poems.content,
                       poets.name AS author_name
                FROM poems_fts
                JOIN poems ON poems_fts.rowid = poems.id
                JOIN poets ON poets.id = poems.author_id
                WHERE poems_fts MATCH ?
                ORDER BY rank
                LIMIT 100
                """,
                (self._fts_query(term),),
            ))
            seen_ids = {row["id"] for row in rows}
            like_term = f"%{term}%"
            like_rows = self._rows(conn.execute(
                """
                SELECT poems.id, poems.title, poems.dynasty, poems.content,
                       poets.name AS author_name
                FROM poems
                JOIN poets ON poets.id = poems.author_id
                WHERE poets.name LIKE ?
                   OR poems.title LIKE ?
                   OR poems.content LIKE ?
                ORDER BY poems.id
                LIMIT 100
                """,
                (like_term, like_term, like_term),
            ))
            for row in like_rows:
                if row["id"] not in seen_ids:
                    rows.append(row)
                    seen_ids.add(row["id"])
            return rows[:100]

    def list_tags(self) -> list[str]:
        with closing(self.connect()) as conn, conn:
            rows = conn.execute(
                """
                SELECT DISTINCT tags.name
                FROM tags
                JOIN poem_tags ON poem_tags.tag_id = tags.id
                ORDER BY tags.name
                """
            )
            return [str(row["name"]) for row in rows]

    @staticmethod
    def _normalize_tag_name(name: str) -> str:
        return name.strip().lstrip("#").strip()

    @staticmethod
    def _fts_query(term: str) -> str:
        parts = [part for part in term.replace('"', " ").split() if part]
        if not parts:
            return ""
        return " OR ".join(f'"{part}"' for part in parts)

    @staticmethod
    def _get_poet_id(conn: sqlite3.Connection, name: str, dynasty: str) -> int:
        row = conn.execute(
            "SELECT id FROM poets WHERE name = ? AND dynasty = ?",
            (name, dynasty),
        ).fetchone()
        return int(row["id"])

    @staticmethod
    def _rows(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
        return [dict(row) for row in cursor.fetchall()]
