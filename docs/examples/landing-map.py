# title: People per square kilometre in Hong Kong's districts
# guide: /docs/echarts-options
import json
from urllib.request import urlopen
from notecharts import Chart, palette

url = "https://cdn.jsdelivr.net/gh/apache/echarts-examples@gh-pages/public/data/asset/geo/HK.json"
hong_kong = json.load(urlopen(url))
density = {
    "Central and Western": 20057, "Wan Chai": 15477, "Eastern": 31686, "Southern": 6993, "Yau Tsim Mong": 44045,
    "Sham Shui Po": 40690, "Kowloon City": 37660, "Wong Tai Sin": 45181, "Kwun Tong": 55204, "Kwai Tsing": 21901,
    "Tsuen Wan": 4918, "Tuen Mun": 5882, "Yuen Long": 4178, "North": 2228, "Tai Po": 2181, "Sha Tin": 9173,
    "Sai Kung": 3368, "Islands": 807,
}
# Most districts are far emptier than the densest few, so the colours change fastest at the low end
shades = palette(["#1a1b63", "#3f4cff", "#5ef2c2", "#ffffff"], 101)
shades = [shades[round(100 * (i / 20) ** 0.4)] for i in range(21)]

Chart({
    "backgroundColor": "transparent",
    "tooltip": {},
    "visualMap": {"show": False, "min": 0, "max": 50000, "inRange": {"color": shades}},
    "series": {
        "type": "map",
        "name": "People per km²",
        "map": hong_kong,
        "data": [{"name": name, "value": value} for name, value in density.items()],
        "layoutCenter": ["50%", "50%"],
        "layoutSize": "92%",
        "label": {"show": False},
        "itemStyle": {"borderColor": "#101116", "borderWidth": 0.7},
        "emphasis": {"label": {"show": False}, "itemStyle": {"areaColor": "#ffffff"}},
        "select": {"disabled": True},
    },
}, theme="dark")
