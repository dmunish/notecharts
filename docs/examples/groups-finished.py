# title: Net generation in Iowa, by source
# data: iowa-electricity
# guide: /docs/groups
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]  # "2001-01-01" -> "2001"

bar(
    elec, x="year", y="net_generation",
    group="source", stack=True,
    title="Net generation in Iowa, by source",
    options={"yAxis": {"name": "GWh"}},
)
