"""Write assets/gallery/ and assets/logo.svg: the README's gallery and banner,
drawn from the example notebooks.

    python scripts/make_gallery.py

Each notebook runs as it is. What its last line shows is the picture. The
gallery's are drawn at one size and on one background, with the edits below.
"""

import ast
import json
from io import BytesIO
from pathlib import Path

from PIL import Image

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


EXAMPLES = {"route-to-chaos": None, "force-directed-graph": network, "geo": hong_kong, "scatter-3D": cube}

root = Path(__file__).resolve().parent.parent


def run(name):
    """What the notebook's last line shows: a chart, or for the logo an SVG."""
    cells = json.loads((root / "examples" / f"{name}.ipynb").read_text(encoding="utf-8"))["cells"]
    code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    *body, last = ast.parse("\n".join(c for c in code if not c.startswith("!"))).body
    scope = {}
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    return eval(compile(ast.Expression(last.value), name, "eval"), scope)


(root / "assets" / "logo.svg").write_text(run("ammonite-logo").data, encoding="utf-8", newline="\n")
for name, edit in EXAMPLES.items():
    chart = run(name)
    if edit:
        edit(chart.options)
    chart.options.update(backgroundColor=BACKGROUND, toolbox={"show": False})
    chart.width, chart.height, chart.pixel_ratio = WIDTH, HEIGHT, 4
    path = root / "assets" / "gallery" / f"{name}.jpg"
    # Halved from twice the size, for smooth edges. subsampling=0: a browser's own JPEG dulls thin coloured lines.
    picture = Image.open(BytesIO(chart.to_image())).convert("RGB").resize((2 * WIDTH, 2 * HEIGHT), Image.LANCZOS)
    picture.save(path, quality=88, subsampling=0, optimize=True, progressive=True)
    print(f"assets/gallery/{path.name}: {path.stat().st_size / 1024:.0f} KB")
