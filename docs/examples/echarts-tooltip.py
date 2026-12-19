# title: Write the tooltip with a function
# data: seattle-weather
# guide: /docs/echarts-examples
import pandas as pd
from notecharts import JS, Chart

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
days = weather[weather["date"].dt.year == 2015][["date", "temp_max"]]
# ---
Chart({
    "tooltip": {"formatter": JS("p => p.value.date.slice(0, 10) + ': ' + p.value.temp_max + ' °C'")},
    "visualMap": {"min": 0, "max": 35, "calculable": True, "orient": "horizontal",
                  "left": "center", "bottom": 0},
    "calendar": {"range": "2015", "top": 60, "left": 56, "right": 16, "bottom": 64},
    "dataset": {"source": days},
    "series": {"type": "heatmap", "coordinateSystem": "calendar",
               "encode": {"time": "date", "value": "temp_max"}},
}, height=240)
