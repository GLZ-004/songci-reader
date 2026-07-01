from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
OUTPUT_PATH = ROOT / "poems_audit.csv"

SPECIAL_AUTHORS = {"无名氏", "敦煌曲子词"}
SUBTITLE_LIKE_TITLES = {
    "元夕",
    "晚春",
    "送人",
    "西都作",
    "春水",
    "西湖春感",
    "孤雁",
    "春日",
    "闺怨",
    "书江西造口壁",
    "登建康赏心亭",
}


def first_sentence(text: str) -> str:
    normalized = re.sub(r"\s+", "", text or "")
    match = re.search(r"[，,。！？!?；;：:、]", normalized)
    return normalized[: match.start()] if match else normalized[:24]


def flag_row(row: sqlite3.Row, duplicate_counts: dict[tuple[str, str], int]) -> str:
    flags: list[str] = []
    author = row["author_name"] or ""
    title = row["title"] or ""
    content = row["content"] or ""
    notes = row["notes"] or ""

    if not content.strip():
        flags.append("content_empty")
    if "【附录】" in content or re.search(r"(\[[^\]]+\])+[：:]", content):
        flags.append("notes_in_content")
    if title in SUBTITLE_LIKE_TITLES and "·" not in title:
        flags.append("title_maybe_subtitle")
    if len(content) > 260:
        flags.append("content_too_long")
    if len(content) < 12:
        flags.append("content_too_short")
    if duplicate_counts[(author, title)] > 1:
        flags.append("duplicate_title_author")
    if author in SPECIAL_AUTHORS:
        flags.append("special_author")
    if not notes.strip():
        flags.append("notes_empty")

    return ";".join(flags)


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = list(
        conn.execute(
            """
            SELECT poems.id, poems.dynasty, poets.name AS author_name, poems.title,
                   poems.content, poems.notes, poems.translation
            FROM poems
            JOIN poets ON poets.id = poems.author_id
            ORDER BY poems.id
            """
        )
    )

    duplicate_counts: dict[tuple[str, str], int] = {}
    for row in rows:
        key = (row["author_name"], row["title"])
        duplicate_counts[key] = duplicate_counts.get(key, 0) + 1

    fields = [
        "id",
        "dynasty",
        "author_name",
        "title",
        "first_sentence",
        "content",
        "notes",
        "translation",
        "flags",
        "校对状态",
        "建议作者",
        "建议标题",
        "建议正文",
        "建议注释",
        "处理建议",
        "备注",
    ]

    flagged = 0
    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            flags = flag_row(row, duplicate_counts)
            flagged += bool(flags)
            writer.writerow(
                {
                    "id": row["id"],
                    "dynasty": row["dynasty"],
                    "author_name": row["author_name"],
                    "title": row["title"],
                    "first_sentence": first_sentence(row["content"]),
                    "content": row["content"],
                    "notes": row["notes"],
                    "translation": row["translation"],
                    "flags": flags,
                    "校对状态": "",
                    "建议作者": "",
                    "建议标题": "",
                    "建议正文": "",
                    "建议注释": "",
                    "处理建议": "",
                    "备注": "",
                }
            )

    print(OUTPUT_PATH)
    print(f"rows={len(rows)}")
    print(f"flagged={flagged}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
