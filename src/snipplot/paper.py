"""Drawing primitives: cut shapes, text and motion. Every function returns SVG."""

import json
import math
from functools import lru_cache
from importlib.resources import files
from xml.sax.saxutils import escape

FONT = "Bricolage Grotesque"

DEFS = (
    '<filter id="snip-shadow" x="-50%" y="-50%" width="200%" height="230%">'
    '<feDropShadow dx="0" dy="10" stdDeviation="8" flood-color="#060A32" flood-opacity=".38"/></filter>'
    '<filter id="snip-shadow-small" x="-80%" y="-80%" width="260%" height="290%">'
    '<feDropShadow dx="0" dy="3" stdDeviation="2.5" flood-color="#060A32" flood-opacity=".38"/></filter>'
    '<filter id="snip-grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="4"/>'
    '<feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 .55 0 0 0 -.17"/></filter>'
)


def n(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


# ---- motion

def progress(t, start, length):
    return min(1.0, max(0.0, (t - start) / length))


def ease_out(p):
    return 1 - (1 - p) ** 3


def overshoot(p):
    """Goes a little too far and comes back, like a hand that places paper."""
    if p <= 0 or p >= 1:
        return float(p > 0)
    return 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2


def wobble(seed, t, degrees=0.18):
    """A tiny rotation that changes 5 times per second, as in stop motion."""
    s = math.sin(seed * 127.1 + math.floor(t * 5) * 311.7) * 43758.5
    return ((s - math.floor(s)) * 2 - 1) * degrees


# ---- shapes

def group(inner, transform="", opacity=1.0, shadow="snip-shadow"):
    attrs = f' transform="{transform}"' if transform else ""
    if opacity < 1:
        attrs += f' opacity="{n(opacity)}"'
    return f'<g class="snip-paper" filter="url(#{shadow})"{attrs}>{inner}</g>'


def strip(x, y, width, height, fill, seed, t=0.0, opacity=1.0):
    """A paper strip cut by hand: the corners are slightly off, the start is exact."""
    if width < 0:
        x, width = x + width, -width
    cut = min(4.0, width / 3, height / 6)
    points = [(x, y + cut), (x + width, y), (x + width - cut, y + height), (x, y + height - cut)]
    body = " ".join(f"{n(a)},{n(b)}" for a, b in points)
    turn = f"rotate({n(wobble(seed, t))} {n(x)} {n(y + height / 2)})"
    return group(f'<polygon points="{body}" fill="{fill}"/>', turn, opacity)


def disc(x, y, radius, fill, opacity=1.0, transform=""):
    return group(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(radius)}" fill="{fill}"/>', transform, opacity,
                 "snip-shadow" if radius >= 14 else "snip-shadow-small")


def wedge(x, y, radius, start, turn, fill, opacity=1.0, edge=""):
    """A piece of a circle. Angles in radians, from the top, clockwise."""
    if turn >= 2 * math.pi - 1e-9:
        return disc(x, y, radius, fill, opacity)
    a, b = ((x + radius * math.sin(q), y - radius * math.cos(q)) for q in (start, start + turn))
    d = f"M{n(x)} {n(y)}L{n(a[0])} {n(a[1])}A{n(radius)} {n(radius)} 0 {int(turn > math.pi)} 1 {n(b[0])} {n(b[1])}Z"
    return group(f'<path d="{d}" fill="{fill}"{edge}/>', opacity=opacity)


def ribbon(points, width, fill, shown=1.0, opacity=1.0):
    """A folded strip through the points. `shown` goes from 0 to 1."""
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    left, path = sum(lengths) * shown, [points[0]]
    for a, b, size in zip(points, points[1:], lengths):
        if left <= 0:
            break
        part = min(1.0, left / size) if size else 1.0
        path.append((a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part))
        left -= size
    d = "M" + "L".join(f"{n(x)} {n(y)}" for x, y in path)
    return group(
        f'<path d="{d}" fill="none" stroke="{fill}" stroke-width="{n(width)}" '
        'stroke-linejoin="round" stroke-linecap="butt"/>', opacity=opacity)


def readable_on(fill, ink, light="#FFF6EE", dark="#14142B"):
    """The text colour with more contrast on `fill`. Only for #RRGGBB: other colours keep the ink."""
    if len(fill) != 7 or fill[0] != "#":
        return ink

    def shine(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05

    return light if shine(light) / shine(fill) > shine(fill) / shine(dark) else dark


# ---- text

@lru_cache
def _widths():
    return json.loads(files("snipplot").joinpath("fonts/widths.json").read_text("utf-8"))


def text_width(value, size):
    widths = _widths()
    return sum(widths.get(c, 0.62) - 0.02 for c in str(value)) * size


def fit(value, size, room):
    """Shorten the text with an ellipsis until it fits."""
    value = str(value)
    if text_width(value, size) <= room:
        return value
    while value and text_width(value + "…", size) > room:
        value = value[:-1]
    return value.rstrip() + "…"


def wrap(value, size, room, max_lines=3):
    result, line = [], ""
    for word in str(value).split():
        trial = f"{line} {word}".strip()
        if line and text_width(trial, size) > room:
            result.append(line)
            line = word
        else:
            line = trial
    result.append(line)
    if len(result) > max_lines:
        result = result[: max_lines - 1] + [" ".join(result[max_lines - 1:])]
    return [fit(r, size, room) for r in result]


def text(x, y, value, size, fill, anchor="start", opacity=1.0):
    extra = f' opacity="{n(opacity)}"' if opacity < 1 else ""
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{FONT}" font-weight="800" font-size="{n(size)}" '
            f'letter-spacing="{n(-size * 0.02)}" fill="{fill}" text-anchor="{anchor}"{extra}>'
            f"{escape(str(value))}</text>")
