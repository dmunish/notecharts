# title: Add a zoom bar
# data: global-temp
# guide: /docs/line-charts
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
line(temps, x="year", y="temp",
     options={"dataZoom": [{"type": "inside"}, {"type": "slider"}]})
