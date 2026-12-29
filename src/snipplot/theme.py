"""Paper colours. A theme is one background sheet plus the sheets we cut from."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    background: str
    ink: str
    series: tuple[str, ...]
    ramp: tuple[str, ...] = ()  # light to dark, for heat maps. Empty: shades of the first series colour


INK, CREAM, BLUE, CORAL, PINK = "#14142B", "#FFF6EE", "#2747D8", "#FF6A45", "#FFC4D8"

THEMES = {
    "blue": Theme(BLUE, CREAM, (CORAL, PINK, "#35C9A5"),
                  (CREAM, PINK, "#FF9A80", CORAL, "#B02E10")),
    "pink": Theme(PINK, INK, (BLUE, "#C93A17", INK),
                  (CREAM, "#A9B6F2", "#5B74E6", BLUE, "#14237A")),
    "coral": Theme(CORAL, INK, (INK, CREAM, "#1D35A8"),
                   (CREAM, "#B9C0EA", "#6C7DD3", "#1D35A8", "#0E1A5C")),
    "cream": Theme(CREAM, INK, (BLUE, CORAL, "#0C8468"),
                   ("#DFE4F8", "#A9B6F2", "#5B74E6", BLUE, "#14237A")),
}


def get_theme(theme):
    if isinstance(theme, Theme):
        return theme
    if theme not in THEMES:
        raise ValueError(f"Unknown theme {theme!r}. Choose one of {', '.join(THEMES)}.")
    return THEMES[theme]
