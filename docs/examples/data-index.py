# title: Let the index be the x-axis
# data: seattle-weather
# guide: /docs/data
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
counts = weather["weather"].value_counts()

bar(counts, title="Days of each kind of weather, 2012 to 2015")
