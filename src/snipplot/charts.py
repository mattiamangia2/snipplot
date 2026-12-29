"""The three charts. Each one is an object that can draw itself at any moment in time."""

import base64
from functools import lru_cache
from importlib.resources import files

from . import paper as p
from .data import date_ticks, format_number, names_list, nice_ticks, numbers, positions, column, to_columns
from .export import save
from .theme import get_theme

SIZES = {"square": (1080, 1080), "portrait": (1080, 1350), "reel": (1080, 1920), "wide": (1600, 900)}
DIM = 0.25
LABEL_GAP = 36  # free space between the names and everything else


@lru_cache
def _font_css():
    raw = files("snipplot").joinpath("fonts/BricolageGrotesque-ExtraBold.woff2").read_bytes()
    data = base64.b64encode(raw).decode()
    return (f"<style>@font-face{{font-family:'{p.FONT}';font-weight:800;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}</style>")


class Chart:
    """Common parts: size, title, legend, source and output."""

    duration = 1.0

    def __init__(self, title=None, subtitle=None, source=None, theme="blue", size="square", margin=80, scale=1.0):
        if isinstance(size, str) and size not in SIZES:
            raise ValueError(f"Unknown size {size!r}. Choose one of {', '.join(SIZES)}, or pass (width, height).")
        self.width, self.height = SIZES[size] if isinstance(size, str) else size
        self.title, self.subtitle, self.source = title, subtitle, source
        self.theme, self.margin, self.scale = get_theme(theme), margin, scale
        self.legend = []

    def _colors(self, count):
        if count > len(self.theme.series):
            raise ValueError(f"This theme has {len(self.theme.series)} colours, but the chart has {count} series. "
                             "Draw fewer series, or make one chart for each.")
        return self.theme.series[:count]

    def _frame(self):
        """Title, legend and source. Returns their SVG and the free box for the marks."""
        ink, m, k = self.theme.ink, self.margin, self.scale
        room, out = self.width - 2 * m, []
        reel = self.height / self.width > 1.6  # phones cover the top and the bottom of a reel
        top, bottom = (270, self.height - 590) if reel else (m, self.height - m)
        if self.title:
            for line in p.wrap(self.title, 72 * k, room):
                top += 72 * k
                out.append(p.text(m, top, line, 72 * k, ink))
                top += 8 * k
        if self.subtitle:
            top += 14 * k
            for line in p.wrap(self.subtitle, 36 * k, room, 2):
                top += 38 * k
                out.append(p.text(m, top, line, 36 * k, ink))
                top += 6 * k
        if self.legend:
            top += 34 * k
            x = m
            for name, color in self.legend:
                width = 44 * k + p.text_width(name, 34 * k) + 36 * k
                if x > m and x + width > m + room:
                    x, top = m, top + 48 * k
                out.append(f'<rect x="{p.n(x)}" y="{p.n(top)}" width="{p.n(30 * k)}" height="{p.n(30 * k)}" fill="{color}"/>')
                out.append(p.text(x + 42 * k, top + 27 * k, name, 34 * k, ink))
                x += width
            top += 30 * k
        if out:
            top += 34 * k
        if self.source:
            out.append(p.text(m, bottom, p.fit(self.source, 28 * k, room), 28 * k, ink))
            bottom -= 58 * k
        if bottom - top < 80:
            raise ValueError("There is no space left for the chart. Use a bigger size or less text.")
        return "".join(out), (m, top, room, bottom - top)

    def _marks(self, t, box):
        raise NotImplementedError

    def fragment(self, t=None):
        """The chart without background and grain, to place inside another SVG."""
        frame, box = self._frame()
        return frame + self._marks(self.duration if t is None else t, box)

    def svg(self, t=None, embed_font=True):
        """The whole picture at second `t`. Without `t`, the finished chart."""
        w, h = self.width, self.height
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
                f"<title>{p.escape(self.title or 'Chart')}</title>"
                f"{_font_css() if embed_font else ''}<defs>{p.DEFS}</defs>"
                f'<rect width="{w}" height="{h}" fill="{self.theme.background}"/>{self.fragment(t)}'
                f'<rect width="{w}" height="{h}" filter="url(#snip-grain)" opacity=".28"/></svg>')

    def save(self, path, **options):
        return save(self, path, **options)

    def _repr_svg_(self):
        return self.svg()


