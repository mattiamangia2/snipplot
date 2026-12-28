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
