# title: Compare two groups in one histogram
# data: seattle-weather
# guide: /docs/distributions
# table: seasons
import pandas as pd
from notecharts import histogram

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
weather["season"] = weather["date"].dt.month.map(lambda m: "Summer" if 6 <= m <= 8 else "Winter" if m in (12, 1, 2) else None)
seasons = weather.dropna(subset=["season"])

histogram(seasons, x="temp_max", group="season", normalize=True)
