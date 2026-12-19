# title: Draw steps
# data: global-temp
# guide: /docs/line-charts
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
line(temps.tail(20), x="year", y="temp", options={"series": {"step": "middle"}})
