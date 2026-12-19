# title: Net generation in Iowa in 2017, by source
# data: iowa-electricity
# guide: /docs/bar-charts
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
latest = elec[elec["year"] == "2017-01-01"]

bar(latest.sort_values("net_generation"), x="source", y="net_generation", horizontal=True,
    title="Net generation in Iowa in 2017, by source (GWh)",
    options={"series": {"label": {"show": True, "position": "right"}}})
