import pandas as pd
import plotly.express as px

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)

fig = px.scatter(penguins, x="Flipper Length (mm)", y="Body Mass (g)", color="Species",
                 title="Flipper length and body mass of 342 penguins")
fig
