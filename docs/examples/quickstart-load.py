# title: Load the data
# data: seattle-weather
# guide: /docs/quickstart
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
weather.head()
