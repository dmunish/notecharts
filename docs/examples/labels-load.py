# title: Read the yearly temperatures
# data: global-temp
# guide: /docs/labels
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/global-temp.csv"
temps = pd.read_csv(url)
temps
