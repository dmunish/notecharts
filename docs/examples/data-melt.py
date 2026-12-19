# title: Turn wide data long
# data: seattle-weather
# guide: /docs/data
# table: long
import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
# ---
monthly = weather.resample("MS", on="date")[["temp_max", "temp_min"]].mean().reset_index()
long = monthly.melt(id_vars="date", var_name="measure", value_name="temp")

line(long, x="date", y="temp", group="measure")
