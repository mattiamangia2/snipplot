"""Draws the pictures of the README. Run it from the main folder: python examples/gallery.py"""

import csv
from datetime import date
from pathlib import Path

import snipplot as sp

here = Path(__file__).parent
out = here.parent / "docs"
trade = list(csv.DictReader(open(here / "scotland_1781.csv", encoding="utf-8")))
source = "Playfair, 1786. Thousands of pounds, measured on the original chart."

sp.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], top=5, value_labels="max",
        title="Scotland's trade in 1781", source=source).save(out / "bars.png", scale=0.6)
sp.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], highlight="Russia", size="portrait",
        theme="cream", title="Scotland buys most from Russia", source=source).save(out / "bars-highlight.png", scale=0.6)
sp.dots(trade, "exports", "imports", label="place", highlight=["Ireland", "Russia", "America", "West Indies"],
        theme="coral", title="Who sells, who buys", source=source).save(out / "dots.png", scale=0.6)
# Invented numbers, with one missing month on purpose.
visits = {"month": [1, 2, 3, 4, 5, 6, 7, 8], "Paper": [3, 5, 4, None, 8, 9, 12, 11], "Screen": [9, 8, 8, 7, 7, 5, 4, 4]}
sp.lines(visits, "month", ["Paper", "Screen"], theme="pink", title="A missing month cuts the ribbon",
         source="Invented numbers.").save(out / "lines.png", scale=0.6)

cities = {"city": ["Milan", "Paris", "Lille"], "visits": [120, 95, 40]}
sp.bars(cities, "city", "visits", title="Visits by city", theme="cream", highlight="Paris",
        size=(1080, 760)).save(out / "first.png", scale=0.6)
day = {"what": ["Bugs", "Meetings", "Coffee"], "hours": [4.4, 2.4, 1.2]}
sp.pie(day, "what", "hours", theme="cream", title="Where the day goes", source="Invented numbers.").save(out / "pie.png", scale=0.6)
rain = {"month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "umbrellas": [90, 70, 65, 50, 40, 25, 12, 15, 45, 80, 120, 105]}
sp.rose(rain, "month", "umbrellas", highlight="Nov", theme="coral", title="Forgotten umbrellas",
        source="Invented numbers.").save(out / "rose.png", scale=0.6)
panic = {"day": ["Mon", "Tue", "Wed", "Thu", "Fri"], "9": [3, 1, 1, 0, 1], "11": [2, 1, 2, 1, 1],
         "14": [2, 1, None, 1, 2], "16": [1, 1, 2, 2, 3], "18": [1, 1, 1, 2, 5]}
sp.heat(panic, "day", ["9", "11", "14", "16", "18"], names=["9:00", "11:00", "14:00", "16:00", "18:00"],
        title="When the server panics", source="Invented numbers.").save(out / "heat.png", scale=0.6)
project = [("Idea", date(2027, 1, 4), date(2027, 1, 18)), ("Design", date(2027, 1, 11), date(2027, 2, 8)),
           ("Build", date(2027, 2, 1), date(2027, 4, 12)), ("Test", date(2027, 4, 9), date(2027, 4, 12)),
           ("Panic", date(2027, 4, 12), date(2027, 4, 30)), ("Launch", date(2027, 4, 30), date(2027, 4, 30))]
sp.timeline([dict(zip(("step", "start", "end"), row)) for row in project], "step", "start", "end", highlight="Panic",
            theme="pink", title="A normal project", source="Invented dates.").save(out / "timeline.png", scale=0.6)
for theme in sp.THEMES:
    sp.bars({"n": ["A", "B", "C"], "x": [9, 6, 4], "y": [5, 8, 2], "z": [3, 4, 6]}, "n", ["x", "y", "z"], theme=theme,
            value_labels="none", size=(600, 560), margin=50).save(out / f"theme-{theme}.png", scale=0.6)
