# title: Each source's share of Iowa's electricity in 2017
# data: iowa-electricity
# guide: /docs/pie-charts
import pandas as pd
from notecharts import pie

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
latest = elec[elec["year"] == "2017-01-01"]

pie(
    latest,
    names="source", values="net_generation",
    title="Iowa's electricity in 2017, by source",
    options={"series": {"radius": ["45%", "70%"]}},
)
