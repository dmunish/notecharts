"""Write assets/gallery/ and assets/logo.svg: the README's gallery and banner,
drawn from the example notebooks.

    python scripts/make_gallery.py

Each notebook runs as it is. What its last line shows is the picture. The
gallery's are drawn at one size and on one background, with the edits below.
"""

import ast
import json
from pathlib import Path

WIDTH, HEIGHT = 640, 480
BACKGROUND = "#0d1117"  # GitHub's dark page, so the pictures have no edges there


def network(o):
    o["title"] = {"show": False}
    o["series"][0]["zoom"] = 1.25


def hong_kong(o):
    o["visualMap"]["show"] = False
    o["series"][0].update(layoutCenter=["50%", "50%"], layoutSize=440)


def cube(o):
    o["visualMap"]["show"] = False
    o["grid3D"]["viewControl"]["orthographicSize"] = 175


# The edit and the format: tens of thousands of points, a coastline or WebGL make a smaller PNG than SVG.
EXAMPLES = {
    "route-to-chaos": (None, "png"),
    "force-directed-graph": (network, "svg"),
    "geo": (hong_kong, "png"),
    "scatter-3D": (cube, "png"),
}

root = Path(__file__).resolve().parent.parent


def run(name):
    """What the notebook's last line shows: a chart, or for the logo an SVG."""
    cells = json.loads((root / "examples" / f"{name}.ipynb").read_text(encoding="utf-8"))["cells"]
    code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    *body, last = ast.parse("\n".join(c for c in code if not c.startswith("!"))).body
    scope = {}
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    return eval(compile(ast.Expression(last.value), name, "eval"), scope)


def save(chart, path):
    chart.save(path)
    print(f"{path.relative_to(root).as_posix()}: {path.stat().st_size / 1024:.0f} KB")


(root / "assets" / "logo.svg").write_text(run("ammonite-logo").data, encoding="utf-8", newline="\n")
for name, (edit, format) in EXAMPLES.items():
    chart = run(name)
    if edit:
        edit(chart.options)
    chart.options.update(backgroundColor=BACKGROUND, toolbox={"show": False})
    chart.width, chart.height = WIDTH, HEIGHT
    if format == "svg":
        chart.renderer = "svg"
    else:
        chart.pixel_ratio = 1.5  # sharp at half the README's width on a 2x screen
    save(chart, root / "assets" / "gallery" / f"{name}.{format}")
