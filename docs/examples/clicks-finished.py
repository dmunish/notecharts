# title: Penguins to click on
# data: penguins
# guide: /docs/clicks
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)
# ---
chart = scatter(penguins, x="Flipper Length (mm)", y="Body Mass (g)", group="Species")
chart