class Bars(Chart):
    def __init__(self, data, label, values, highlight=None, sort=True, top=None, number_format=None,
                 value_labels="all", names=None, **options):
        super().__init__(**options)
        if value_labels not in ("all", "max", "none"):
            raise ValueError('value_labels must be "all", "max" or "none".')
        columns, series = to_columns(data), names_list(values)
        self.colors = self._colors(len(series))
        self.rows = list(zip(["" if v is None else str(v) for v in column(columns, label)],
                             zip(*(numbers(columns, s) for s in series))))
        if not any(v is not None for _, vs in self.rows for v in vs):
            raise ValueError("Every value is missing, so there is nothing to draw.")
        if sort:
            self.rows.sort(key=lambda r: max((v for v in r[1] if v is not None), default=float("-inf")), reverse=True)
        self.hidden = max(0, len(self.rows) - top) if top else 0
        self.rows = self.rows[:top] if top else self.rows
        self.highlight = None if highlight is None else {str(h) for h in names_list(highlight)}
        if self.highlight and not self.highlight & {name for name, _ in self.rows}:
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")
        self.format, self.value_labels = number_format or format_number, value_labels
        shown = names or series
        if len(shown) != len(series):
            raise ValueError("`names` needs one name for each column of values.")
        self.legend = list(zip(shown, self.colors)) if len(series) > 1 else []
        self.step = min(0.28, 2.4 / len(self.rows))
        self.duration = self.step * (len(self.rows) - 1) + 0.14 * (len(series) - 1) + 0.8

    def _marks(self, t, box):
        x, y, width, height = box
        k, ink, count, bars = self.scale, self.theme.ink, len(self.rows), len(self.colors)
        if self.hidden:
            height -= 44 * k
        row = min(height / count, 170 * k)
        if row < 18 * k:
            raise ValueError(f"{count} rows do not fit. Use `top=` to keep the biggest, or a taller size.")
        label_size = min(38, max(18, row / k * 0.62)) * k
        value_size = min(34 * k, label_size)
        # The names have their own column. Bars and numbers never come closer to it than LABEL_GAP.
        lines_ = 2 if row >= label_size * 2.4 else 1
        labels = [p.wrap(name, label_size, 0.36 * width, lines_) for name, _ in self.rows]
        room = max(p.text_width(line, label_size) for words in labels for line in words) + LABEL_GAP * k
        numbers_ = [v for _, vs in self.rows for v in vs if v is not None]
        low, high = min(0, *numbers_), max(0, *numbers_)
        note = max((p.text_width(self.format(v), value_size) for v in numbers_), default=0) + 14 * k
        note = 0 if self.value_labels == "none" else note
        left_note = note if low < 0 else 0
        unit = (width - room - note - left_note) / ((high - low) or 1)
        zero = x + room + left_note - low * unit
        gap = min(5 * k, row * 0.05)
        thick = min(46 * k, (row * 0.76 - gap * (bars - 1)) / bars)
        out = []
        for i, (name, values) in enumerate(self.rows):
            start, on = i * self.step, not self.highlight or name in self.highlight
            fade = 1 if on else DIM
            block = thick * bars + gap * (bars - 1)
            row_top = y + i * row + (row - block) / 2
            seen = p.progress(t, start, 0.12)
            words = labels[i]
            base = row_top + block / 2 + label_size * (0.33 - 0.54 * (len(words) - 1))
            for number_, line in enumerate(words):
                out.append(p.text(x, base + number_ * label_size * 1.08, line, label_size, ink, opacity=seen * fade))
            if low < 0:  # mark the zero next to the bars, never across a label
                zero_top = row_top
                out.append(f'<path d="M{p.n(zero)} {p.n(zero_top - 6 * k)}V{p.n(row_top + block + 6 * k)}" '
                           f'stroke="{ink}" stroke-width="{p.n(3 * k)}"/>')
            for j, (value, color) in enumerate(zip(values, self.colors)):
                begin, bar_y = start + j * 0.14, row_top + j * (thick + gap)
                middle = bar_y + thick / 2 + min(value_size, thick * 1.1) * 0.33
                size = min(value_size, max(16 * k, thick * 1.1))
                if value is None:
                    out.append(p.text(zero + 8 * k, middle, "no data", size * 0.8, ink, opacity=0.7 * fade * seen))
                    continue
                grown = p.overshoot(p.progress(t, begin, 0.45))
                if grown > 0 and value:
                    out.append(p.strip(zero, bar_y, value * unit * grown, thick, color, i * bars + j, t, fade))
                if self.value_labels == "all" or (self.value_labels == "max" and value == high):
                    end, anchor = (zero + value * unit + 12 * k, "start") if value >= 0 else (zero + value * unit - 12 * k, "end")
                    out.append(p.text(end, middle, self.format(value), size, ink, anchor,
                                      p.progress(t, begin + 0.5, 0.12) * fade))
        if self.hidden:
            out.append(p.text(x, y + row * count + 40 * k, f"and {self.hidden} more", 30 * k, ink, opacity=0.8))
        return "".join(out)


