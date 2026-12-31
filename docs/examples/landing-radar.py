# title: Cars of the 1970s, by where they were made
# data: cars
# guide: /docs/choose-a-chart
# table: origins
import pandas as pd
from notecharts import radar

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/cars.json"
cars = pd.read_json(url).rename(columns={"Miles_per_Gallon": "Miles per gallon", "Weight_in_lbs": "Weight (lb)"})
measures = ["Miles per gallon", "Acceleration", "Weight (lb)", "Horsepower", "Displacement"]
origins = cars.groupby("Origin", as_index=False)[measures].mean().round(1)

radar(origins, axes=measures, names="Origin",
      title="Cars of the 1970s, by where they were made")
