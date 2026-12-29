import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import snipplot as sp
from snipplot.charts import LABEL_GAP
from snipplot.data import date_ticks, format_number, nice_ticks
from snipplot.paper import fit, text_width, wrap

ROWS = [{"place": "Ireland", "out": 304, "in": 194}, {"place": "Russia", "out": 6, "in": 207}]


def texts(chart, t=None):
    return [e.text for e in ET.fromstring(chart.svg(t)).iter("{http://www.w3.org/2000/svg}text")]


def test_same_picture_from_every_kind_of_table():
    columns = {k: [r[k] for r in ROWS] for k in ROWS[0]}
    pictures = {sp.bars(d, "place", ["out", "in"]).svg() for d in (ROWS, columns, pd.DataFrame(ROWS))}
    assert len(pictures) == 1


def test_bars_are_proportional():
    svg = sp.bars({"n": ["a", "b"], "v": [100, 50]}, "n", "v").svg()
    widths = []
    for e in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}polygon"):
        xs = [float(q.split(",")[0]) for q in e.get("points").split()]
        widths.append(max(xs) - min(xs))
    assert widths[0] / widths[1] == pytest.approx(2, rel=0.01)


def test_missing_values_are_visible():
    chart = sp.bars({"n": ["a", "b"], "v": [3, None]}, "n", "v")
    assert "no data" in texts(chart)
    dots = sp.dots({"a": [1, 2, None], "b": [1, 2, 3]}, "a", "b")
    assert any("1 without data" in s for s in texts(dots))


def test_a_hole_cuts_the_line_and_one_point_is_a_dot():
    svg = sp.lines({"x": [1, 2, 3, 4, 5], "y": [1, 2, None, 4, 5]}, "x", "y").svg()
    assert svg.count('stroke-linejoin="round"') == 2
    alone = sp.lines({"x": [1781], "y": [5]}, "x", "y").svg()
    assert "<circle" in alone and 'stroke-linejoin="round"' not in alone


def test_years_have_no_comma():
    assert "1786" in texts(sp.lines({"x": [1786, 1787], "y": [1, 2]}, "x", "y"))
    assert not any("," in s for s in texts(sp.lines({"x": [1700, 1780], "y": [1, 2]}, "x", "y")))


def test_dates_and_negative_values():
    sp.lines({"d": [date(2026, 1, 1), date(2026, 2, 1)], "y": [-1, 2]}, "d", "y").svg()
    sp.lines(pd.DataFrame({"d": pd.to_datetime(["2026-01-01", None, "2026-03-01"]), "y": [1, 2, 3]}), "d", "y").svg()
    sp.bars({"n": ["a", "b"], "v": [-5, 5]}, "n", "v").svg()
    sp.bars({"n": ["a", "b"], "v": [-5, -2]}, "n", "v").svg()
    sp.bars({"n": ["a"], "v": [0]}, "n", "v").svg()


def test_text_is_escaped_and_stays_inside():
    chart = sp.bars({"n": ["<b> & a very long label that never ends " * 3, "b"], "v": [1, 2]}, "n", "v", title="A < B & C " * 20)
    root = ET.fromstring(chart.svg())
    for e in root.iter("{http://www.w3.org/2000/svg}text"):
        if e.get("text-anchor") == "start":
            assert float(e.get("x")) + text_width(e.text, float(e.get("font-size"))) <= chart.width


def test_many_rows():
    big = {"n": [f"item {i}" for i in range(200)], "v": list(range(200))}
    with pytest.raises(ValueError, match="top="):
        sp.bars(big, "n", "v").svg()
    chart = sp.bars(big, "n", "v", top=10)
    assert "and 190 more" in texts(chart) and "item 199" in texts(chart)


@pytest.mark.parametrize("call, message", [
    (lambda: sp.bars([], "n", "v"), "empty"),
    (lambda: sp.bars(ROWS, "place", "nope"), "No column"),
    (lambda: sp.bars(ROWS, "out", "place"), "not a number"),
    (lambda: sp.bars(ROWS, "place", "out", highlight="Mars"), "highlight"),
    (lambda: sp.bars(ROWS, "place", "out", theme="gold"), "Unknown theme"),
    (lambda: sp.bars({"n": ["a"], **{c: [1] for c in "wxyz"}}, "n", list("wxyz")), "colours"),
    (lambda: sp.bars({"n": ["a"], "v": [float("nan")]}, "n", "v"), "missing"),
])
def test_errors_are_clear(call, message):
    with pytest.raises((ValueError, KeyError), match=message):
        call()


