# title: Choose the bins
# data: seattle-weather
# guide: /docs/distributions
import pandas as pd
from notecharts import histogram

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
histogram(weather, x="temp_max", bins=list(range(-5, 40, 2)))
