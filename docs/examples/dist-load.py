# title: Load the data
# data: seattle-weather
# guide: /docs/distributions
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
weather[["date", "temp_max"]].head()
