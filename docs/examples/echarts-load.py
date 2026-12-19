# title: Keep each day of 2015
# data: seattle-weather
# guide: /docs/echarts-examples
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
days = weather[weather["date"].dt.year == 2015][["date", "temp_max"]]
days
