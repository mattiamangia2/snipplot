# chartzero

You give it a table, you choose one of three charts, and it returns a picture or an animation in cut paper.

![Scotland's trade in 1781](docs/bars.png)

> Early version (0.1). The function names could still change.

**Contents:** [Install](#install) · [Your first chart](#your-first-chart) · [Choose the chart](#choose-the-chart) · [All the options](#all-the-options) · [Colours](#colours) · [Save](#save) · [Difficult data](#difficult-data) · [Limits](#limits)

## Install

The library is not on PyPI yet. Download this repo, open a terminal in its folder and run:

```bash
pip install ".[image]"
```

You need Python 3.10 or newer. Without `[image]` the library has no dependencies, but it saves only SVG files.

## Your first chart

```python
import chartzero as cz

# 1. The table: one list for each column
data = {
    "city": ["Milan", "Paris", "Lille"],
    "visits": [120, 95, 40],
}

# 2. The chart: the table, the column with the names, the column with the numbers
chart = cz.bars(data, "city", "visits", title="Visits by city", theme="cream", highlight="Paris")

# 3. The file
chart.save("visits.png")
```

![Visits by city, with Paris highlighted](docs/first.png)

The table can also be a list of dicts, or a pandas or polars DataFrame. In a Jupyter notebook, write `chart` on the last line of a cell to see it.

## Choose the chart

| Your question | Chart | Example |
| --- | --- | --- |
| Which category is bigger? | `cz.bars(data, label, values)` | Visits by city |
| How does it change through time? | `cz.lines(data, x, y)` | Visits by month |
| Do two numbers move together? | `cz.dots(data, x, y)` | Price and sales for each product |

### Bars

Give more than one column of numbers to compare them side by side.

```python
trade = {
    "place": ["Ireland", "Russia", "America"],
    "exports": [304, 6, 182],
    "imports": [194, 207, 48],
}

cz.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], title="Scotland's trade in 1781")
```

### Lines

`x` can have numbers or dates. Each column in `y` becomes one paper ribbon.

```python
visits = {
    "month": [1, 2, 3, 4, 5, 6, 7, 8],
    "paper": [3, 5, 4, None, 8, 9, 12, 11],   # one month is missing
    "screen": [9, 8, 8, 7, 7, 5, 4, 4],
}

cz.lines(visits, "month", ["paper", "screen"], names=["Paper", "Screen"], theme="pink",
         title="A missing month cuts the ribbon")
```

![Two ribbons, one with a missing month](docs/lines.png)

### Dots

Each row becomes one dot. With `label`, the dots can have a name.

```python
cz.dots(trade, "exports", "imports", label="place", highlight="Russia", theme="coral")
```

With all 17 places of the original data, and four of them highlighted:

![Each dot is one place](docs/dots.png)

## All the options

### For every chart

| Option | What it does | Default |
| --- | --- | --- |
| `title`, `subtitle`, `source` | The text above and below the chart | no text |
| `theme` | The colours: `"blue"`, `"cream"`, `"pink"`, `"coral"` or [your own](#colours) | `"blue"` |
| `size` | `"square"` 1080 × 1080, `"portrait"` 1080 × 1350, `"reel"` 1080 × 1920, `"wide"` 1600 × 900, or `(width, height)` | `"square"` |
| `highlight` | One name, or a list of names, to keep strong. The others fade | nothing |
| `margin` | Empty space around the chart, in pixels | `80` |
| `scale` | Size of the text and the shapes. `1.2` makes them 20% bigger | `1.0` |

The `"reel"` size leaves the top and the bottom empty, because Instagram covers them with its own text and buttons.

### Only for bars

| Option | What it does | Default |
| --- | --- | --- |
| `sort` | `True` puts the biggest first, `False` keeps the order of the table | `True` |
| `top` | Draws only the first rows after sorting and writes how many are left out | all the rows |
| `value_labels` | Numbers next to the bars: `"all"`, `"max"` or `"none"` | `"all"` |
| `number_format` | A function that writes the number | `304000` becomes `304k` |
| `names` | Nicer names for the columns, used in the legend | the column names |

### Only for lines

| Option | What it does | Default |
| --- | --- | --- |
| `names` | Nicer names for the ribbons | the column names |
| `zero` | `True` starts the vertical axis from zero | `False` |
| `y_axis` | `False` hides the numbers of the vertical axis | `True` |
| `x_format`, `y_format` | Functions that write the numbers of the axes | automatic |

### Only for dots

| Option | What it does | Default |
| --- | --- | --- |
| `label` | The column with the names of the dots. `highlight` needs it | no names |
| `y_axis` | `False` hides the numbers of the vertical axis | `True` |
| `x_format`, `y_format` | Functions that write the numbers of the axes | automatic |

With 12 dots or fewer, every dot shows its name if there is space. With more dots, only the highlighted ones do.

### Write the numbers your way

```python
cz.bars(data, "city", "visits", number_format=lambda v: f"{v:.0f} visits")
```

## Colours

| `blue` | `cream` | `pink` | `coral` |
| --- | --- | --- | --- |
| ![blue](docs/theme-blue.png) | ![cream](docs/theme-cream.png) | ![pink](docs/theme-pink.png) | ![coral](docs/theme-coral.png) |

You can also make your own theme:

```python
forest = cz.Theme(
    background="#0B3D2E",            # the big sheet of paper
    ink="#FFFFFF",                   # the text
    series=("#FFB400", "#7FD1AE"),   # one colour for each column of numbers
)

cz.bars(trade, "place", ["exports", "imports"], theme=forest)
```

## Save

The end of the file name decides the type.

| File | What you get | What it needs |
| --- | --- | --- |
| `chart.save("a.svg")` | A picture that stays sharp at every size | nothing |
| `chart.save("a.png")` | A picture for slides and posts | `[image]` |
| `chart.save("a.gif")` | The paper lands piece by piece | `[image]` |
| `chart.save("a.mp4")` | The same animation as a video | `[image]` and [ffmpeg](https://ffmpeg.org) |

```python
chart.save("small.png", scale=0.5)             # half the size
chart.save("slow.gif", fps=10, hold=3, scale=0.5)  # 10 frames per second, 3 seconds on the final picture
```

## Difficult data

- **Missing values** stay visible: a bar says "no data", a line is cut, and dots are counted in a note.
- **Bars always start from zero**, also with negative numbers.
- **The names of the bars have their own column**, with a minimum distance from bars and numbers. Long names go on two lines when there is space, then they are shortened with "…".
- **When something is wrong**, the error says what to do. For example: `200 rows do not fit. Use top= to keep the biggest, or a taller size.`

## Limits

- Three charts: horizontal bars, lines and dots.
- Three series for each chart with the ready themes, so the colours stay easy to distinguish.
- You can't change the font, the position of the legend, the thickness of bars and lines, or the strength of the paper effect.

## Work on the library

```bash
pip install -e ".[dev]"
pytest                       # also runs the Python examples of this page
python examples/gallery.py   # draws the pictures of this page
```

## Licence

The code is MIT. The font, [Bricolage Grotesque](https://github.com/ateliertriay/bricolage), has its own [Open Font License](src/chartzero/fonts/OFL.txt). The pictures you make are yours. Every part that comes from other people is listed in [THIRD_PARTY.md](https://github.com/mattiamangia2/chartzero/blob/main/THIRD_PARTY.md).

The Scotland numbers come from William Playfair's bar chart of 1786. They are measured on a scan of the original, so they are approximate. The other numbers on this page are invented.