class _Axes(Chart):
    """Shared scales and axes for lines and dots."""

    def _scales(self, xs, ys, box, zero_y, right=0.0, pad=0.0):
        x, y, width, height = box
        k, size = self.scale, 30 * self.scale
        low, high = min(ys), max(ys)
        if zero_y:
            low, high = min(0, low), max(0, high)
        if low == high:
            low, high = low - 1, high + 1
        y_ticks = nice_ticks(low, high, 4)
        step = y_ticks[1] - y_ticks[0] if len(y_ticks) > 1 else high - low
        low, high = min(low, y_ticks[0]), max(high, y_ticks[-1])
        if high > y_ticks[-1] and self.y_axis:
            high = y_ticks[-1] + step
            y_ticks.append(high)
        if low < y_ticks[0] and self.y_axis:
            low = y_ticks[0] - step
            y_ticks.insert(0, low)
        marks = [self.y_format(v) for v in y_ticks]
        left = max(p.text_width(m, size) for m in marks) + 18 * k if self.y_axis else 0
        x0, x1 = x + left + pad, x + width - right - pad
        y0, y1 = y + height - 56 * k - pad, y + 16 * k + pad
        x_low, x_high = min(xs), max(xs)
        single = x_low == x_high
        to_x = (lambda v: (x0 + x1) / 2) if single else (lambda v: x0 + (v - x_low) / (x_high - x_low) * (x1 - x0))
        to_y = lambda v: y0 - (v - low) / (high - low) * (y0 - y1)
        ink, out = self.theme.ink, []
        for value, mark in zip(y_ticks, marks):
            out.append(f'<path d="M{p.n(x + left)} {p.n(to_y(value))}H{p.n(x + width - right)}" stroke="{ink}" '
                       f'stroke-width="{p.n(2.5 * k)}" opacity=".2"/>')
            if self.y_axis:
                out.append(p.text(x + left - 14 * k, to_y(value) + size * 0.33, mark, size, ink, "end"))
        edge = -1e9
        for value, mark in x_ticks(x_low, x_high, xs, self.dates, self.x_format):
            half = p.text_width(mark, size) / 2
            place = min(max(to_x(value), x + half), x + width - half)
            if place - half > edge + 16 * k:
                out.append(p.text(place, y + height - 6 * k, mark, size, ink, "middle"))
                edge = place + half
        return to_x, to_y, "".join(out)


def x_ticks(low, high, values, dates, write):
    """Where the x axis has its marks, and what they say. `write` is a function, or None for the default text."""
    if dates:
        return [(v, write(v) if write else mark) for v, mark in date_ticks(low, high)]
    whole = all(v % 1 == 0 for v in values)
    if whole and high - low == len(set(values)) - 1 < 12:  # 1, 2, 3... such as months: name them all
        ticks = sorted(set(values))
    else:
        ticks = nice_ticks(low, high, 5, whole)
    return [(v, write(v)) for v in ticks]


