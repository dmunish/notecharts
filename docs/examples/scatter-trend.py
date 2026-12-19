# title: Add a trend line
# data: penguins
# guide: /docs/scatter-plots
# table: clean
import numpy as np
import pandas as pd
from notecharts import scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)
# ---
clean = penguins.dropna(subset=["Flipper Length (mm)", "Body Mass (g)"])
slope, intercept = np.polyfit(clean["Flipper Length (mm)"], clean["Body Mass (g)"], 1)
ends = [170, 235]

chart = scatter(clean, x="Flipper Length (mm)", y="Body Mass (g)")
chart.options["series"].append({
    "type": "line", "name": "Trend", "showSymbol": False,
    "data": [[x, slope * x + intercept] for x in ends],
})
chart
