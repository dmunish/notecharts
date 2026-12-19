# title: Give each island a panel
# data: penguins
# guide: /docs/scatter-plots
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)
# ---
scatter(penguins, x="Flipper Length (mm)", y="Body Mass (g)", group="Species",
        facet="Island")
