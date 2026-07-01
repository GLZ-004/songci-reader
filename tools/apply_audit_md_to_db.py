from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.db import Database
from app.core.parser import ParsedPoem, ParsedPoet, ParsedSongCi, parse_songci_text


DB_PATH = ROOT / "app" / "data" / "poems.db"
SOURCE_PATH = ROOT / "app" / "data" / "source.txt"
AUDIT_PATH = ROOT / "poems_audit.md"
AUDIT_LIMIT: int | None = None


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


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


def parse_audit_blocks() -> list[dict[str, str]]:
    text = AUDIT_PATH.read_text(encoding="utf-8")
    blocks = re.split(r"\n---\n", text)
    corrections: list[dict[str, str]] = []
    for block in blocks:
        header = re.search(r"#### (\d+)\. (.+)", block)
        if not header:
            continue
        poem_id = int(header.group(1))
        if AUDIT_LIMIT is not None and poem_id > AUDIT_LIMIT:
            continue
        corrections.append(
            {
                "id": str(poem_id),
                "title": header.group(2).strip(),
                "dynasty": extract_metadata(block, "朝代"),
                "author_name": extract_metadata(block, "词人"),
                "content": extract_blockquote(block, "原文"),
                "notes": extract_blockquote(block, "注释"),
                "translation": extract_blockquote(block, "白话翻译"),
            }
        )
    return corrections


def match_poem_index(
    poems: list[ParsedPoem],
    correction: dict[str, str],
    used: set[int],
) -> int | None:
    author = correction["author_name"]
    title = correction["title"]
    corrected_content = normalize(correction["content"])
    content_key = corrected_content[:8]

    candidates = [
        index
        for index, poem in enumerate(poems)
        if index not in used and poem.author_name == author and poem.title == title
    ]
    if not candidates:
        return None
    for index in candidates:
        parsed_content = normalize(poems[index].content)
        parsed_key = parsed_content[:8]
        if content_key and (content_key in parsed_content or parsed_key in corrected_content):
            return index
    return candidates[0]


def apply_corrections(parsed: ParsedSongCi, corrections: list[dict[str, str]]) -> ParsedSongCi:
    poems = list(parsed.poems)
    ordered_poems: list[ParsedPoem] = []
    poets = list(parsed.poets)
    poet_keys = {(poet.name, poet.dynasty) for poet in poets}
    used: set[int] = set()
    appended: list[str] = []
    for correction in corrections:
        notes = "" if correction["notes"] == "无" else correction["notes"]
        translation = "" if correction["translation"] == "无" else correction["translation"]
        index = match_poem_index(poems, correction, used)
        if index is None:
            dynasty = correction["dynasty"] or "未分组"
            author_name = correction["author_name"]
            if (author_name, dynasty) not in poet_keys:
                poets.append(ParsedPoet(name=author_name, dynasty=dynasty, bio=""))
                poet_keys.add((author_name, dynasty))
            ordered_poems.append(
                ParsedPoem(
                    title=correction["title"],
                    author_name=author_name,
                    dynasty=dynasty,
                    content=correction["content"],
                    notes=notes,
                    translation=translation,
                )
            )
            appended.append(f"{correction['id']} {author_name} {correction['title']}")
            continue
        used.add(index)
        ordered_poems.append(
            replace(
                poems[index],
                content=correction["content"],
                notes=notes,
                translation=translation,
            )
        )
    if appended:
        print("appended audit-only poems:")
        for item in appended:
            print(item)
    ordered_poems.extend(poem for index, poem in enumerate(poems) if index not in used)
    return ParsedSongCi(poets=poets, poems=ordered_poems, warnings=parsed.warnings)


def old_user_data() -> dict[str, list[dict[str, Any]]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    notes = [
        dict(row)
        for row in conn.execute(
            """
            SELECT user_notes.content AS note_content, poems.title, poems.content,
                   poets.name AS author_name
            FROM user_notes
            JOIN poems ON poems.id = user_notes.poem_id
            JOIN poets ON poets.id = poems.author_id
            """
        )
    ]
    favorites = [
        dict(row)
        for row in conn.execute(
            """
            SELECT poems.title, poems.content, poets.name AS author_name
            FROM favorites
            JOIN poems ON poems.id = favorites.poem_id
            JOIN poets ON poets.id = poems.author_id
            """
        )
    ]
    tagged = [
        dict(row)
        for row in conn.execute(
            """
            SELECT tags.name AS tag_name, poems.title, poems.content, poets.name AS author_name
            FROM poem_tags
            JOIN tags ON tags.id = poem_tags.tag_id
            JOIN poems ON poems.id = poem_tags.poem_id
            JOIN poets ON poets.id = poems.author_id
            """
        )
    ]
    return {"notes": notes, "favorites": favorites, "tagged": tagged}


def find_new_poem_id(db: Database, old_row: dict[str, Any]) -> int | None:
    content_key = normalize(old_row["content"])[:8]
    candidates = [
        row
        for row in db.list_poems()
        if row["author_name"] == old_row["author_name"] and row["title"] == old_row["title"]
    ]
    if not candidates:
        return None
    for row in candidates:
        if content_key and content_key in normalize(row["content"]):
            return int(row["id"])
    return int(candidates[0]["id"])


def restore_user_data(db: Database, data: dict[str, list[dict[str, Any]]]) -> None:
    for row in data["notes"]:
        poem_id = find_new_poem_id(db, row)
        if poem_id is not None:
            db.save_note(poem_id, row["note_content"])
    for row in data["favorites"]:
        poem_id = find_new_poem_id(db, row)
        if poem_id is not None:
            db.set_favorite(poem_id, True)
    for row in data["tagged"]:
        poem_id = find_new_poem_id(db, row)
        if poem_id is not None:
            db.add_tag(poem_id, row["tag_name"])


def main() -> int:
    corrections = parse_audit_blocks()
    parsed = parse_songci_text(SOURCE_PATH.read_text(encoding="utf-8"))
    corrected = apply_corrections(parsed, corrections)
    data = old_user_data()

    db = Database(DB_PATH)
    db.initialize()
    db.replace_parsed(corrected)
    restore_user_data(db, data)
    applied_until = corrections[-1]["id"] if corrections else "0"
    db.set_metadata("manual_audit_applied_until", applied_until)

    print(f"corrections={len(corrections)}")
    print(f"poets={len(db.list_poets())}")
    print(f"poems={len(db.list_poems())}")
    print(f"restored_notes={len(data['notes'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
