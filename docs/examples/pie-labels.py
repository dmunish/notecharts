# title: Label each slice with its amount
# data: iowa-electricity
# guide: /docs/pie-charts
import pandas as pd
from notecharts import pie

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
latest = elec[elec["year"] == "2017-01-01"]
# ---
pie(latest, names="source", values="net_generation",
    options={"series": {"radius": ["45%", "70%"], "label": {"formatter": "{b}\n{c} GWh ({d}%)"}}})
