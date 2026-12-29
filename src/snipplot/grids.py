"""Charts on a grid: heat map and timeline."""

import math

from . import paper as p
from .charts import DIM, LABEL_GAP, Chart, x_ticks
from .data import column, format_number, names_list, numbers, positions, to_columns

SHADES = (0.2, 0.4, 0.6, 0.8, 1.0)


class Heat(Chart):
    def __init__(self, data, label, values, names=None, highlight=None, value_labels="none", number_format=None, **options):
        super().__init__(**options)
        if value_labels not in ("all", "none"):
            raise ValueError('value_labels must be "all" or "none".')
        columns, series = to_columns(data), [str(s) for s in names_list(values)]
        self.columns = [str(s) for s in names or series]
        if len(self.columns) != len(series):
            raise ValueError("`names` needs one name for each column of values.")
        self.rows = list(zip(["" if v is None else str(v) for v in column(columns, label)],
                             zip(*(numbers(columns, s) for s in series))))
        known = [v for _, values_ in self.rows for v in values_ if v is not None]
        if not known:
            raise ValueError("Every value is missing, so there is nothing to draw.")
        self.low, self.high, self.missing = min(known), max(known), len(known) < len(self.rows) * len(series)
        self.highlight = None if highlight is None else {str(h) for h in names_list(highlight)}
        if self.highlight and not self.highlight & {*self.columns, *(name for name, _ in self.rows)}:
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")
        self.format, self.value_labels = number_format or format_number, value_labels
        theme = self.theme
        self.ramp = [(c, 1) for c in theme.ramp] or [(theme.series[0], shade) for shade in SHADES]
        self.step = min(0.16, 2.0 / (len(self.rows) + len(series)))
        self.duration = self.step * (len(self.rows) + len(series) - 2) + 0.6

    def _shade(self, value):
        """The step of the ramp, from 0. All the steps have the same width."""
        if self.high == self.low:
            return len(self.ramp) - 1
        return min(len(self.ramp) - 1, int((value - self.low) / (self.high - self.low) * len(self.ramp)))

    def _key(self, x, y):
        """From the lowest to the highest value."""
        k, ink, size, out = self.scale, self.theme.ink, 30 * self.scale, []
        steps = self.ramp if self.high > self.low else self.ramp[-1:]
        if len(steps) > 1:
            out.append(p.text(x, y + 26 * k, self.format(self.low), size, ink))
            x += p.text_width(self.format(self.low), size) + 14 * k
        for color, shade in steps:
            out.append(f'<rect x="{p.n(x)}" y="{p.n(y)}" width="{p.n(44 * k)}" height="{p.n(30 * k)}" '
                       f'fill="{color}" fill-opacity="{p.n(shade)}"/>')
            x += 44 * k
        out.append(p.text(x + 14 * k, y + 26 * k, self.format(self.high), size, ink))
        x += p.text_width(self.format(self.high), size) + 50 * k
        if self.missing:
            out.append(_hole(x, y, 44 * k, 30 * k, ink, k))
            out.append(p.text(x + 58 * k, y + 26 * k, "no data", size, ink))
        return "".join(out)

    def _marks(self, t, box):
        x, y, width, height = box
        k, ink = self.scale, self.theme.ink
        out, y, height = [self._key(x, y)], y + 58 * k, height - 58 * k
        tall = (height - 48 * k) / len(self.rows)
        size = min(38 * k, max(18 * k, tall * 0.6))
        names = [p.fit(name, size, 0.3 * width) for name, _ in self.rows]
        left = max(p.text_width(name, size) for name in names) + 24 * k
        wide = (width - left) / len(self.columns)
        if tall < 18 * k or wide < 10 * k:
            raise ValueError(f"{len(self.rows)} rows and {len(self.columns)} columns do not fit. "
                             "Use fewer, or a bigger size.")
        gap = min(8 * k, wide * 0.12, tall * 0.12)
        for i, ((_, values), name) in enumerate(zip(self.rows, names)):
            row_on = not self.highlight or self.rows[i][0] in self.highlight
            line = row_on or not self.highlight & {name for name, _ in self.rows}
            out.append(p.text(x, y + (i + 0.5) * tall + size * 0.33, name, size, ink, opacity=1 if line else DIM))
            for j, value in enumerate(values):
                on = row_on or self.columns[j] in self.highlight
                start = (i + j) * self.step
                cx, cy, w, h = x + left + j * wide, y + i * tall + gap / 2, wide - gap, tall - gap
                if value is None:
                    if t > start:
                        out.append(_hole(cx, cy, w, h, ink, k))
                    continue
                grown = p.overshoot(p.progress(t, start, 0.4))
                if grown <= 0:
                    continue
                (color, shade), middle = self.ramp[self._shade(value)], (cx + w / 2, cy + h / 2)
                out.append(p.strip(middle[0] - w * grown / 2, middle[1] - h * grown / 2, w * grown, h * grown, color,
                                   i * len(values) + j, t, shade * (1 if on else DIM)))
                if self.value_labels == "all":
                    words = self.format(value)
                    fits = min(34 * k, h * 0.6, 0.86 * w / p.text_width(words, 1))
                    if fits >= 12 * k:
                        out.append(p.text(middle[0], middle[1] + fits * 0.35, words, fits,
                                          p.readable_on(color, ink) if shade == 1 else ink, "middle",
                                          p.progress(t, start + 0.35, 0.12) * (1 if on else DIM)))
        # Column names: all of them if there is space, otherwise one every two, three...
        widest = max(p.text_width(c, 1) for c in self.columns)
        size = min(32 * k, max(22 * k, (wide - 10 * k) / widest))
        every = 1 if len(self.columns) <= 12 else math.ceil((widest * size + 12 * k) / wide)
        edge = -1e9
        for j in range(0, len(self.columns), every):
            words = p.fit(self.columns[j], size, max(wide * every - 10 * k, 20 * k))
            half, place = p.text_width(words, size) / 2, x + left + (j + 0.5) * wide - gap / 2
            place = min(place, x + width - half)
            if place - half > edge + 8 * k:
                out.append(p.text(place, y + height - 6 * k, words, size, ink, "middle"))
                edge = place + half
        return "".join(out)


