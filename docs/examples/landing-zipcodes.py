# title: Every ZIP code in the lower 48 states
# data: zipcodes
# guide: /docs/scatter-plots
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/zipcodes.csv"
places = pd.read_csv(url, dtype={"zip_code": str})
places = places[places["latitude"].between(24, 50) & places["longitude"].between(-125, -66)]
places["first digit"] = places["zip_code"].str[0]

scatter(places.sort_values("zip_code"), x="longitude", y="latitude", group="first digit", theme="dark",
        title="Every ZIP code in the lower 48 states, by its first digit",
        options={"xAxis": {"min": -126, "max": -66}, "yAxis": {"min": 24, "max": 50},
                 "dataZoom": [{"type": "inside", "xAxisIndex": 0}, {"type": "inside", "yAxisIndex": 0}]})
