# title: Draw the daily highs
# data: seattle-weather
# guide: /docs/quickstart
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
from notecharts import line

line(weather, x="date", y="temp_max")
