# title: Draw a bar per year
# data: iowa-electricity
# guide: /docs/bar-charts
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]
# ---
totals = elec.groupby("year", as_index=False)["net_generation"].sum()

bar(totals, x="year", y="net_generation", title="Net generation in Iowa (GWh)")
