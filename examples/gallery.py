"""Draws the pictures of the README. Run it from the main folder: python examples/gallery.py"""

import csv
from pathlib import Path

import chartzero as cz

here = Path(__file__).parent
out = here.parent / "docs"
trade = list(csv.DictReader(open(here / "scotland_1781.csv", encoding="utf-8")))
source = "Playfair, 1786. Thousands of pounds, measured on the original chart."

cz.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], top=5, value_labels="max",
        title="Scotland's trade in 1781", source=source).save(out / "bars.png", scale=0.6)
cz.bars(trade, "place", ["exports", "imports"], names=["Exports", "Imports"], highlight="Russia", size="portrait",
        theme="cream", title="Scotland buys most from Russia", source=source).save(out / "bars-highlight.png", scale=0.6)
cz.dots(trade, "exports", "imports", label="place", highlight=["Ireland", "Russia", "America", "West Indies"],
        theme="coral", title="Who sells, who buys", source=source).save(out / "dots.png", scale=0.6)
# Invented numbers, with one missing month on purpose.
visits = {"month": [1, 2, 3, 4, 5, 6, 7, 8], "Paper": [3, 5, 4, None, 8, 9, 12, 11], "Screen": [9, 8, 8, 7, 7, 5, 4, 4]}
cz.lines(visits, "month", ["Paper", "Screen"], theme="pink", title="A missing month cuts the ribbon",
         source="Invented numbers.").save(out / "lines.png", scale=0.6)

cities = {"city": ["Milan", "Paris", "Lille"], "visits": [120, 95, 40]}
cz.bars(cities, "city", "visits", title="Visits by city", theme="cream", highlight="Paris",
        size=(1080, 760)).save(out / "first.png", scale=0.6)
for theme in cz.THEMES:
    cz.bars({"n": ["A", "B", "C"], "x": [9, 6, 4], "y": [5, 8, 2], "z": [3, 4, 6]}, "n", ["x", "y", "z"], theme=theme,
            value_labels="none", size=(600, 560), margin=50).save(out / f"theme-{theme}.png", scale=0.6)
