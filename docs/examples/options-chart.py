# title: Write the options yourself
# data: seattle-weather
# guide: /docs/options
import pandas as pd
from notecharts import Chart

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
monthly = (weather.resample("MS", on="date")[["temp_max", "temp_min"]]
           .mean().round(1).reset_index())
# ---
Chart({
    "title": {"text": "Seattle, monthly mean temperature"},
    "dataset": {"source": monthly},
    "xAxis": {"type": "time"},
    "yAxis": {"name": "°C"},
    "tooltip": {"trigger": "axis"},
    "series": [
        {"type": "line", "name": "High", "encode": {"x": "date", "y": "temp_max"}},
        {"type": "line", "name": "Low", "encode": {"x": "date", "y": "temp_min"}},
    ],
})
