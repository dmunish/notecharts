"""Write assets/readme/*.svg: the charts the README's code draws, on GitHub's dark page.

    python scripts/make_readme.py
"""

import ast
import re
from pathlib import Path

BACKGROUND = "#0d1117"  # as in make_gallery.py
HEIGHTS = {"temperature": 420, "calendar": 260}  # in the order the README draws them

root = Path(__file__).resolve().parent.parent
out = root / "assets" / "readme"
code = re.findall(r"^```python\n(.*?)^```", (root / "README.md").read_text(encoding="utf-8"), re.M | re.S)
scope = {}
for (name, height), block in zip(HEIGHTS.items(), code):
    *body, last = ast.parse(block).body  # last: the chart's .show()
    exec(compile(ast.Module(body, []), name, "exec"), scope)
    chart = eval(compile(ast.Expression(last.value.func.value), name, "eval"), scope)
    chart.options.update(backgroundColor=BACKGROUND, toolbox={"show": False})
    chart.width, chart.height, chart.renderer = 900, height, "svg"
    path = out / f"{name}.svg"
    chart.save(path)
    print(f"assets/readme/{name}.svg: {path.stat().st_size / 1024:.0f} KB")
