"""Paper colours. A theme is one background sheet plus the sheets we cut from."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    background: str
    ink: str
    series: tuple[str, ...]


INK, CREAM, BLUE, CORAL, PINK = "#14142B", "#FFF6EE", "#2747D8", "#FF6A45", "#FFC4D8"

THEMES = {
    "blue": Theme(BLUE, CREAM, (CORAL, PINK, "#35C9A5")),
    "pink": Theme(PINK, INK, (BLUE, "#C93A17", INK)),
    "coral": Theme(CORAL, INK, (INK, CREAM, "#1D35A8")),
    "cream": Theme(CREAM, INK, (BLUE, CORAL, "#0C8468")),
}


def get_theme(theme):
    if isinstance(theme, Theme):
        return theme
    if theme not in THEMES:
        raise ValueError(f"Unknown theme {theme!r}. Choose one of {', '.join(THEMES)}.")
    return THEMES[theme]
