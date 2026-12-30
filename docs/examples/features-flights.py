# title: 20,000 flights by distance and delay
# data: flights
# guide: /docs/scatter-plots
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/flights-20k.json"
flights = pd.read_json(url)

scatter(flights, x="distance", y="delay", title="20,000 flights in early 2001",
        options={"xAxis": {"name": "Miles flown"}, "yAxis": {"name": "Minutes late"}})
