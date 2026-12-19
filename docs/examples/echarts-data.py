# title: Draw your own data on the calendar
# data: seattle-weather
# guide: /docs/echarts-examples
import pandas as pd
from notecharts import Chart

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
days = weather[weather["date"].dt.year == 2015][["date", "temp_max"]]
# ---
Chart({
    "visualMap": {"show": False, "min": 0, "max": 35},
    "calendar": {"range": "2015"},
    "dataset": {"source": days},
    "series": {"type": "heatmap", "coordinateSystem": "calendar",
               "encode": {"time": "date", "value": "temp_max"}},
})
