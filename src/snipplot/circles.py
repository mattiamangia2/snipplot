"""Charts cut from a circle: pie and rose."""

import math

from . import paper as p
from .charts import DIM, Chart
from .data import column, format_number, names_list, numbers, to_columns

MOST_SLICES = 5
MOST_WEDGES = 24


class _Circle(Chart):
    """Common parts: one name and one positive number for each piece."""

    def __init__(self, data, label, values, highlight=None, number_format=None, **options):
        super().__init__(**options)
        columns = to_columns(data)
        table = list(zip(["" if v is None else str(v) for v in column(columns, label)], numbers(columns, values)))
        negative = [name for name, v in table if v is not None and v < 0]
        if negative:
            raise ValueError(f"{negative[0]!r} is negative, and a piece of a circle can't be. Use sp.bars.")
        self.empty = [f"{name} ({'no data' if v is None else 0})" for name, v in table if not v]
        self.table, self.format = table, number_format
        if not any(v for _, v in table):
            raise ValueError("Every value is missing or zero, so there is nothing to draw.")
        self.highlight = None if highlight is None else {str(h) for h in names_list(highlight)}

    def _check_highlight(self, names):
        if self.highlight and not self.highlight & set(names):
            raise ValueError(f"Nothing to highlight: {', '.join(sorted(self.highlight))} is not in the chart.")

    def _on(self, name):
        return not self.highlight or name in self.highlight

    def _foot(self, box, words):
        """One line under the circle. Returns its SVG and the box that is left."""
        x, y, width, height = box
        if not words:
            return "", box
        size = 30 * self.scale
        line = p.text(x, y + height - 4 * self.scale, p.fit(words, size, width), size, self.theme.ink, opacity=0.8)
        return line, (x, y, width, height - 50 * self.scale)


