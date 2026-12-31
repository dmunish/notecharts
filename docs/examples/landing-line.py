# title: Seattle's highs and lows, by month
# data: seattle-weather
# guide: /docs/line-charts
# table: monthly
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
monthly = (weather.resample("MS", on="date")[["temp_max", "temp_min"]]
           .mean().round(1).reset_index())

line(monthly, x="date", y={"High": "temp_max", "Low": "temp_min"},
     title="Seattle, monthly mean temperature (°C)")
