# title: Average daily high in Seattle, by month
# data: seattle-weather
# guide: /docs/heatmaps
# table: highs
import pandas as pd
from notecharts import heatmap

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
weather["year"] = weather["date"].dt.year.astype(str)
weather["month"] = weather["date"].dt.strftime("%b")
highs = (weather.groupby(["year", "month"], sort=False, as_index=False)["temp_max"]
         .mean().round(1))

heatmap(
    highs, x="month", y="year",
    value="temp_max", palette="RdYlBu_r",
    title="Average daily high in Seattle (°C)",
)