class Pie(_Circle):
    def __init__(self, data, label, values, sort=True, top=None, **options):
        super().__init__(data, label, values, **options)
        parts = [(name, v) for name, v in self.table if v]
        if sort:
            parts.sort(key=lambda q: q[1], reverse=True)
        if top and len(parts) > top:
            parts = parts[:top] + [("Other", sum(v for _, v in parts[top:]))]
        if len(parts) > MOST_SLICES:
            raise ValueError(f"{len(parts)} slices are confetti. Use `top={MOST_SLICES - 1}` to put the small ones "
                             "together, or use sp.bars.")
        self._check_highlight([name for name, _ in parts])
        # The theme has a few colours. The slices after them get a lighter shade, so two slices are never the same.
        series = self.theme.series
        self.colors = [(series[i % len(series)], 0.5 ** (i // len(series))) for i in range(len(parts))]
        self.parts, self.total = parts, sum(v for _, v in parts)
        self.format = self.format or (lambda v: _percent(v / self.total))
        self.duration = 0.35 * (len(parts) - 1) + 0.8

    def _marks(self, t, box):
        k, ink, size = self.scale, self.theme.ink, 38 * self.scale
        foot, (x, y, width, height) = self._foot(box, f"Not drawn: {', '.join(self.empty)}" if self.empty else "")
        words = [p.wrap(name, size, 0.25 * width, 2) + [p.fit(self.format(v), size, 0.25 * width)] for name, v in self.parts]
        room = max(p.text_width(w, size) for lines in words for w in lines) + 34 * k
        radius = min(width / 2 - room, height / 2 - 12 * k)
        if radius < 40 * k:
            raise ValueError("There is no space left for the pie. Use a bigger size or less text.")
        cx, cy, angle, out, sides = x + width / 2, y + height / 2, 0.0, [], {1: [], -1: []}
        for i, ((name, value), (color, shade), lines) in enumerate(zip(self.parts, self.colors, words)):
            turn, start = value / self.total * 2 * math.pi, i * 0.35
            middle, fade = angle + turn / 2, 1 if self._on(name) else DIM
            grown = p.overshoot(p.progress(t, start, 0.45))
            if grown > 0:
                apart = 7 * k if len(self.parts) > 1 else 0
                out.append(p.wedge(cx + apart * math.sin(middle), cy - apart * math.cos(middle), radius * grown - apart,
                                   angle, turn, color, shade * fade))
            tall, side = len(lines) * size * 1.08, 1 if math.sin(middle) >= 0 else -1
            sides[side].append([cy - (radius + 20 * k) * math.cos(middle), tall, lines, middle, start, fade])
            angle += turn
        for side, labels in sides.items():
            labels.sort(key=lambda q: q[0])
            for place, (_, tall, lines, middle, start, fade) in zip(_spread(labels, y, y + height, 12 * k), labels):
                # Close to the circle at this height, but never on top of it.
                near = min(abs(place - cy + d) for d in (-tall / 2, 0, tall / 2)) if not (
                    place - tall / 2 < cy < place + tall / 2) else 0
                edge = math.sqrt(max(0, radius ** 2 - near ** 2))
                lx = cx + side * (edge + 24 * k)
                seen = p.progress(t, start + 0.4, 0.12) * fade
                for j, line in enumerate(lines):
                    out.append(p.text(lx, place - tall / 2 + size * (0.85 + j * 1.08), line, size, ink,
                                      "start" if side > 0 else "end", seen))
        return "".join(out) + foot


class Rose(_Circle):
    def __init__(self, data, label, values, value_labels="max", **options):
        super().__init__(data, label, values, **options)
        if value_labels not in ("all", "max", "none"):
            raise ValueError('value_labels must be "all", "max" or "none".')
        if not 3 <= len(self.table) <= MOST_WEDGES:
            raise ValueError(f"A rose needs from 3 to {MOST_WEDGES} rows, but the data has {len(self.table)}. Use sp.bars.")
        self._check_highlight([name for name, _ in self.table])
        self.value_labels, self.format = value_labels, self.format or format_number
        self.step = min(0.17, 2.4 / len(self.table))
        self.duration = self.step * (len(self.table) - 1) + 0.8

    def _marks(self, t, box):
        k, ink, count = self.scale, self.theme.ink, len(self.table)
        note = "The area shows the value." + (f" Not drawn: {', '.join(self.empty)}" if self.empty else "")
        foot, (x, y, width, height) = self._foot(box, note)
        high = max(v or 0 for _, v in self.table)
        for size in (34, 30, 26, 22, 18):  # smaller text only when the names do not find a place
            size *= k
            words = [[p.fit(name, size, 0.2 * width)] for name, _ in self.table]
            for lines, (_, v) in zip(words, self.table):
                if v and (self.value_labels == "all" or self.value_labels == "max" and v == high):
                    lines.append(self.format(v))
            radius = self._radius(words, size, high, width, height)
            if radius >= 0.3 * min(width, height):
                break
        if radius < 40 * k:
            raise ValueError("There is no space left for the rose. Use a bigger size or less text.")
        places, (x0, y0, x1, y1) = self._layout(words, size, high, radius)
        cx, cy = x + (width - x0 - x1) / 2, y + (height - y0 - y1) / 2  # the drawing is in the middle, not its centre
        turn, out, names = 2 * math.pi / count, [], []
        for i, ((name, _), lines, (reach, lx, ly)) in enumerate(zip(self.table, words, places)):
            start, fade = i * self.step, 1 if self._on(name) else DIM
            grown = p.overshoot(p.progress(t, start, 0.45))
            if grown > 0 and reach:
                out.append(p.wedge(cx, cy, reach * grown, i * turn, turn, self.theme.series[0], fade,
                                   f' stroke="{self.theme.background}" stroke-width="{p.n(3 * k)}"'))
            top = cy + ly - len(lines) * size * 1.05 / 2
            for j, line in enumerate(lines):
                names.append(p.text(cx + lx, top + size * (0.82 + j * 1.05), line, size, ink, "middle",
                                    p.progress(t, start + 0.3, 0.12) * fade))
        return "".join(out + names) + foot

    def _layout(self, words, size, high, radius):
        """For each row the length of the wedge and the middle of its label, from the centre. Then the space it takes."""
        k, turn, places, xs, ys = self.scale, 2 * math.pi / len(words), [], [0], [0]
        # Small wedges: keep the names away from the centre, where they would touch.
        near = 1.15 * max(max(p.text_width(w, size) for lines in words for w in lines),
                          max(len(lines) for lines in words) * size * 1.05) / turn
        for i, ((_, value), lines) in enumerate(zip(self.table, words)):
            reach = radius * math.sqrt((value or 0) / high)  # the area grows with the value, not the radius
            sin, cos = math.sin((i + 0.5) * turn), math.cos((i + 0.5) * turn)
            w, h = max(p.text_width(s, size) for s in lines) / 2, len(lines) * size * 1.05 / 2
            away = max(reach + 12 * k + abs(sin) * w + abs(cos) * h, near)
            lx, ly = away * sin, -away * cos
            places.append((reach, lx, ly))
            xs += [lx - w, lx + w] + [reach * math.sin((i + q) * turn) for q in (0, 0.5, 1)]
            ys += [ly - h, ly + h] + [-reach * math.cos((i + q) * turn) for q in (0, 0.5, 1)]
        return places, (min(xs), min(ys), max(xs), max(ys))

    def _radius(self, words, size, high, width, height):
        """The biggest circle that fits together with its names. 0 when nothing fits."""
        low, top = 0.0, float(max(width, height))
        for _ in range(20):
            middle = (low + top) / 2
            _, (x0, y0, x1, y1) = self._layout(words, size, high, middle)
            low, top = (middle, top) if x1 - x0 <= width and y1 - y0 <= height else (low, middle)
        return low


def _percent(share):
    return "<1%" if share < 0.01 else ">99%" if 0.99 < share < 1 else f"{share:.0%}"


def _spread(labels, low, high, gap):
    """Centres for the labels of one side, so that they never touch and stay between low and high."""
    places = []
    for want, tall, *_ in labels:
        floor = low + tall / 2 if not places else places[-1][0] + places[-1][1] / 2 + gap + tall / 2
        places.append([max(want, floor), tall])
    ceiling = high
    for place in reversed(places):
        place[0] = min(place[0], ceiling - place[1] / 2)
        ceiling = place[0] - place[1] / 2 - gap
    return [q[0] for q in places]


def pie(data, label, values, **options):
    """Parts of one whole, at most five. `label` is the column with the names, `values` the numbers."""
    return Pie(data, label, values, **options)


def rose(data, label, values, **options):
    """One wedge for each row, for things that go in a circle, such as months. The area shows the value."""
    return Rose(data, label, values, **options)
