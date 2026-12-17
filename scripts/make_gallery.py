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


def network(o):
    o.pop("toolbox")
    o["legend"].update(orient="vertical", right=28, left="auto", top="auto", bottom=28)
    o["series"][0].update(top=64, bottom=16, left=40, right=200, zoom=0.62)


def daylight(o):
    o["graphic"] = []  # the twilight note; the greys read without it
    o["grid"].update(top=124, bottom=36)
    o["title"]["textStyle"]["rich"]["n"]["fontSize"] = 52


EXAMPLES = {
    "seattle-day-by-day": seattle,
    "seats-in-parliament": parliament,
    "fuel-economy-ridges": ridges,
    "dependency-network": network,
    "traffic-in-layers": None,
    "hours-of-daylight": daylight,
}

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
    chart.width, chart.height, chart.renderer = WIDTH, HEIGHT, "svg"
    chart.save(out / f"{name}.svg")
    print(f"assets/gallery/{name}.svg: {(out / f'{name}.svg').stat().st_size / 1024:.0f} KB")
