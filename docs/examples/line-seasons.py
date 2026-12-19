# title: Compare years by month
# data: seattle-weather
# guide: /docs/line-charts
# table: monthly
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
weather["year"] = weather["date"].dt.year.astype(str)
weather["month"] = weather["date"].dt.strftime("%b")
monthly = (weather.groupby(["year", "month"], sort=False, as_index=False)["temp_max"]
           .mean().round(1))

line(monthly, x="month", y="temp_max", group="year")
