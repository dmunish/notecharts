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

scatter(stars.sort_values("band"), x="ci", y="absmag", group="band", theme="dark",
        palette=palette(["#3f4cff", "#5ef2c2", "#ffffff"], 48),
        options={"backgroundColor": "transparent", "legend": {"show": False}, "toolbox": {"show": False},
                 "xAxis": {"name": "Blue to red (colour index)", "min": -0.5, "max": 2},
                 "yAxis": {"name": "Brightness (absolute magnitude)", "min": -10, "max": 15, "inverse": True},
                 "series": {"symbol": "rect", "symbolSize": 1.3, "itemStyle": {"opacity": 0.8}},
                 # "none" keeps the points out of view: ECharts can't draw a large group that a zoom has emptied
                 "dataZoom": [{"type": "inside", "xAxisIndex": 0, "filterMode": "none"},
                              {"type": "inside", "yAxisIndex": 0, "filterMode": "none"}]})
