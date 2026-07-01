from __future__ import annotations

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class ParsedPoet:
    name: str
    dynasty: str
    bio: str = ""


@dataclass(frozen=True)
class ParsedPoem:
    title: str
    author_name: str
    dynasty: str
    content: str
    notes: str = ""
    translation: str = ""


@dataclass(frozen=True)
class ParsedSongCi:
    poets: list[ParsedPoet] = field(default_factory=list)
    poems: list[ParsedPoem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


SECTION_DYNASTIES = {
    "唐五代词选": "唐五代",
    "两宋词选": "两宋",
}

POET_ALLOWLIST = {
    "敦煌曲子词",
    "无名氏",
}

TITLE_ALLOWLIST = {
    "又",
    "忆江南",
    "菩萨蛮",
    "定风波",
    "感皇恩",
    "望江南",
    "渔父",
    "梦江南",
    "更漏子",
    "浣溪沙",
    "思帝乡",
    "荷叶杯",
    "临江仙",
    "巫山一段云",
    "南乡子",
    "江城子",
    "凤楼春",
    "鹊踏枝",
    "谒金门",
    "长命女",
    "摊破浣溪沙",
    "一斛珠",
    "子夜歌",
    "清平乐",
    "望江梅",
    "浪淘沙",
    "相见欢",
    "乌夜啼",
    "捣练子",
    "破阵子",
    "点绛唇",
    "江南春",
    "木兰花",
    "酒泉子",
    "相思令",
    "苏幕遮",
    "渔家傲",
    "雨霖铃",
    "凤栖梧",
    "少年游",
    "戚氏",
    "望海潮",
    "玉蝴蝶",
    "八声甘州",
    "一丛花令",
    "天仙子",
    "青门引",
    "碧牡丹",
    "卜算子",
    "朝中措",
    "蝶恋花",
    "凤凰台上忆吹箫",
    "风入松",
    "粉蝶儿",
    "贺新郎",
    "减字木兰花",
    "兰陵王",
    "六丑",
    "六州歌头",
    "满江红",
    "满庭芳",
    "摸鱼儿",
    "念奴娇",
    "齐天乐",
    "青玉案",
    "瑞龙吟",
    "声声慢",
    "双双燕",
    "水调歌头",
    "水龙吟",
    "踏莎行",
    "糖多令",
    "唐多令",
    "望海潮",
    "武陵春",
    "西江月",
    "燕山亭",
    "扬州慢",
    "夜飞鹊",
    "一剪梅",
    "永遇乐",
    "虞美人",
    "莺啼序",
    "渔歌子",
    "祝英台近",
    "醉花阴",
    "醉落魄",
}


def parse_songci_text(text: str) -> ParsedSongCi:
    lines = _clean_lines(text)
    poets: list[ParsedPoet] = []
    poems: list[ParsedPoem] = []
    warnings: list[str] = []

    current_dynasty = ""
    current_poet_name = ""
    current_poet_bio: list[str] = []
    collecting_bio = False

    current_title = ""
    current_content: list[str] = []
    current_notes: list[str] = []
    in_notes = False

    seen_poets: set[tuple[str, str]] = set()

    def finish_poem() -> None:
        nonlocal current_title, current_content, current_notes, in_notes
        if not current_title or not current_poet_name:
            current_title = ""
            current_content = []
            current_notes = []
            in_notes = False
            return
        content = _join_text(current_content)
        notes = _join_text(current_notes)
        if content:
            poems.append(
                ParsedPoem(
                    title=current_title,
                    author_name=current_poet_name,
                    dynasty=current_dynasty or "未分组",
                    content=content,
                    notes=notes,
                    translation="",
                )
            )
        else:
            warnings.append(f"Skipped poem without content: {current_poet_name} / {current_title}")
        current_title = ""
        current_content = []
        current_notes = []
        in_notes = False

    def finish_poet() -> None:
        nonlocal current_poet_bio, collecting_bio
        if current_poet_name:
            key = (current_poet_name, current_dynasty or "未分组")
            if key not in seen_poets:
                poets.append(
                    ParsedPoet(
                        name=current_poet_name,
                        dynasty=current_dynasty or "未分组",
                        bio=_join_text(current_poet_bio),
                    )
                )
                seen_poets.add(key)
        current_poet_bio = []
        collecting_bio = False

    for index, line in enumerate(lines):
        if not line:
            if collecting_bio and current_poet_bio:
                collecting_bio = False
            continue

        section = _section_dynasty(line)
        if section:
            finish_poem()
            finish_poet()
            current_poet_name = ""
            current_dynasty = section
            continue

        next_line = _next_nonempty(lines, index + 1)
        next_after_next = _next_nonempty(lines, index + 2)

        if _is_poet_line(line, next_line):
            finish_poem()
            finish_poet()
            current_poet_name = line.strip()
            current_poet_bio = []
            collecting_bio = not _is_title_line(next_line, next_after_next, _next_nonempty(lines, index + 3))
            in_notes = False
            continue

        if current_title and not current_content and not current_notes and _is_subtitle_line(line, next_line):
            current_title = f"{current_title}·{line.strip()}"
            continue

        if current_poet_name and _is_title_line(line, next_line, next_after_next):
            finish_poem()
            collecting_bio = False
            current_title = line.lstrip("*").strip()
            continue

        if collecting_bio:
            current_poet_bio.append(line)
            continue

        if not current_title:
            continue

        if not current_content and not current_notes:
            if _is_preface_line(line, next_line):
                current_notes.append(line)
                continue

        if in_notes:
            current_notes.append(line)
        elif _is_note_line(line):
            in_notes = True
            current_notes.append(line)
        else:
            current_content.append(line)

    finish_poem()
    finish_poet()
    return ParsedSongCi(poets=poets, poems=poems, warnings=warnings)


def _clean_lines(text: str) -> list[str]:
    cleaned: list[str] = []
    in_toc = True
    for raw in text.replace("\ufeff", "").splitlines():
        line = raw.strip()
        line = re.sub(r"\s+", " ", line)
        if re.match(r"^===== Page \d+ =====$", line):
            continue
        if re.match(r"^\d+$", line):
            continue
        if "2024 年春季学期" in line or line == "宋词导读作品选":
            continue
        if line in SECTION_DYNASTIES:
            in_toc = False
            cleaned.append(line)
            continue
        toc_section = _toc_section_line(line)
        if toc_section:
            in_toc = False
            cleaned.append(toc_section)
            continue
        if re.search(r"\.{5,}\s*\d+\s*$", line):
            continue
        if in_toc:
            continue
        cleaned.append(line)
    return cleaned


def _section_dynasty(line: str) -> str:
    return SECTION_DYNASTIES.get(line, "")


def _toc_section_line(line: str) -> str:
    for section in SECTION_DYNASTIES:
        if line.startswith(section) and "." in line:
            return section
    return ""


def _is_poet_line(line: str, next_line: str) -> bool:
    if line.strip() in POET_ALLOWLIST:
        return True
    if not re.fullmatch(r"[\u4e00-\u9fff]{2,4}", line):
        return False
    if line in TITLE_ALLOWLIST:
        return False
    return bool(next_line and next_line.startswith(line) and ("，" in next_line or "（" in next_line or "(" in next_line))


def _is_title_line(line: str, next_line: str, next_after_next: str = "") -> bool:
    normalized = line.lstrip("*").strip()
    if normalized in TITLE_ALLOWLIST:
        return True
    if len(normalized) > 8:
        return False
    if re.search(r"[，。！？：；、“”《》\[\]【】]", normalized):
        return False
    return bool(
        (next_line and _looks_like_poem_text(next_line))
        or (next_line and next_after_next and _is_subtitle_line(next_line, next_after_next))
    )


def _is_note_line(line: str) -> bool:
    return bool(re.match(r"^((\[[^\]]+\])+[：:]|【附录】)", line))


def _is_subtitle_line(line: str, next_line: str) -> bool:
    normalized = line.strip()
    if not normalized or len(normalized) > 12:
        return False
    if normalized in TITLE_ALLOWLIST:
        return False
    if re.search(r"[，。！？：；、“”《》\[\]【】]", normalized):
        return False
    return bool(next_line and _looks_like_poem_text(next_line))


def _is_preface_line(line: str, next_line: str) -> bool:
    if not next_line or not _looks_like_poem_text(next_line):
        return False
    return bool(re.search(r"(《[^》]+》|为赋|戏作|为句|有感|小序|序曰)", line))


def _looks_like_poem_text(line: str) -> bool:
    return bool(re.search(r"[，。！？]", line))


def _next_nonempty(lines: list[str], start: int) -> str:
    for line in lines[start:]:
        if line:
            return line
    return ""


def _join_text(lines: list[str]) -> str:
    return "".join(line.strip() for line in lines if line.strip()).strip()
