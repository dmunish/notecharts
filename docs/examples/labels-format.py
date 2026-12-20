# title: Write the numbers with a function
# data: global-temp
# guide: /docs/labels
import pandas as pd
from notecharts import JS, line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
signed = JS("v => (v > 0 ? '+' : '') + v.toFixed(1)")
line(temps, "year", "temp", title="Global temperature", options={
    "title": {"subtext": "Difference from the 1951–1980 average"},
    "xAxis": {"min": 1880, "max": 2030, "interval": 30},
    "yAxis": {"name": "°C", "nameLocation": "end", "max": 1.5, "axisLabel": {"formatter": signed}},
    "tooltip": {"valueFormatter": JS("v => (v > 0 ? '+' : '') + v.toFixed(2) + ' °C'")},
    "series": {
        "markLine": {"silent": True, "symbol": "none", "data": [{"yAxis": 0}],
                     "label": {"formatter": "1951–1980 average", "position": "insideStartTop"}},
        "markArea": {"silent": True, "data": [[{"xAxis": 1951}, {"xAxis": 1980}]]},
        "markPoint": {"symbol": "circle", "symbolSize": 8, "data": [{"type": "max"}],
                      "label": {"formatter": "{c} °C in 2023", "position": "left"}},
    },
})
