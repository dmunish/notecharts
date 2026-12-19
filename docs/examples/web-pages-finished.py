# title: Seattle's daily rainfall, for a web page
# data: seattle-weather
# guide: /docs/web-pages
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
rain = (weather.resample("MS", on="date")["precipitation"].sum().round().reset_index())
# ---
chart = bar(rain, x="date", y="precipitation", title="Seattle, rain per month",
            width="100%", height=400, options={"yAxis": {"name": "mm"}})
chart
