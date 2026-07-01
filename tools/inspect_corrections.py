from __future__ import annotations

from pathlib import Path
import re
import sys



ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.parser import parse_songci_text


def inspect_audit() -> None:
    text = (ROOT / "poems_audit.md").read_text(encoding="utf-8")
    blocks = re.split(r"\n---\n", text)
    filled: list[tuple[int, str, list[str]]] = []
    for block in blocks:
        match = re.search(r"#### (\d+)\. (.+)", block)
        if not match:
            continue
        poem_id = int(match.group(1))
        if poem_id > 108:
            continue
        suggestions = block.split("**校对建议**")[-1] if "**校对建议**" in block else ""
        values: list[str] = []
        for line in suggestions.splitlines():
            item = re.match(r"- ([^：]+)：\s*(.*)", line.strip())
            if item and item.group(2).strip():
                values.append(line.strip())
        if values:
            filled.append((poem_id, match.group(2), values))

    print(f"filled={len(filled)}")
    for poem_id, title, values in filled:
        print(poem_id, title)
        for value in values:
            print("  ", value)


def inspect_missing() -> None:
    source_path = ROOT / "app" / "data" / "source.txt"
    lines = source_path.read_text(encoding="utf-8").splitlines()
    for term in ["平林漠漠", "兰烬落"]:
        print(f"--- {term} source ---")
        hits = [index for index, line in enumerate(lines) if term in line]
        print([index + 1 for index in hits])
        for index in hits[:2]:
            for line_no in range(max(0, index - 8), min(len(lines), index + 20)):
                print(f"{line_no + 1}: {lines[line_no]}")

    parsed = parse_songci_text(source_path.read_text(encoding="utf-8"))
    print("--- parsed missing checks ---")
    print([(poem.author_name, poem.title) for poem in parsed.poems if "平林漠漠" in poem.content])
    print([(poem.author_name, poem.title) for poem in parsed.poems if "兰烬落" in poem.content])


def main() -> int:
    inspect_audit()
    inspect_missing()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