class Lines(_Axes):
    def __init__(self, data, x, y, highlight=None, y_axis=True, zero=False, x_format=None, y_format=None,
                 names=None, **options):
        super().__init__(**options)
        columns, series = to_columns(data), names_list(y)
        colors = self._colors(len(series))
        places, self.dates = positions(columns, x)
        shown = names or series
        if len(shown) != len(series):
            raise ValueError("`names` needs one name for each column of values.")
        self.series = []
        for key, name, color in zip(series, shown, colors):
            points = sorted(((a, b) for a, b in zip(places, numbers(columns, key)) if a is not None),
                            key=lambda q: q[0])
            self.series.append((name, color, points))
        if not any(b is not None for *_, pts in self.series for _, b in pts):
            raise ValueError("Every value is missing, so there is nothing to draw.")
        self.y_axis, self.zero = y_axis, zero
        plain = lambda v: f"{v:g}"  # years must stay 1786, never 1,786
        self.x_format = x_format or (None if self.dates else plain)
        self.y_format = y_format or format_number
        self.highlight = None if highlight is None else set(names_list(highlight))
        if self.highlight and not self.highlight & set(shown):
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")
        self.duration = 0.75 * (len(series) - 1) + 1.4

    def _marks(self, t, box):
        k, ink, size = self.scale, self.theme.ink, 34 * self.scale
        many = len(self.series) > 1
        right = max(p.text_width(s[0], size) for s in self.series) + 24 * k if many else 0
        right = min(right, box[2] * 0.35)
        xs = [a for *_, pts in self.series for a, _ in pts]
        ys = [b for *_, pts in self.series for _, b in pts if b is not None]
        to_x, to_y, axes = self._scales(xs, ys, box, self.zero, right, 14 * k)
        out, ends = [axes], []
        order = sorted(enumerate(self.series), key=lambda q: bool(self.highlight) and q[1][0] in self.highlight)
        for i, (name, color, points) in order:  # the highlighted ribbon goes on top
            fade = 1 if not self.highlight or name in self.highlight else DIM
            shown = p.ease_out(p.progress(t, i * 0.75, 1.1))
            # A missing value cuts the ribbon: we never draw a line over a hole.
            pieces, current = [], []
            for a, b in points:
                if b is None:
                    pieces.append(current)
                    current = []
                else:
                    current.append((to_x(a), to_y(b)))
            pieces = [q for q in (*pieces, current) if q]
            total = sum(len(q) for q in pieces)
            before = 0
            for piece in pieces:
                part = min(1.0, max(0.0, (shown * total - before) / len(piece)))
                before += len(piece)
                if part <= 0:
                    continue
                if len(piece) == 1:  # one point has no line, so it is a dot
                    out.append(p.disc(*piece[0], 26 * k * p.overshoot(part), color, fade))
                else:
                    out.append(p.ribbon(piece, max(5.0, min(18.0, 1080 / len(points))) * k, color, part, fade))
            if pieces and many:
                ends.append([pieces[-1][-1][1], name, fade, p.progress(t, i * 0.75 + 1.1, 0.15)])
        ends.sort(key=lambda e: e[0])
        for a, b in zip(ends, ends[1:]):  # labels never sit on top of each other
            b[0] = max(b[0], a[0] + size * 1.15)
        for place, name, fade, seen in ends:
            out.append(p.text(box[0] + box[2] - right + 14 * k, place + size * 0.33, p.fit(name, size, right - 14 * k),
                              size, ink, opacity=fade * seen))
        return "".join(out)


