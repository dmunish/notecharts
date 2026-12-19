# title: Aggregate before you draw
# data: iowa-electricity
# guide: /docs/data
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]  # "2001-01-01" -> "2001"
# ---
totals = elec.groupby("year", as_index=False)["net_generation"].sum()

bar(totals, x="year", y="net_generation")
