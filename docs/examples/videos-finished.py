# title: Global temperature, drawn over four seconds
# data: global-temp
# guide: /docs/videos
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
chart = line(temps, x="year", y="temp", title="Global temperature anomaly",
             width=800, height=450,
             options={"animationDuration": 4000, "animationEasing": "linear",
                      "yAxis": {"name": "°C"}})
chart