class Timeline(Chart):
    def __init__(self, data, label, start, end, highlight=None, sort=False, x_format=None, **options):
        super().__init__(**options)
        columns = to_columns(data)
        begins, dates = positions(columns, start)
        ends, other = positions(columns, end)
        if dates != other and any(v is not None for v in begins) and any(v is not None for v in ends):
            raise ValueError(f"{start!r} and {end!r} must both have dates, or both have numbers.")
        self.dates = dates or other
        names = ["" if v is None else str(v) for v in column(columns, label)]
        self.rows = list(zip(names, begins, ends))
        for name, a, b in self.rows:
            if a is not None and b is not None and b < a:
                raise ValueError(f"{name!r} ends before it starts.")
        self.known = [v for _, a, b in self.rows if a is not None and b is not None for v in (a, b)]
        if not self.known:
            raise ValueError("No row has a start and an end, so there is nothing to draw.")
        if sort:
            self.rows.sort(key=lambda q: float("inf") if q[1] is None else q[1])
        self.highlight = None if highlight is None else {str(h) for h in names_list(highlight)}
        if self.highlight and not self.highlight & set(names):
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")
        self.x_format = x_format or (None if self.dates else lambda v: f"{v:g}")
        self.step = min(0.35, 2.4 / len(self.rows))
        self.duration = self.step * (len(self.rows) - 1) + 0.8

    def _marks(self, t, box):
        x, y, width, height = box
        k, ink, color, count = self.scale, self.theme.ink, self.theme.series[0], len(self.rows)
        row = min((height - 56 * k) / count, 150 * k)
        if row < 18 * k:
            raise ValueError(f"{count} rows do not fit. Use fewer, or a taller size.")
        size, mark_size, out = min(38, max(18, row / k * 0.55)) * k, 30 * k, []
        two = 2 if row >= size * 2.4 else 1
        names = [p.wrap(name, size, 0.34 * width, two) for name, *_ in self.rows]
        left = max(p.text_width(w, size) for words in names for w in words) + LABEL_GAP * k
        thick, low, high = min(row * 0.6, 64 * k), min(self.known), max(self.known)
        pad = thick / 2 if any(a == b for _, a, b in self.rows if a is not None) else 4 * k  # space for the dots
        x0, x1, bottom = x + left + pad, x + width - pad, y + row * count
        to_x = lambda v: (x0 + x1) / 2 if high == low else x0 + (v - low) / (high - low) * (x1 - x0)
        edge = -1e9
        for value, mark in x_ticks(low, high, self.known, self.dates, self.x_format):
            half = p.text_width(mark, mark_size) / 2
            place = min(max(to_x(value), x + half), x + width - half)
            out.append(f'<path d="M{p.n(to_x(value))} {p.n(y)}V{p.n(bottom)}" stroke="{ink}" '
                       f'stroke-width="{p.n(2.5 * k)}" opacity=".2"/>')
            if place - half > edge + 16 * k:
                out.append(p.text(place, bottom + 42 * k, mark, mark_size, ink, "middle"))
                edge = place + half
        for i, ((name, a, b), words) in enumerate(zip(self.rows, names)):
            start, fade = i * self.step, 1 if not self.highlight or name in self.highlight else DIM
            middle, seen = y + (i + 0.5) * row, p.progress(t, i * self.step, 0.12)
            for j, line in enumerate(words):
                out.append(p.text(x, middle + size * (0.33 - 0.54 * (len(words) - 1) + j * 1.08), line, size, ink,
                                  opacity=seen * fade))
            grown = p.overshoot(p.progress(t, start, 0.45))
            if a is None or b is None:
                out.append(p.text(x + left, middle + size * 0.3, "no data", size * 0.8, ink, opacity=0.7 * fade * seen))
            elif grown > 0 and a == b:  # one moment, not a period
                out.append(p.disc(to_x(a), middle, thick / 2 * grown, color, fade))
            elif grown > 0:
                long = max(to_x(b) - to_x(a), 4 * k)
                out.append(p.strip(to_x(a), middle - thick / 2, long * grown, thick, color, i, t, fade))
        return "".join(out)


def _hole(x, y, width, height, ink, k):
    """A missing value: the place is there, the paper is not."""
    line = min(3 * k, width / 6)
    return (f'<rect x="{p.n(x + line)}" y="{p.n(y + line)}" width="{p.n(max(width - 2 * line, 1))}" '
            f'height="{p.n(max(height - 2 * line, 1))}" fill="none" stroke="{ink}" stroke-width="{p.n(line)}" '
            f'stroke-dasharray="{p.n(3 * line)} {p.n(2 * line)}" opacity=".45"/>')


def heat(data, label, values, **options):
    """A grid: one row for each row of the table, one column for each name in `values`. Darker is more."""
    return Heat(data, label, values, **options)


def timeline(data, label, start, end, **options):
    """One strip for each row, from `start` to `end`. They can be dates or numbers."""
    return Timeline(data, label, start, end, **options)
