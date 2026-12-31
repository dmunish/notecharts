# title: Summer and winter highs in Seattle
# data: seattle-weather
# guide: /docs/distributions
# table: seasons
import pandas as pd
from notecharts import histogram

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
weather["season"] = weather["date"].dt.month.map({12: "Winter", 1: "Winter", 2: "Winter", 6: "Summer", 7: "Summer", 8: "Summer"})
seasons = weather.dropna(subset=["season"])

histogram(seasons, x="temp_max", group="season", bins=30,
          title="Summer and winter highs in Seattle (°C)")
