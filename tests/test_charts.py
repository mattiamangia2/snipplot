import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import chartzero as cz
from chartzero.charts import LABEL_GAP
from chartzero.data import format_number, nice_ticks
from chartzero.paper import fit, text_width, wrap

ROWS = [{"place": "Ireland", "out": 304, "in": 194}, {"place": "Russia", "out": 6, "in": 207}]


def texts(chart, t=None):
    return [e.text for e in ET.fromstring(chart.svg(t)).iter("{http://www.w3.org/2000/svg}text")]


def test_same_picture_from_every_kind_of_table():
    columns = {k: [r[k] for r in ROWS] for k in ROWS[0]}
    pictures = {cz.bars(d, "place", ["out", "in"]).svg() for d in (ROWS, columns, pd.DataFrame(ROWS))}
    assert len(pictures) == 1


def test_bars_are_proportional():
    svg = cz.bars({"n": ["a", "b"], "v": [100, 50]}, "n", "v").svg()
    widths = []
    for e in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}polygon"):
        xs = [float(q.split(",")[0]) for q in e.get("points").split()]
        widths.append(max(xs) - min(xs))
    assert widths[0] / widths[1] == pytest.approx(2, rel=0.01)


def test_missing_values_are_visible():
    chart = cz.bars({"n": ["a", "b"], "v": [3, None]}, "n", "v")
    assert "no data" in texts(chart)
    dots = cz.dots({"a": [1, 2, None], "b": [1, 2, 3]}, "a", "b")
    assert any("1 without data" in s for s in texts(dots))


def test_a_hole_cuts_the_line_and_one_point_is_a_dot():
    svg = cz.lines({"x": [1, 2, 3, 4, 5], "y": [1, 2, None, 4, 5]}, "x", "y").svg()
    assert svg.count('stroke-linejoin="round"') == 2
    alone = cz.lines({"x": [1781], "y": [5]}, "x", "y").svg()
    assert "<circle" in alone and 'stroke-linejoin="round"' not in alone


def test_years_have_no_comma():
    assert "1786" in texts(cz.lines({"x": [1786, 1787], "y": [1, 2]}, "x", "y"))
    assert not any("," in s for s in texts(cz.lines({"x": [1700, 1780], "y": [1, 2]}, "x", "y")))


def test_dates_and_negative_values():
    cz.lines({"d": [date(2026, 1, 1), date(2026, 2, 1)], "y": [-1, 2]}, "d", "y").svg()
    cz.lines(pd.DataFrame({"d": pd.to_datetime(["2026-01-01", None, "2026-03-01"]), "y": [1, 2, 3]}), "d", "y").svg()
    cz.bars({"n": ["a", "b"], "v": [-5, 5]}, "n", "v").svg()
    cz.bars({"n": ["a", "b"], "v": [-5, -2]}, "n", "v").svg()
    cz.bars({"n": ["a"], "v": [0]}, "n", "v").svg()


def test_text_is_escaped_and_stays_inside():
    chart = cz.bars({"n": ["<b> & a very long label that never ends " * 3, "b"], "v": [1, 2]}, "n", "v", title="A < B & C " * 20)
    root = ET.fromstring(chart.svg())
    for e in root.iter("{http://www.w3.org/2000/svg}text"):
        if e.get("text-anchor") == "start":
            assert float(e.get("x")) + text_width(e.text, float(e.get("font-size"))) <= chart.width


def test_many_rows():
    big = {"n": [f"item {i}" for i in range(200)], "v": list(range(200))}
    with pytest.raises(ValueError, match="top="):
        cz.bars(big, "n", "v").svg()
    chart = cz.bars(big, "n", "v", top=10)
    assert "and 190 more" in texts(chart) and "item 199" in texts(chart)


@pytest.mark.parametrize("call, message", [
    (lambda: cz.bars([], "n", "v"), "empty"),
    (lambda: cz.bars(ROWS, "place", "nope"), "No column"),
    (lambda: cz.bars(ROWS, "out", "place"), "not a number"),
    (lambda: cz.bars(ROWS, "place", "out", highlight="Mars"), "highlight"),
    (lambda: cz.bars(ROWS, "place", "out", theme="gold"), "Unknown theme"),
    (lambda: cz.bars({"n": ["a"], **{c: [1] for c in "wxyz"}}, "n", list("wxyz")), "colours"),
    (lambda: cz.bars({"n": ["a"], "v": [float("nan")]}, "n", "v"), "missing"),
])
def test_errors_are_clear(call, message):
    with pytest.raises((ValueError, KeyError), match=message):
        call()


