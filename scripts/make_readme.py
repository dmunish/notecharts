"""Write assets/readme/*.svg: the charts the README's code draws.

    python scripts/make_readme.py

The code here is the README's, so the pictures show what it gives.
"""

from pathlib import Path

import pandas as pd

from notecharts import bar, line

out = Path(__file__).resolve().parent.parent / "assets" / "readme"
out.mkdir(exist_ok=True)
for old in out.glob("*.svg"):
    old.unlink()

data = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data"
temperature = pd.read_csv(f"{data}/global-temp.csv")
power = pd.read_csv(f"{data}/iowa-electricity.csv", parse_dates=["year"])

charts = {
    "temperature": bar(temperature, x="year", y="temp", title="Global temperature against the 1951–1980 average, °C",
                       width=900, height=340),
    "temperature-split": bar(temperature, x="year", y="temp", width=900, height=340, options={
        "yAxis": {"name": "°C"},
        "visualMap": {"show": False, "dimension": "temp",
                      "pieces": [{"lt": 0, "color": "#5b8ff9"}, {"gte": 0, "color": "#e4572e"}]},
    }),
    # Light and dark alternate, so the grid reads as a checkerboard.
    **{f"look-{look}": line(power, x="year", y="net_generation", group="source", theme=look,
                            title=look.replace("-", " ").capitalize(), width=600, height=400)
       for look in ["editorial", "dark", "ink-dark", "academic"]},
}
for name, chart in charts.items():
    chart.renderer = "svg"
    chart.save(out / f"{name}.svg")
    print(f"assets/readme/{name}.svg: {(out / f'{name}.svg').stat().st_size / 1024:.0f} KB")
