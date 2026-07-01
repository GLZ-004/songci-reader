from __future__ import annotations

import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
OUTPUT_PATH = ROOT / "宋词整理.txt"


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = list(
        conn.execute(
            """
            SELECT poems.id, poems.title, poems.content, poems.notes,
                   poets.name AS author_name
            FROM poems
            JOIN poets ON poets.id = poems.author_id
            ORDER BY poems.id
            """
        )
    )
    conn.close()

    lines: list[str] = []
    for row in rows:
        lines.extend(
            [
                f"{row['id']}. {row['title']}",
                f"诗人：{row['author_name']}",
                "",
                "词内容：",
                (row["content"] or "").strip() or "无",
                "",
                "注释：",
                (row["notes"] or "").strip() or "无",
                "",
                "-" * 40,
                "",
            ]
        )

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(OUTPUT_PATH)
    print(f"rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
