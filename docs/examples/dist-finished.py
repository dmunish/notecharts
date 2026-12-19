# title: Daily highs in Seattle, by month
# data: seattle-weather
# guide: /docs/distributions
import pandas as pd
from notecharts import boxplot

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
weather["month"] = weather["date"].dt.strftime("%b")

boxplot(weather, x="month", y="temp_max", title="Daily highs in Seattle, by month, 2012 to 2015",
        options={"yAxis": {"name": "°C"}})
