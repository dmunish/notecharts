import matplotlib.pyplot as plt
import pandas as pd

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)

fig, ax = plt.subplots()
for species, group in penguins.groupby("Species"):
    ax.scatter(group["Flipper Length (mm)"], group["Body Mass (g)"], label=species)
ax.set_title("Flipper length and body mass of 342 penguins")
ax.set_xlabel("Flipper Length (mm)")
ax.set_ylabel("Body Mass (g)")
ax.legend()
