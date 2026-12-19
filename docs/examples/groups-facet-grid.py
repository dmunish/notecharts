# title: Lay panels out as a grid
# data: penguins
# guide: /docs/groups
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url).query("Sex in ['MALE', 'FEMALE']")
# ---
scatter(penguins, x="Flipper Length (mm)", y="Body Mass (g)", group="Species",
        facet=("Sex", "Island"), height=640)
