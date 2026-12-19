# title: Load the data
# data: global-temp
# guide: /docs/line-charts
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
# ---
temps.head()