def test_motion_starts_empty_and_ends_complete():
    chart = sp.bars(ROWS, "place", ["out", "in"])
    assert "<polygon" not in chart.svg(0)
    assert chart.svg(chart.duration).count("<polygon") == 4


def test_helpers():
    assert nice_ticks(0, 100, 5) == [0, 20, 40, 60, 80, 100]
    assert [format_number(v) for v in (0, 0.5, 999, 1786, 304000, 2.5e6)] == ["0", "0.5", "999", "1,786", "304k", "2.5M"]
    assert fit("short", 10, 500) == "short" and fit("long " * 50, 10, 60).endswith("…")
    assert len(wrap("word " * 100, 20, 200)) == 3


def test_files(tmp_path):
    chart = sp.bars(ROWS, "place", ["out", "in"], size=(400, 400), scale=0.4, margin=30)
    assert chart.save(tmp_path / "a.png").read_bytes()[:4] == b"\x89PNG"
    assert chart.save(tmp_path / "a.gif", fps=5).read_bytes()[:3] == b"GIF"
    assert chart.save(tmp_path / "a.svg").stat().st_size > 1000
    with pytest.raises(ValueError, match="Cannot write"):
        chart.save(tmp_path / "a.pdf")


def test_readme_example():
    trade = {"place": ["Ireland", "Russia"], "exports": [304, 6], "imports": [194, 207]}
    assert "Łódź 東京" in texts(sp.bars({**trade, "place": ["Łódź 東京", "Russia"]}, "place", "exports"))
    chart = sp.bars(trade, "place", ["exports", "imports"], title="Scotland's trade in 1781", highlight="Russia")
    assert "Scotland's trade in 1781" in texts(chart)


def test_names_of_close_dots_do_not_disappear():
    close = {"x": [0, 5.4, 6.1, 6.9], "y": [80, 58.2, 56.8, 57.8], "n": ["Italy", "Rwanda", "Nigeria", "Afghanistan"]}
    chart = sp.dots(close, "x", "y", label="n", highlight=["Rwanda", "Nigeria", "Afghanistan"])
    assert {"Rwanda", "Nigeria", "Afghanistan"} <= set(texts(chart))


def test_highlighted_ribbon_is_on_top():
    chart = sp.lines({"x": [1, 2], "a": [1, 2], "b": [2, 1]}, "x", ["a", "b"], highlight="a")
    svg = chart.svg()
    assert svg.rindex(f'stroke="{chart.theme.series[0]}"') > svg.rindex(f'stroke="{chart.theme.series[1]}"')


@pytest.mark.parametrize("values", [[134, 110, 8, -14, -201], [-5, -900, -3, -2, -1], [5, 4, 3, 2, 1]])
@pytest.mark.parametrize("scale", [0.6, 1])
def test_names_keep_their_distance_from_bars_and_numbers(values, scale):
    names = ["America", "Ireland", "A very long name for one single row", "West Indies", "Russia"]
    chart = sp.bars({"n": names, "v": values}, "n", "v", scale=scale)
    root, ns = ET.fromstring(chart.svg()), "{http://www.w3.org/2000/svg}"
    left, right = [], []
    for e in root.iter(ns + "text"):
        x, wide = float(e.get("x")), text_width(e.text, float(e.get("font-size")))
        if x == chart.margin:
            left.append(x + wide)
        else:
            right.append(x - wide if e.get("text-anchor") == "end" else x)
    right += [float(q.split(",")[0]) for e in root.iter(ns + "polygon") for q in e.get("points").split()]
    assert min(right) - max(left) >= LABEL_GAP * scale - 1


def test_examples_of_the_readme_run(tmp_path, monkeypatch):
    readme = (Path(__file__).parent.parent / "README.md").read_text("utf-8")
    monkeypatch.chdir(tmp_path)
    code = "\n".join(re.findall(r"```python\n(.*?)```", readme, re.S))
    code = re.sub(r"^(sp\.\w+\(.*?\))$(?=\n\S|\n\n|\Z)", r"\1.svg()", code, flags=re.M | re.S)
    exec(code, {})
    assert {"visits.png", "small.png", "slow.gif"} <= {f.name for f in tmp_path.iterdir()}
    for picture in re.findall(r"\]\((docs/[^)]+)\)", readme):
        assert (Path(__file__).parent.parent / picture).exists()


