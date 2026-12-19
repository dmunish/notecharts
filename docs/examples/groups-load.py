# title: Load the data
# data: iowa-electricity
# guide: /docs/groups
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/iowa-electricity.csv"
elec = pd.read_csv(url)
elec["year"] = elec["year"].str[:4]  # "2001-01-01" -> "2001"

elec.head()