class Dots(_Axes):
    def __init__(self, data, x, y, label=None, highlight=None, y_axis=True, x_format=None, y_format=None, **options):
        super().__init__(**options)
        columns = to_columns(data)
        places, self.dates = positions(columns, x)
        labels = column(columns, label) if label else [None] * len(places)
        table = list(zip(places, numbers(columns, y), labels))
        self.points = [q for q in table if q[0] is not None and q[1] is not None]
        self.missing = len(table) - len(self.points)
        if not self.points:
            raise ValueError("Every value is missing, so there is nothing to draw.")
        if highlight is not None and not label:
            raise ValueError("To highlight dots, say which column has their names with `label=`.")
        self.highlight = None if highlight is None else {str(h) for h in names_list(highlight)}
        if self.highlight and not self.highlight & {str(q[2]) for q in self.points}:
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")
        self.y_axis, self.x_name, self.y_name = y_axis, x, y
        self.x_format = x_format or (None if self.dates else format_number)
        self.y_format = y_format or format_number
        self.step = min(0.12, 2.0 / len(self.points))
        self.duration = self.step * len(self.points) + 0.5

    def _marks(self, t, box):
        x, y, width, height = box
        k, ink, color = self.scale, self.theme.ink, self.theme.series[0]
        radius = min(22.0, max(8.0, 130 / len(self.points) ** 0.5)) * k
        out = [p.text(x, y + 28 * k, p.fit(f"↑ {self.y_name}", 30 * k, width), 30 * k, ink)]
        foot = str(self.x_name)
        if self.missing:
            foot = f"{self.missing} without data · {foot}"
        out.append(p.text(x + width, y + height, p.fit(foot, 30 * k, width), 30 * k, ink, "end"))
        area = (x, y + 44 * k, width, height - 84 * k)
        to_x, to_y, axes = self._scales([q[0] for q in self.points], [q[1] for q in self.points], area, False, 0, radius)
        out.append(axes)
        chosen = [bool(self.highlight) and str(name) in self.highlight for *_, name in self.points]
        # Few dots: name them all. Many dots: only the highlighted ones.
        named = [bool(name is not None and (on or not self.highlight and len(self.points) <= 12))
                 for on, (*_, name) in zip(chosen, self.points)]
        spots = [(to_x(a), to_y(b)) for a, b, _ in self.points]
        taken = [(px - radius, py - radius, px + radius, py + radius)
                 for (px, py), on in zip(spots, chosen) if on or not self.highlight]
        size, gap, names = 30 * k, radius + 10 * k, []
        for i in sorted(range(len(spots)), key=lambda i: chosen[i]):  # the highlighted dots go on top
            (px, py), name = spots[i], self.points[i][2]
            grown = p.overshoot(p.progress(t, i * self.step, 0.35))
            if grown > 0:
                out.append(p.disc(px, py, radius * grown, color, 1 if chosen[i] or not self.highlight else DIM))
            if not named[i]:
                continue
            wide = p.text_width(name, size)
            middle = min(max(px - wide / 2, x), x + width - wide)  # above or below, but inside the picture
            places = [(px + gap, py + size * 0.33), (px - gap - wide, py + size * 0.33),
                      (middle, py - gap), (middle, py + gap + size * 0.7),
                      (middle, py - gap - size), (middle, py + gap + size * 1.7)]
            for tx, ty in places:
                spot = (tx, ty - size * 0.75, tx + wide, ty + size * 0.2)
                inside = spot[0] >= x and spot[2] <= x + width
                if inside and not any(spot[0] < q[2] and q[0] < spot[2] and spot[1] < q[3] and q[1] < spot[3]
                                      for q in taken):
                    taken.append(spot)
                    names.append(p.text(tx, ty, name, size, ink, opacity=p.progress(t, i * self.step + 0.3, 0.12)))
                    break
        return "".join(out + names)


def bars(data, label, values, **options):
    """Horizontal bars. `label` is the column with the names, `values` one or more number columns."""
    return Bars(data, label, values, **options)


def lines(data, x, y, **options):
    """One ribbon for each column in `y`. `x` has numbers or dates."""
    return Lines(data, x, y, **options)


def dots(data, x, y, **options):
    """One dot for each row, to compare two numbers."""
    return Dots(data, x, y, **options)
