"""Write assets/gallery/*.svg: the README's gallery, drawn from the example
notebooks.

    python scripts/make_gallery.py

Each notebook runs as it is, and the chart its last line shows is saved at one
size, so the gallery's rows line up.
"""

import ast
import json
import os
from pathlib import Path

EXAMPLES = [
    "seattle-day-by-day", "seats-in-parliament",
    "fuel-economy-ridges", "dependency-network",
    "traffic-in-layers", "hours-of-daylight",
]
WIDTH, HEIGHT = 720, 640

root = Path(__file__).resolve().parent.parent
out = root / "assets" / "gallery"
out.mkdir(exist_ok=True)
os.chdir(root / "examples")  # notebooks read their data relative to here

for name in EXAMPLES:
    cells = json.loads(Path(f"{name}.ipynb").read_text(encoding="utf-8"))["cells"]
    *body, last = ast.parse("\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")).body
    scope = {}
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    chart = eval(compile(ast.Expression(last.value), name, "eval"), scope)
    chart.width, chart.height, chart.renderer = WIDTH, HEIGHT, "svg"
    chart.save(out / f"{name}.svg")
    print(f"assets/gallery/{name}.svg: {(out / f'{name}.svg').stat().st_size / 1024:.0f} KB")
