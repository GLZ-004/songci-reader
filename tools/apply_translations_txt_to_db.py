from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
from typing import Mapping


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
TRANSLATION_PATH = ROOT / "翻译.txt"


@dataclass(frozen=True)
class TranslationRow:
    poem_id: int
    title: str
    author_name: str
    direct: str
    free: str

    @property
    def translation(self) -> str:
        return f"直译：{self.direct.strip()}\n\n意译：{self.free.strip()}"


def parse_translation_text(text: str) -> list[TranslationRow]:
    pattern = re.compile(
        r"^(\d+)\. (.+?) - (.+?)\n直译：(.*?)\n意译：(.*?)(?=\n\n\d+\. |\Z)",
        flags=re.MULTILINE | re.DOTALL,
    )
    rows: list[TranslationRow] = []
    for match in pattern.finditer(text.strip()):
        rows.append(
            TranslationRow(
                poem_id=int(match.group(1)),
                title=match.group(2).strip(),
                author_name=match.group(3).strip(),
                direct=match.group(4).strip(),
                free=match.group(5).strip(),
            )
        )
    return rows


def parse_translation_file(path: str | Path = TRANSLATION_PATH) -> list[TranslationRow]:
    return parse_translation_text(Path(path).read_text(encoding="utf-8"))


def db_poem_rows(db_path: str | Path = DB_PATH) -> list[dict[str, object]]:
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [
            dict(row)
            for row in conn.execute(
                """
                SELECT poems.id, poems.title, poets.name AS author_name
                FROM poems
                JOIN poets ON poets.id = poems.author_id
                ORDER BY poems.id
                """
            )
        ]


def normalize_title(title: str) -> str:
    normalized = title.strip()
    normalized = normalized.replace("（节选）", "")
    normalized = normalized.replace("扬花", "杨花")
    return normalized


def title_matches(translation_title: str, db_title: str) -> bool:
    if normalize_title(translation_title) == normalize_title(db_title):
        return True
    return db_title == "又" and translation_title.endswith("（又）")


def validate_order(rows: list[TranslationRow], db_rows: list[Mapping[str, object]]) -> None:
    if len(rows) != len(db_rows):
        raise ValueError(f"count mismatch: translations={len(rows)} db={len(db_rows)}")
    for index, (row, db_row) in enumerate(zip(rows, db_rows), start=1):
        db_id = int(db_row["id"])
        db_title = str(db_row["title"])
        db_author = str(db_row["author_name"])
        if row.poem_id != db_id:
            raise ValueError(f"id mismatch at position {index}: translations={row.poem_id} db={db_id}")
        if row.author_name != db_author:
            raise ValueError(
                f"author mismatch at id {row.poem_id}: translations={row.author_name} db={db_author}"
            )
        if not title_matches(row.title, db_title):
            raise ValueError(
                f"title mismatch at id {row.poem_id}: translations={row.title} db={db_title}"
            )


def apply_translations(db_path: str | Path, rows: list[TranslationRow]) -> None:
    with closing(sqlite3.connect(db_path)) as conn, conn:
        for row in rows:
            conn.execute(
                "UPDATE poems SET translation = ? WHERE id = ?",
                (row.translation, row.poem_id),
            )
        conn.execute(
            """
            INSERT INTO metadata(key, value)
            VALUES ('translation_applied_until', ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """,
            (str(rows[-1].poem_id) if rows else "0",),
        )


def main() -> int:
    rows = parse_translation_file()
    database_rows = db_poem_rows()
    validate_order(rows, database_rows)
    apply_translations(DB_PATH, rows)
    print(f"translations={len(rows)}")
    print(f"metadata translation_applied_until={rows[-1].poem_id if rows else 0}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
