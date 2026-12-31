# title: Seattle's weather in 2015, days a month
# data: seattle-weather
# guide: /docs/looks
# table: sky
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
weather = weather[weather["date"].dt.year == 2015]
weather["month"] = weather["date"].dt.strftime("%b")
sky = weather.groupby(["month", "weather"], sort=False).size().reset_index(name="days")

bar(
    sky, x="month", y="days",
    group="weather", stack=True,
    title="Seattle's weather in 2015, in days",
    theme="light",
)
