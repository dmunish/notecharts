# title: Draw a panel per source
# data: iowa-electricity
# guide: /docs/groups
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]  # "2001-01-01" -> "2001"
# ---
line(elec, x="year", y="net_generation", facet="source")
