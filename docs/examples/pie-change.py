# title: Show how the shares changed
# data: iowa-electricity
# guide: /docs/pie-charts
# table: shares
import pandas as pd
from notecharts import bar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]
# ---
shares = elec.assign(share=elec["net_generation"] / elec.groupby("year")["net_generation"].transform("sum") * 100)

bar(shares.round(1), x="year", y="share", group="source", stack=True,
    options={"yAxis": {"max": 100, "name": "%"}})
