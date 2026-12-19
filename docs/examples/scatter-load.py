# title: Load the data
# data: penguins
# guide: /docs/scatter-plots
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)
# ---
penguins.head()
