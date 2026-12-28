# chartzero

Charts made of cut paper. You give it a table, it gives you bars, lines or dots as SVG, PNG, GIF or MP4.

![Scotland's trade in 1781](docs/bars.png)

> Early version (0.1). The function names could still change.

## Install

The library is not on PyPI yet. From a copy of this repo:

```bash
pip install ".[image]"
```

The core has no dependencies and writes SVG. The `image` extra adds PNG, GIF and MP4. MP4 also needs `ffmpeg` on your computer.

## Use it

```python
import chartzero as cz

trade = {
    "place": ["Ireland", "Russia", "America"],
    "exports": [304, 6, 182],
    "imports": [194, 207, 48],
}

chart = cz.bars(trade, "place", ["exports", "imports"], title="Scotland's trade in 1781", highlight="Russia")
chart.save("trade.png")
chart.save("trade.gif")   # the bars land one after the other
```

The table can be a dict of columns, a list of dicts, or a pandas or polars DataFrame. In a notebook, the chart shows itself.

| Function | When to use it |
| --- | --- |
| `cz.bars(data, label, values)` | Compare places or categories at one moment |
| `cz.lines(data, x, y)` | Show how numbers change through time |
| `cz.dots(data, x, y, label=...)` | Compare two numbers for each row |

Options for every chart: `title`, `subtitle`, `source`, `theme` (`blue`, `pink`, `coral`, `cream`) and `size` (`square`, `portrait`, `reel`, `wide`, or `(width, height)`).

## What it does with difficult data

- **Missing values** are visible: a bar says "no data", a line is cut, and dots are counted in a note.
- **Bars start from zero**, always.
- **Too many rows:** `top=10` keeps the biggest ones and writes how many are left out.
- **More than three series:** it stops and asks you to split the chart, because the colours would be hard to tell apart.

| | |
| --- | --- |
| ![Lines](docs/lines.png) | ![Dots](docs/dots.png) |

## Work on it

```bash
pip install -e ".[dev]"
pytest
python examples/gallery.py
```

## Licence

The code is MIT. The font, [Bricolage Grotesque](https://github.com/ateliertriay/bricolage), has its own [Open Font License](src/chartzero/fonts/OFL.txt).

The Scotland numbers come from William Playfair's bar chart of 1786. They are measured on a scan of the original, so they are approximate.
