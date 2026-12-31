# title: The stars near us, by colour and brightness
# data: hyg
# guide: /docs/scatter-plots
# table: stars
import pandas as pd
from notecharts import palette, scatter

# The HYG database (CC BY-SA 4.0): stars with their colour index and brightness at a standard distance
url = "https://raw.githubusercontent.com/astronexus/HYG-Database/main/hyg/v3/hyg_v38.csv.gz"
stars = pd.read_csv(url, usecols=["ci", "absmag", "dist"]).dropna()
stars = stars[(stars["dist"] < 1000) & stars["ci"].between(-0.5, 2) & stars["absmag"].between(-10, 15)]
stars["band"] = pd.cut(stars["ci"], 48, labels=False)
ENDS = {"showMinLabel": False, "showMaxLabel": False}  # zoomed, the ends are odd numbers such as -4.79

scatter(stars.sort_values("band"), x="ci", y="absmag", group="band", theme="dark",
        palette=palette(["#3f4cff", "#5ef2c2", "#ffffff"], 48),
        options={"backgroundColor": "transparent", "legend": {"show": False}, "toolbox": {"show": False},
                 # Fixed margins: ECharts, fitting them to the labels of a flipped axis, squashes the plot at some zooms
                 "grid": {"left": 72, "right": 24, "top": 24, "bottom": 64, "outerBoundsMode": "none"},
                 "xAxis": {"name": "Blue to red (colour index)", "nameGap": 32, "min": -0.5, "max": 2, "axisLabel": ENDS},
                 "yAxis": {"name": "Brightness (absolute magnitude)", "nameGap": 44, "min": -10, "max": 15,
                           "inverse": True, "axisLabel": ENDS},
                 "series": {"symbol": "rect", "symbolSize": 1.3, "itemStyle": {"opacity": 0.8}},
                 "dataZoom": [{"type": "inside", "xAxisIndex": 0}, {"type": "inside", "yAxisIndex": 0}]})
