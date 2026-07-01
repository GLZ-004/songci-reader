from __future__ import annotations

from contextlib import closing
from pathlib import Path
import re
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "app" / "data" / "poems.db"
AUDIT_PATH = ROOT / "poets_audit.md"


def extract_blockquote(block: str, title: str) -> str:
    marker = f"**{title}**"
    if marker not in block:
        return ""
    rest = block.split(marker, 1)[1]
    next_section = re.search(r"\n\*\*[^*]+\*\*", rest)
    section = rest[: next_section.start()] if next_section else rest
    lines: list[str] = []
    for line in section.splitlines():
        if line.startswith("> "):
            lines.append(line[2:])
        elif line == ">":
            lines.append("")
    return "\n".join(lines).strip()


def extract_metadata(block: str, label: str) -> str:
    match = re.search(rf"^- {label}：(.+)$", block, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def parse_poet_audit_text(text: str) -> list[dict[str, str]]:
    blocks = re.split(r"\n---\n", text)
    rows: list[dict[str, str]] = []
    for block in blocks:
        header = re.search(r"### (\d+)\. (.+)", block)
        if not header:
            continue
        suggested_name = extract_metadata(block, "建议词人")
        suggested_dynasty = extract_metadata(block, "建议朝代")
        suggested_bio = extract_metadata(block, "建议简介")
        current_bio = extract_blockquote(block, "当前简介")
        rows.append(
            {
                "id": header.group(1),
                "name": suggested_name or extract_metadata(block, "词人") or header.group(2).strip(),
                "dynasty": suggested_dynasty or extract_metadata(block, "朝代"),
                "bio": "" if suggested_bio == "无" else suggested_bio or current_bio,
            }
        )
    return rows


def parse_poet_audit_blocks() -> list[dict[str, str]]:
    return parse_poet_audit_text(AUDIT_PATH.read_text(encoding="utf-8"))


def apply_poet_updates(db_path: str | Path, rows: list[dict[str, str]]) -> None:
    with closing(sqlite3.connect(db_path)) as conn, conn:
        for row in rows:
            conn.execute(
                """
                UPDATE poets
                SET name = ?, dynasty = ?, bio = ?
                WHERE id = ?
                """,
                (row["name"], row["dynasty"], row["bio"], int(row["id"])),
            )
        conn.execute(
            """
            INSERT INTO metadata(key, value)
            VALUES ('poet_bio_audit_applied_until', ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """,
            (rows[-1]["id"] if rows else "0",),
        )


def main() -> int:
    rows = parse_poet_audit_blocks()
    apply_poet_updates(DB_PATH, rows)
    print(f"poets={len(rows)}")
    print(f"metadata poet_bio_audit_applied_until={rows[-1]['id'] if rows else 0}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
