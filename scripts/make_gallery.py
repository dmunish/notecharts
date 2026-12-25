"""Write assets/gallery/*.svg and assets/logo.svg: the README's gallery and
banner, drawn from the example notebooks.

    python scripts/make_gallery.py

Each notebook runs as it is. The chart its last line shows is the picture. The
gallery's are redrawn wide, with the edits below, so its rows line up.
"""

import ast
import json
import os
from pathlib import Path

WIDTH, HEIGHT = 840, 500


def seattle(o):
    # The headline moves out of the ring to the left; the ring takes the right.
    o["polar"] = {"center": ["67%", "50%"], "radius": [0, "96%"]}
    # A smaller hole gives the bars more length; the month names move in with it.
    # Turned half a turn, January starts at the bottom and summer sits on top.
    o["radiusAxis"]["min"] = -38
    for month in o["series"][2]["data"]:
        month["value"][0] = -14
    o["angleAxis"]["startAngle"] = 270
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
    # Ink: the kept path in ink, revenue in a mid grey, costs pale, and only
    # the net profit in orange, so the headline is the one colour on the page.
    ink = {"#4766e5": "#22201c", "#8fa3f0": "#64625d", "#c5cad3": "#c6c4bf",
           "#1c2230": "#22201c", "#687083": "#6f6c64"}
    o["series"][0] = json.loads(json.dumps(o["series"][0]), object_hook=lambda d: {
        k: ink.get(v, v) if isinstance(v, str) else v for k, v in d.items()})
    series = o["series"][0]
    series.update(top=104, bottom=28, left=150, right=170, nodeGap=18)
    series["lineStyle"]["opacity"] = 0.3
    net = next(node for node in series["data"] if node["name"] == "Net profit")
    net["itemStyle"]["color"] = net["label"]["color"] = net["label"]["rich"]["v"]["color"] = "#e4572e"


def donut(o):
    # The ring and its total move to the middle of the wider chart.
    center = [WIDTH / 2, HEIGHT / 2 + 20]
    o["series"][0]["center"] = center
    o["graphic"][0].update(x=center[0], y=center[1])
    o.pop("toolbox")


EXAMPLES = {
    "seattle-day-by-day": seattle,
    "seats-in-parliament": parliament,
    "fuel-economy-ridges": ridges,
    "neon-donut": donut,
    "traffic-in-layers": None,
    "where-the-money-goes": sankey,
}
THEMES = {"where-the-money-goes": "ink"}

root = Path(__file__).resolve().parent.parent
out = root / "assets" / "gallery"
out.mkdir(exist_ok=True)
os.chdir(root / "examples")  # notebooks read their data relative to here


def run(name):
    """The chart the notebook's last line shows."""
    cells = json.loads(Path(f"{name}.ipynb").read_text(encoding="utf-8"))["cells"]
    *body, last = ast.parse("\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")).body
    scope = {}
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    return eval(compile(ast.Expression(last.value), name, "eval"), scope)


def save(chart, path):
    chart.save(path)
    print(f"{path.relative_to(root).as_posix()}: {path.stat().st_size / 1024:.0f} KB")


save(run("ammonite-logo"), root / "assets" / "logo.svg")
for name, edit in EXAMPLES.items():
    chart = run(name)
    if edit:
        edit(chart.options)
    chart.theme = THEMES.get(name, chart.theme)
    chart.width, chart.height, chart.renderer = WIDTH, HEIGHT, "svg"
    save(chart, out / f"{name}.svg")
