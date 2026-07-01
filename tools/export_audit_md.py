from __future__ import annotations

import re
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
OUTPUT_PATH = ROOT / "poems_audit.md"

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

    return "; ".join(flags) if flags else "无"


def blockquote(text: str) -> str:
    if not text.strip():
        return "> 无"
    return "\n".join(f"> {line}" if line else ">" for line in text.splitlines())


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

    lines: list[str] = [
        "# 宋词数据库人工校对稿",
        "",
        "使用方法：直接在每首词的“校对建议”下填写修改意见。建议写清楚“作者/标题/正文/注释”哪一项需要改。",
        "",
        "示例：",
        "",
        "- 建议标题：青玉案·元夕",
        "- 建议正文：第 2 句应为……",
        "- 备注：注释混入正文",
        "",
        "---",
        "",
    ]

    current_dynasty = ""
    current_author = ""
    for row in rows:
        if row["dynasty"] != current_dynasty:
            current_dynasty = row["dynasty"]
            current_author = ""
            lines.extend([f"## {current_dynasty}", ""])

        if row["author_name"] != current_author:
            current_author = row["author_name"]
            lines.extend([f"### {current_author}", ""])

        flags = flag_row(row, duplicate_counts)
        lines.extend(
            [
                f"#### {row['id']}. {row['title']}",
                "",
                f"- ID：{row['id']}",
                f"- 朝代：{row['dynasty']}",
                f"- 词人：{row['author_name']}",
                f"- 标记：{flags}",
                "",
                "**原文**",
                "",
                blockquote(row["content"] or ""),
                "",
                "**注释**",
                "",
                blockquote(row["notes"] or ""),
                "",
                "**白话翻译**",
                "",
                blockquote(row["translation"] or ""),
                "",
                "**校对建议**",
                "",
                "- 校对状态：",
                "- 建议作者：",
                "- 建议标题：",
                "- 建议正文：",
                "- 建议注释：",
                "- 处理建议：",
                "- 备注：",
                "",
                "---",
                "",
            ]
        )

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(OUTPUT_PATH)
    print(f"rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