def test_pictures_never_contact_a_server():
    links = re.findall(r"https?://[^\"' )]+", sp.bars(ROWS, "place", "out").svg())
    assert set(links) == {"http://www.w3.org/2000/svg"}  # the name of the SVG format, not a call


def test_font_licence_is_in_the_package():
    text = (Path(sp.__file__).parent / "fonts" / "OFL.txt").read_text("utf-8")
    assert "Bricolage Grotesque Project Authors" in text and "Version 1.1" in text


# ---- pie, rose, heat map, timeline

NS = "{http://www.w3.org/2000/svg}"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
GRID = {"day": ["Mon", "Tue"], "9": [1, 2], "10": [None, 5]}
STEPS = [{"n": "Build", "a": date(2027, 1, 4), "b": date(2027, 3, 1)}, {"n": "Launch", "a": date(2027, 3, 1), "b": date(2027, 3, 1)}]


def boxes(chart):
    """The place of every text: left, top, right, bottom."""
    out = []
    for e in ET.fromstring(chart.svg()).iter(NS + "text"):
        x, y, size = float(e.get("x")), float(e.get("y")), float(e.get("font-size"))
        wide = text_width(e.text, size)
        x -= {"middle": wide / 2, "end": wide}.get(e.get("text-anchor"), 0)
        out.append((x, y - 0.72 * size, x + wide, y, e.text))
    return out


def hard_charts(size, scale):
    long = "A very long name for one single piece of paper"
    o = {"size": size, "scale": scale, "title": "Title"}
    yield sp.pie({"n": [long, "b", "c", "d", "e"], "v": [96, 1, 1, 1, 1]}, "n", "v", **o)
    yield sp.pie({"n": [long, long + " 2"], "v": [1, 1]}, "n", "v", **o)
    yield sp.pie({"n": ["all"], "v": [1]}, "n", "v", **o)
    yield sp.rose({"n": MONTHS, "v": [1, 0, None, 1, 1, 1, 1, 1, 1, 1, 1, 90]}, "n", "v", value_labels="all", **o)
    yield sp.rose({"n": [str(i) for i in range(24)], "v": [i % 5 for i in range(24)]}, "n", "v", value_labels="all", **o)
    yield sp.rose({"n": [long, "b", "c"], "v": [1, 2, 3]}, "n", "v", value_labels="all", **o)
    yield sp.heat({"n": [long, "b"], **{f"column number {i}": [i, 1] for i in range(8)}}, "n",
                  [f"column number {i}" for i in range(8)], value_labels="all", **o)
    yield sp.heat({"n": list("abcdefgh"), **{f"2026-01-{i:02d}": range(8) for i in range(1, 32)}}, "n",
                  [f"2026-01-{i:02d}" for i in range(1, 32)], **o)
    yield sp.timeline(STEPS + [{"n": long, "a": date(2027, 1, 4), "b": None}], "n", "a", "b", **o)
    yield sp.timeline({"n": ["a", "b"], "a": [1700, 1701], "b": [1950, 1702]}, "n", "a", "b", **o)
    yield sp.timeline({"n": ["a"], "a": [5], "b": [5]}, "n", "a", "b", **o)


@pytest.mark.parametrize("size", ["square", "portrait", "reel", "wide", (700, 700)])
@pytest.mark.parametrize("scale", [0.8, 1])
def test_texts_stay_inside_and_never_touch(size, scale):
    for chart in hard_charts(size, scale):
        found = boxes(chart)
        for i, (x0, y0, x1, y1, words) in enumerate(found):
            assert x0 >= 0 and y0 >= 0 and x1 <= chart.width and y1 <= chart.height, words
            for u0, v0, u1, v1, other in found[i + 1:]:
                assert min(x1, u1) - max(x0, u0) <= -4 or min(y1, v1) - max(y0, v0) <= 1, (type(chart), words, other)


def test_new_charts_start_empty_and_end_complete():
    for chart, shape, count in ((sp.pie({"n": ["a", "b"], "v": [1, 2]}, "n", "v"), "path", 2),
                                (sp.rose({"n": MONTHS, "v": range(1, 13)}, "n", "v"), "path", 12),
                                (sp.heat(GRID, "day", ["9", "10"]), "polygon", 3),
                                (sp.timeline(STEPS, "n", "a", "b"), "polygon", 1)):
        body = lambda t: [e for e in ET.fromstring(chart.svg(t)).iter(NS + shape) if e.get("fill") and e.get("points", "M")]
        assert len(body(chart.duration)) - len(body(0)) == count
        seen = lambda t: re.findall(r'opacity="([\d.]+)"', chart.svg(t))
        assert seen(chart.duration) == seen(chart.duration + 1)


