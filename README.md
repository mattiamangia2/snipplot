# snipplot

You give it a table, you choose one of seven charts, and it returns a picture or an animation in cut paper.

![Scotland's trade in 1781](docs/bars.png)

> Early version (0.2). The function names could still change.

**Contents:** [Install](#install) · [Your first chart](#your-first-chart) · [Choose the chart](#choose-the-chart) · [All the options](#all-the-options) · [Colours](#colours) · [Save](#save) · [Difficult data](#difficult-data) · [Limits](#limits)

## Install

```bash
pip install "snipplot[image]"
```

You need Python 3.10 or newer. Without `[image]` the library has no dependencies, but it saves only SVG files.

## Your first chart

```python
import snipplot as sp

# 1. The table: one list for each column
data = {
    "city": ["Milan", "Paris", "Lille"],
    "visits": [120, 95, 40],
}

# 2. The chart: the table, the column with the names, the column with the numbers
chart = sp.bars(data, "city", "visits", title="Visits by city", theme="cream", highlight="Paris")

# 3. The file
chart.save("visits.png")
```

![Visits by city, with Paris highlighted](docs/first.png)

The table can also be a list of dicts, or a pandas or polars DataFrame. In a Jupyter notebook, write `chart` on the last line of a cell to see it.

## Choose the chart

| Your question | Chart | Example |
| --- | --- | --- |
| Which category is bigger? | `sp.bars(data, label, values)` | Visits by city |
| How does it change through time? | `sp.lines(data, x, y)` | Visits by month |
| Do two numbers move together? | `sp.dots(data, x, y)` | Price and sales for each product |
| How is one whole divided? | `sp.pie(data, label, values)` | Hours of one day |
| What happens around a cycle? | `sp.rose(data, label, values)` | Umbrellas by month |
| When, or where, is it strongest? | `sp.heat(data, label, values)` | Errors by day and hour |
| When does each thing start and end? | `sp.timeline(data, label, start, end)` | The steps of a project |

### Bars

Give more than one column of numbers to compare them side by side.

```python
trade = {
    "place": ["Ireland", "Russia", "America"],
    "exports": [304, 6, 182],
    "imports": [194, 207, 48],
}

sp.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], title="Scotland's trade in 1781")
```

### Lines

`x` can have numbers or dates. Each column in `y` becomes one paper ribbon.

```python
visits = {
    "month": [1, 2, 3, 4, 5, 6, 7, 8],
    "paper": [3, 5, 4, None, 8, 9, 12, 11],   # one month is missing
    "screen": [9, 8, 8, 7, 7, 5, 4, 4],
}

sp.lines(visits, "month", ["paper", "screen"], names=["Paper", "Screen"], theme="pink",
         title="A missing month cuts the ribbon")
```

![Two ribbons, one with a missing month](docs/lines.png)

### Dots

Each row becomes one dot. With `label`, the dots can have a name.

```python
sp.dots(trade, "exports", "imports", label="place", highlight="Russia", theme="coral")
```

With all 17 places of the original data, and four of them highlighted:

![Each dot is one place](docs/dots.png)

### Pie

Five slices at most. With more rows, `top=4` keeps the four biggest and puts the others together in "Other".

```python
day = {"what": ["Bugs", "Meetings", "Coffee"], "hours": [4.4, 2.4, 1.2]}

sp.pie(day, "what", "hours", theme="cream", title="Where the day goes")
```

![Three slices with their percentages](docs/pie.png)

### Rose

One wedge for each row, in the order of the table, clockwise from the top. The **area** shows the value: a double value has a double area, not a double length.

```python
rain = {
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "umbrellas": [90, 70, 65, 50, 40, 25, 12, 15, 45, 80, 120, 105],
}

sp.rose(rain, "month", "umbrellas", highlight="Nov", theme="coral", title="Forgotten umbrellas")
```

![Twelve wedges, November is the biggest](docs/rose.png)

### Heat map

One row for each row of the table, one column for each name in `values`. The colours go in five equal steps from the lowest to the highest number.

```python
panic = {
    "day": ["Mon", "Tue", "Wed", "Thu", "Fri"],
    "9": [3, 1, 1, 0, 1],
    "14": [2, 1, None, 1, 2],   # Wednesday is missing
    "18": [1, 1, 1, 2, 5],
}

sp.heat(panic, "day", ["9", "14", "18"], names=["9:00", "14:00", "18:00"], title="When the server panics")
```

![A grid of five days, Friday evening is the darkest](docs/heat.png)

If your pandas table has one row for each cell, change its shape first with `df.pivot(index="day", columns="hour", values="errors").reset_index()`.

### Timeline

One strip for each row. `start` and `end` can be dates or numbers, for example years. When they are equal, the strip becomes a dot.

```python
from datetime import date

project = [
    {"step": "Build", "start": date(2027, 2, 1), "end": date(2027, 4, 12)},
    {"step": "Test", "start": date(2027, 4, 9), "end": date(2027, 4, 12)},
    {"step": "Panic", "start": date(2027, 4, 12), "end": date(2027, 4, 30)},
]

sp.timeline(project, "step", "start", "end", highlight="Panic", theme="pink", title="A normal project")
```

![Six steps of a project, Panic is highlighted](docs/timeline.png)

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

### Only for pie, rose, heat map and timeline

| Option | Charts | What it does | Default |
| --- | --- | --- | --- |
| `sort` | pie | `True` puts the biggest slice first | `True` |
| `sort` | timeline | `True` puts the first to start on top | `False` |
| `top` | pie | Keeps the biggest slices and joins the others in "Other" | all the rows |
| `value_labels` | rose | Numbers next to the names: `"all"`, `"max"` or `"none"` | `"max"` |
| `value_labels` | heat map | Numbers inside the cells: `"all"` or `"none"` | `"none"` |
| `number_format` | pie, rose, heat map | A function that writes the number. The pie gives it your value, not the percentage | automatic |
| `names` | heat map | Nicer names for the columns | the column names |
| `x_format` | timeline | A function that writes the numbers of the axis | automatic |

### Write the numbers your way

```python
sp.bars(data, "city", "visits", number_format=lambda v: f"{v:.0f} visits")
```

## Colours

| `blue` | `cream` | `pink` | `coral` |
| --- | --- | --- | --- |
| ![blue](docs/theme-blue.png) | ![cream](docs/theme-cream.png) | ![pink](docs/theme-pink.png) | ![coral](docs/theme-coral.png) |

You can also make your own theme:

```python
forest = sp.Theme(
    background="#0B3D2E",            # the big sheet of paper
    ink="#FFFFFF",                   # the text
    series=("#FFB400", "#7FD1AE"),   # one colour for each column of numbers
    ramp=("#DDF3E8", "#7FD1AE", "#FFB400"),  # optional, only for heat maps: from low to high
)

sp.bars(trade, "place", ["exports", "imports"], theme=forest)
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

- **Missing values** stay visible: a bar says "no data", a line is cut, a cell of the heat map is empty, and a note counts the dots or names the slices that are not there.
- **Bars always start from zero**, also with negative numbers.
- **The names of the bars have their own column**, with a minimum distance from bars and numbers. Long names go on two lines when there is space, then they are shortened with "…".
- **A circle can't show negative numbers**, so pie and rose stop with an error.
- **When something is wrong**, the error says what to do. For example: `200 rows do not fit. Use top= to keep the biggest, or a taller size.`

## Limits

- Seven charts: horizontal bars, lines, dots, pie, rose, heat map and timeline.
- Five slices in a pie, and from 3 to 24 wedges in a rose.
- Three series for each chart with the ready themes, so the colours stay easy to distinguish.
- You can't change the font, the position of the legend, the thickness of bars and lines, or the strength of the paper effect.

## Work on the library

```bash
pip install -e ".[dev]"
pytest                       # also runs the Python examples of this page
python examples/gallery.py   # draws the pictures of this page
```

## Licence

The code is MIT. The font, [Bricolage Grotesque](https://github.com/ateliertriay/bricolage), has its own [Open Font License](src/snipplot/fonts/OFL.txt). The pictures you make are yours. Every part that comes from other people is listed in [THIRD_PARTY.md](https://github.com/mattiamangia2/snipplot/blob/main/THIRD_PARTY.md).

The Scotland numbers come from William Playfair's bar chart of 1786. They are measured on a scan of the original, so they are approximate. The other numbers on this page are invented.
