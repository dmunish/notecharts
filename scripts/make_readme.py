"""Write assets/readme/*.svg: the charts the README's code draws.

    python scripts/make_readme.py

The code here is the README's, so the pictures show what it gives.
"""

from pathlib import Path

import pandas as pd

from notecharts import bar, line

out = Path(__file__).resolve().parent.parent / "assets" / "readme"
out.mkdir(exist_ok=True)

sales = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "online": [42, 48, 55, 61, 70, 82],
    "in store": [58, 54, 57, 52, 50, 49],
})

charts = {
    "sales": bar(sales, x="month", y=["online", "in store"], stack=True, title="Sales by channel"),
    **{f"look-{look}": line(sales, x="month", y=["online", "in store"], theme=look, title=look.capitalize(),
                            width=600, height=400)
       for look in ["light", "dark", "editorial", "ink"]},
}
for name, chart in charts.items():
    chart.renderer = "svg"
    chart.save(out / f"{name}.svg")
    print(f"assets/readme/{name}.svg: {(out / f'{name}.svg').stat().st_size / 1024:.0f} KB")
