"""Write assets/gallery/*.svg: the README's gallery, drawn from the example
notebooks.

    python scripts/make_gallery.py

Each notebook runs as it is. The chart its last line shows is then redrawn
wide, with the edits below, so the gallery's rows line up.
"""

import ast
import json
import os
from pathlib import Path

WIDTH, HEIGHT = 840, 500


def seattle(o):
    # The headline moves out of the ring to the left; the ring takes the right.
    o["polar"] = {"center": ["67%", "50%"], "radius": [0, "96%"]}
    o["title"].update(left=32, top="middle")
    for rich in o["title"]["textStyle"]["rich"].values():
        rich["align"] = "left"


def parliament(o):
    o["grid"].update(left=60, top=96, width=720, height=360)  # square units: 2.4 by 1.2
    o["graphic"] = [g for g in o["graphic"] if "SOURCE" not in g["style"]["text"]]
    o["graphic"][0]["top"] = 392


def ridges(o):
    o["grid"].update(top=84, bottom=36)


def sankey(o):
    # Dark: the blues brighten, the greys sink, and the text turns light.
    night = {"#4766e5": "#7b93ff", "#8fa3f0": "#4c5fae", "#c5cad3": "#39404f",
             "#1c2230": "#eef0f6", "#687083": "#8b93a6"}
    o["series"][0] = json.loads(json.dumps(o["series"][0]), object_hook=lambda d: {
        k: night.get(v, v) if isinstance(v, str) else v for k, v in d.items()})
    series = o["series"][0]
    series.update(top=104, bottom=28, left=150, right=170, nodeGap=18, nodeWidth=10)
    series["lineStyle"]["opacity"] = 0.75
    # Each column gets its own colour, violet to teal, and the flows fade between them.
    # Nodes with no flow out are drawn in the last column, so they take its colour.
    stages = ["#6d48d1", "#337aef", "#0aa6da", "#0cc9d1", "#28ebba"]  # OKLCH, evenly spaced
    depth = {n["name"]: 0 for n in series["data"]}
    for _ in stages:
        for link in series["links"]:
            depth[link["target"]] = max(depth[link["target"]], depth[link["source"]] + 1)
    sources = {link["source"] for link in series["links"]}
    for node in series["data"]:
        color = stages[depth[node["name"]] if node["name"] in sources else -1]
        node["itemStyle"]["color"] = color
        if node["name"] == "Net profit":
            node["label"]["color"] = node["label"]["rich"]["v"]["color"] = color


def daylight(o):
    o["graphic"] = []  # the twilight note; the greys read without it
    o["grid"].update(top=124, bottom=36)
    o["title"]["textStyle"]["rich"]["n"]["fontSize"] = 52


EXAMPLES = {
    "seattle-day-by-day": seattle,
    "seats-in-parliament": parliament,
    "fuel-economy-ridges": ridges,
    "where-the-money-goes": sankey,
    "traffic-in-layers": None,
    "hours-of-daylight": daylight,
}
DARK = {"where-the-money-goes"}

root = Path(__file__).resolve().parent.parent
out = root / "assets" / "gallery"
out.mkdir(exist_ok=True)
os.chdir(root / "examples")  # notebooks read their data relative to here

for name, edit in EXAMPLES.items():
    cells = json.loads(Path(f"{name}.ipynb").read_text(encoding="utf-8"))["cells"]
    *body, last = ast.parse("\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")).body
    scope = {}
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    chart = eval(compile(ast.Expression(last.value), name, "eval"), scope)
    if edit:
        edit(chart.options)
    if name in DARK:
        chart.theme = "dark"
    chart.width, chart.height, chart.renderer = WIDTH, HEIGHT, "svg"
    chart.save(out / f"{name}.svg")
    print(f"assets/gallery/{name}.svg: {(out / f'{name}.svg').stat().st_size / 1024:.0f} KB")
