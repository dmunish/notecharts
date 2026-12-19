# title: Average by month to see the seasons
# data: seattle-weather
# guide: /docs/quickstart
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
monthly = (weather.resample("MS", on="date")[["temp_max", "temp_min"]]
           .mean().round(1).reset_index())

line(monthly, x="date", y="temp_max")