def test_the_area_of_the_rose_shows_the_value():
    svg = sp.rose({"n": ["a", "b", "c"], "v": [4, 1, 1]}, "n", "v").svg()
    radii = [float(r) for r in re.findall(r"A([\d.]+) [\d.]+ 0", svg)]
    assert radii[0] / radii[1] == pytest.approx(2, rel=0.01)


def test_pie_joins_the_small_slices():
    data = {"n": list("abcdefg"), "v": [40, 20, 10, 10, 10, 10, None]}
    with pytest.raises(ValueError, match="confetti"):
        sp.pie(data, "n", "v")
    found = texts(sp.pie(data, "n", "v", top=2))
    assert "Other" in found and found.count("40%") == 2 and "Not drawn: g (no data)" in found


def test_heat_map_scale_and_hole():
    chart = sp.heat(GRID, "day", ["9", "10"])
    assert [chart._shade(v) for v in (1, 2, 5)] == [0, 1, 4]
    assert "no data" in texts(chart)
    assert "no data" not in texts(sp.heat({"d": ["a"], "x": [1]}, "d", "x"))
    pivot = pd.DataFrame({"d": ["a", "a", "b"], "h": [9, 10, 9], "v": [1, 2, 3]}).pivot(index="d", columns="h", values="v")
    assert {"9", "10"} <= set(texts(sp.heat(pivot.reset_index(), "d", [9, 10])))


def test_timeline_dots_and_missing_ends():
    svg = sp.timeline(STEPS, "n", "a", "b").svg()
    assert svg.count("<circle") == 1
    assert "no data" in texts(sp.timeline(STEPS + [{"n": "x", "a": date(2027, 1, 1), "b": None}], "n", "a", "b"))


@pytest.mark.parametrize("call, message", [
    (lambda: sp.pie({"n": ["a", "b"], "v": [1, -2]}, "n", "v"), "negative"),
    (lambda: sp.rose({"n": ["a", "b"], "v": [1, 2]}, "n", "v"), "3 to 24"),
    (lambda: sp.pie({"n": ["a"], "v": [0]}, "n", "v"), "zero"),
    (lambda: sp.rose({"n": list("abc"), "v": [1, 2, 3]}, "n", "v", highlight="z"), "highlight"),
    (lambda: sp.heat(GRID, "day", ["9", "10"], highlight="Sun"), "highlight"),
    (lambda: sp.heat(GRID, "day", ["9", "10"], names=["x"]), "one name"),
    (lambda: sp.heat({"n": range(200), "v": range(200)}, "n", "v").svg(), "do not fit"),
    (lambda: sp.timeline({"n": ["a"], "a": [5], "b": [2]}, "n", "a", "b"), "ends before"),
    (lambda: sp.timeline({"n": ["a"], "a": [date(2027, 1, 1)], "b": [2]}, "n", "a", "b"), "both"),
    (lambda: sp.timeline({"n": ["a"], "a": [1], "b": [None]}, "n", "a", "b"), "start and an end"),
])
def test_errors_of_the_new_charts_are_clear(call, message):
    with pytest.raises(ValueError, match=message):
        call()


def test_months_and_years_are_whole_numbers():
    found = texts(sp.lines({"m": list(range(1, 13)), "v": range(12)}, "m", "v", y_axis=False))
    assert found == [str(m) for m in range(1, 13)]
    assert nice_ticks(1, 12, 5, whole=True) == [5, 10]
    assert all(v % 1 == 0 for high in range(1, 300) for v in nice_ticks(0, high, 5, whole=True))
    assert "0.5" in texts(sp.dots({"x": [0, 0.5, 1.2], "y": [1, 2, 3]}, "x", "y"))


def test_dates_follow_the_calendar():
    start = date(2026, 12, 20).toordinal()
    marks = lambda days: [m for _, m in date_ticks(start, start + days)]
    assert marks(3) == ["20 Dec 2026", "21 Dec", "22 Dec", "23 Dec"]
    assert marks(100) == ["Jan 2027", "Feb", "Mar"]
    assert marks(4000)[0] == "2028"
    for days in range(0, 5000, 7):
        assert 1 <= len(marks(days)) <= 6
