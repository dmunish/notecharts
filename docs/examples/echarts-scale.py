# title: Fit the calendar and show its colour scale
# data: seattle-weather
# guide: /docs/echarts-examples
import pandas as pd
from notecharts import Chart

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
days = weather[weather["date"].dt.year == 2015][["date", "temp_max"]]
# ---
Chart({
    "visualMap": {"min": 0, "max": 35, "calculable": True, "orient": "horizontal",
                  "left": "center", "bottom": 0},
    "calendar": {"range": "2015", "top": 60, "left": 56, "right": 16, "bottom": 64},
    "dataset": {"source": days},
    "series": {"type": "heatmap", "coordinateSystem": "calendar",
               "encode": {"time": "date", "value": "temp_max"}},
}, height=240)
