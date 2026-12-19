# title: Draw a matrix
# data: penguins
# guide: /docs/heatmaps
# table: measures
import pandas as pd
from notecharts import heatmap

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)
# ---
measures = penguins.select_dtypes("number")

heatmap(measures.corr().round(2), palette="RdBu")
