"""Draws the landing page's chart in each look, to docs/public/landing/. Run by hand after a look changes."""
import io
from pathlib import Path

import pandas as pd
from PIL import Image

from notecharts import bar
from notecharts.themes import THEMES

folder = Path(__file__).parents[1] / "docs/public/landing"
days = pd.read_csv("https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv", parse_dates=["date"])
days = days[days["date"].dt.year == 2015]
days["month"] = days["date"].dt.strftime("%b")
order = list(dict.fromkeys(days["month"]))
sky = days.groupby(["month", "weather"]).size().reset_index(name="days")
sky = sky.sort_values("month", key=lambda m: m.map(order.index))
for look in THEMES:
    chart = bar(sky, "month", "days", group="weather", stack=True, theme=look, width=880, height=560,
                title="Seattle's weather in 2015, days a month", options={"toolbox": {"show": False}})
    picture = Image.open(io.BytesIO(chart.to_image("png"))).convert("RGB")
    picture.save(folder / f"{look}.avif", quality=62)
    print(look, picture.size, (folder / f"{look}.avif").stat().st_size)
