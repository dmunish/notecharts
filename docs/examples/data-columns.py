# title: Name the columns to draw
# data: seattle-weather
# guide: /docs/data
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
line(weather, x="date", y="temp_max")
