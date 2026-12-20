# title: Name the axis with its unit
# data: global-temp
# guide: /docs/labels
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
line(temps, "year", "temp", title="Global temperature", options={
    "title": {"subtext": "Difference from the 1951–1980 average"},
    "xAxis": {"min": 1880, "max": 2030, "interval": 30},
    "yAxis": {"name": "°C", "nameLocation": "end", "max": 1.5},
})
