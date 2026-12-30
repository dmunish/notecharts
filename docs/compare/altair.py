import altair as alt
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)

chart = alt.Chart(
    penguins, title="Flipper length and body mass of 342 penguins"
).mark_circle().encode(
    x=alt.X("Flipper Length (mm):Q").scale(zero=False),
    y=alt.Y("Body Mass (g):Q").scale(zero=False),
    color="Species:N",
    tooltip=["Species", "Flipper Length (mm)", "Body Mass (g)"],
).interactive()
chart