def test_motion_starts_empty_and_ends_complete():
    chart = cz.bars(ROWS, "place", ["out", "in"])
    assert "<polygon" not in chart.svg(0)
    assert chart.svg(chart.duration).count("<polygon") == 4


def test_helpers():
    assert nice_ticks(0, 100, 5) == [0, 20, 40, 60, 80, 100]
    assert [format_number(v) for v in (0, 0.5, 999, 1786, 304000, 2.5e6)] == ["0", "0.5", "999", "1,786", "304k", "2.5M"]
    assert fit("short", 10, 500) == "short" and fit("long " * 50, 10, 60).endswith("…")
    assert len(wrap("word " * 100, 20, 200)) == 3


def test_files(tmp_path):
    chart = cz.bars(ROWS, "place", ["out", "in"], size=(400, 400), scale=0.4, margin=30)
    assert chart.save(tmp_path / "a.png").read_bytes()[:4] == b"\x89PNG"
    assert chart.save(tmp_path / "a.gif", fps=5).read_bytes()[:3] == b"GIF"
    assert chart.save(tmp_path / "a.svg").stat().st_size > 1000
    with pytest.raises(ValueError, match="Cannot write"):
        chart.save(tmp_path / "a.pdf")


def test_readme_example():
    trade = {"place": ["Ireland", "Russia"], "exports": [304, 6], "imports": [194, 207]}
    assert "Łódź 東京" in texts(cz.bars({**trade, "place": ["Łódź 東京", "Russia"]}, "place", "exports"))
    chart = cz.bars(trade, "place", ["exports", "imports"], title="Scotland's trade in 1781", highlight="Russia")
    assert "Scotland's trade in 1781" in texts(chart)


def test_names_of_close_dots_do_not_disappear():
    close = {"x": [0, 5.4, 6.1, 6.9], "y": [80, 58.2, 56.8, 57.8], "n": ["Italy", "Rwanda", "Nigeria", "Afghanistan"]}
    chart = cz.dots(close, "x", "y", label="n", highlight=["Rwanda", "Nigeria", "Afghanistan"])
    assert {"Rwanda", "Nigeria", "Afghanistan"} <= set(texts(chart))


def test_highlighted_ribbon_is_on_top():
    chart = cz.lines({"x": [1, 2], "a": [1, 2], "b": [2, 1]}, "x", ["a", "b"], highlight="a")
    svg = chart.svg()
    assert svg.rindex(f'stroke="{chart.theme.series[0]}"') > svg.rindex(f'stroke="{chart.theme.series[1]}"')


@pytest.mark.parametrize("values", [[134, 110, 8, -14, -201], [-5, -900, -3, -2, -1], [5, 4, 3, 2, 1]])
@pytest.mark.parametrize("scale", [0.6, 1])
def test_names_keep_their_distance_from_bars_and_numbers(values, scale):
    names = ["America", "Ireland", "A very long name for one single row", "West Indies", "Russia"]
    chart = cz.bars({"n": names, "v": values}, "n", "v", scale=scale)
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
    code = re.sub(r"^(cz\.\w+\(.*?\))$(?=\n\S|\n\n|\Z)", r"\1.svg()", code, flags=re.M | re.S)
    exec(code, {})
    assert {"visits.png", "small.png", "slow.gif"} <= {f.name for f in tmp_path.iterdir()}
    for picture in re.findall(r"\]\((docs/[^)]+)\)", readme):
        assert (Path(__file__).parent.parent / picture).exists()


def test_pictures_never_contact_a_server():
    links = re.findall(r"https?://[^\"' )]+", cz.bars(ROWS, "place", "out").svg())
    assert set(links) == {"http://www.w3.org/2000/svg"}  # the name of the SVG format, not a call


def test_font_licence_is_in_the_package():
    text = (Path(cz.__file__).parent / "fonts" / "OFL.txt").read_text("utf-8")
    assert "Bricolage Grotesque Project Authors" in text and "Version 1.1" in text
