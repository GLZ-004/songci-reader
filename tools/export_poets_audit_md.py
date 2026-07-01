from __future__ import annotations

import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
OUTPUT_PATH = ROOT / "poets_audit.md"


def blockquote(text: str) -> str:
    if not text.strip():
        return "> 无"
    return "\n".join(f"> {line}" if line else ">" for line in text.splitlines())


def flag_bio(name: str, bio: str) -> str:
    flags: list[str] = []
    if not bio.strip():
        flags.append("bio_empty")
    if name in {"无名氏", "敦煌曲子词"}:
        flags.append("special_author")
    return "; ".join(flags) if flags else "无"


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = list(
        conn.execute(
            """
            SELECT id, name, dynasty, bio
            FROM poets
            ORDER BY id
            """
        )
    )

    lines: list[str] = [
        "# 宋词数据库词人简介人工校对稿",
        "",
        "使用方法：直接在每位词人的“校对建议”下填写修改意见。若简介需要替换，请把校准后的完整简介写入“建议简介”。",
        "",
        "示例：",
        "",
        "- 校对状态：已校准",
        "- 建议简介：李白（701—762），字太白……",
        "- 备注：补充字号，统一生卒年连接号",
        "",
        "---",
        "",
    ]

    current_dynasty = ""
    for row in rows:
        if row["dynasty"] != current_dynasty:
            current_dynasty = row["dynasty"]
            lines.extend([f"## {current_dynasty}", ""])

        bio = row["bio"] or ""
        lines.extend(
            [
                f"### {row['id']}. {row['name']}",
                "",
                f"- ID：{row['id']}",
                f"- 朝代：{row['dynasty']}",
                f"- 词人：{row['name']}",
                f"- 标记：{flag_bio(row['name'], bio)}",
                "",
                "**当前简介**",
                "",
                blockquote(bio),
                "",
                "**校对建议**",
                "",
                "- 校对状态：",
                "- 建议词人：",
                "- 建议朝代：",
                "- 建议简介：",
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
