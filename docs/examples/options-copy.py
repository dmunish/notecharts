# title: Make a changed copy
# data: seattle-weather
# guide: /docs/options
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
monthly = (weather.resample("MS", on="date")[["temp_max", "temp_min"]]
           .mean().round(1).reset_index())
# ---
chart = line(monthly, x="date", y={"High": "temp_max", "Low": "temp_min"},
             title="Seattle, monthly mean temperature")
for_slides = chart.with_options({"yAxis": {"name": "°C"}}, theme="ink")
for_slides
