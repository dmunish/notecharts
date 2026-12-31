# title: Who meets whom in Les Misérables
# guide: /docs/echarts-options
import json
from urllib.request import urlopen
from notecharts import Chart, palette

url = "https://cdn.jsdelivr.net/gh/apache/echarts-examples@gh-pages/public/data/asset/data/les-miserables.json"
book = json.load(urlopen(url))
sizes = [node["symbolSize"] for node in book["nodes"]]
for node in book["nodes"]:  # keep the busiest characters from covering the rest
    node["symbolSize"] = 6 + 14 * (node["symbolSize"] - min(sizes)) / (max(sizes) - min(sizes))

Chart({
    "backgroundColor": "transparent",
    "color": palette(["#3f4cff", "#5ef2c2", "#ffffff"], len(book["categories"])),
    "tooltip": {"formatter": "{b}"},
    "series": {
        "type": "graph",
        "layout": "force",
        "data": book["nodes"],
        "links": book["links"],
        "categories": book["categories"],
        "draggable": True,
        "zoom": 1.2,
        "force": {"repulsion": 200, "gravity": 0.1, "edgeLength": [100, 300], "friction": 0.2},
        "lineStyle": {"color": "source", "curveness": 0.15, "width": 0.8, "opacity": 0.6},
        "emphasis": {"focus": "adjacency", "lineStyle": {"width": 1.5}},
    },
}, theme="dark")
