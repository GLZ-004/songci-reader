from __future__ import annotations

from datetime import datetime
from pathlib import Path


LIGHT = {
    "@background": "#FFFFFF",
    "@surface": "#FAFAFA",
    "@elevated": "#FFFFFF",
    "@text": "#111827",
    "@muted": "#4B5563",
    "@subtle": "#8A8F98",
    "@border": "#E5E7EB",
    "@accent": "#16A36A",
    "@danger": "#DC4446",
    "@accent-soft": "#E8F8F1",
    "@bookmark": "#0F8F68",
    "@bookmark-soft": "#EAFBF3",
    "@favorite": "#F5B301",
    "@note-bg": "#F8FBFF",
    "@notes-text": "#475569",
    "@translation-text": "#374151",
    "@tag-green": "#E8F8F1",
    "@tag-blue": "#EAF4FF",
    "@tag-purple": "#F2EEFF",
    "@tag-gold": "#FFF7E6",
}

DARK = {
    "@background": "#1E211E",
    "@surface": "#282A25",
    "@elevated": "#30332D",
    "@text": "#EEE9DC",
    "@muted": "#BEB5A4",
    "@subtle": "#918878",
    "@border": "#494638",
    "@accent": "#63C79D",
    "@danger": "#E08075",
    "@accent-soft": "#243D34",
    "@bookmark": "#E0AD5D",
    "@bookmark-soft": "#3B3324",
    "@favorite": "#F6C453",
    "@note-bg": "#37301F",
    "@notes-text": "#A8BFCC",
    "@translation-text": "#CDBD9E",
    "@tag-green": "#243D34",
    "@tag-blue": "#243648",
    "@tag-purple": "#342C47",
    "@tag-gold": "#3B3324",
}


def sanitize_font_size(value: int | str | None) -> int:
    try:
        size = int(value) if value is not None else 14
    except (TypeError, ValueError):
        size = 14
    return max(12, min(22, size))


def font_tokens(base_size: int | str | None) -> dict[str, str]:
    base = sanitize_font_size(base_size)
    return {
        "@font-base": f"{base}px",
        "@font-small": f"{max(12, base - 1)}px",
        "@font-section": f"{max(12, base - 1)}px",
        "@font-body": f"{base + 1}px",
        "@font-original": f"{base + 7}px",
        "@font-title": f"{base + 17}px",
        "@font-app-title": f"{base + 6}px",
        "@font-star": f"{base + 11}px",
    }


def current_theme_name(now: datetime | None = None) -> str:
    now = now or datetime.now()
    return "light" if 7 <= now.hour <= 18 else "dark"


def resolved_theme_name(theme_name: str | None = None) -> str:
    if theme_name in {"light", "dark"}:
        return theme_name
    return current_theme_name()


def load_stylesheet(path: Path, theme_name: str | None = None, font_size: int | str | None = None) -> str:
    qss = path.read_text(encoding="utf-8")
    tokens = LIGHT if resolved_theme_name(theme_name) == "light" else DARK
    for key in sorted(tokens, key=len, reverse=True):
        value = tokens[key]
        qss = qss.replace(key, value)
    for key, value in font_tokens(font_size).items():
        qss = qss.replace(key, value)
    return qss
