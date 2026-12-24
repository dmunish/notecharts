# title: Global temperature, difference from the 1951–1980 average
# data: global-temp
# guide: /docs/line-charts
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)

line(temps, x="year", y="temp",
     title="Global temperature, difference from the 1951–1980 average (°C)",
     options={"dataZoom": [{"type": "inside"}, {"type": "slider"}],
              "series": {"areaStyle": {"opacity": 0.15}}})
