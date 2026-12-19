# title: Load the data
# data: iowa-electricity
# guide: /docs/pie-charts
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
latest = elec[elec["year"] == "2017-01-01"]
# ---
latest
