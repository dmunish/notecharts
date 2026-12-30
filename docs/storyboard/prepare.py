"""Writes what the landing page's storyboard draws with: the shell's slices, Seattle's months and nine looks."""
import io, json, re
from pathlib import Path

import pandas as pd
from PIL import Image

from notecharts import bar

here = Path(__file__).parent
url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
days = pd.read_csv(url, parse_dates=["date"])
months = days.resample("MS", on="date")["temp_max"].mean().round(1)
slices = list(dict.fromkeys(re.findall(r'<path d="([^"]+)"', (here / "../styles/mark.svg").read_text())))
print(len(slices), "slices;", len(months), "months; hottest", months.idxmax(), months.max(), "coldest", months.min())

days["month"] = days["date"].dt.strftime("%Y-%m")
sky = days[days["month"] >= "2013"].groupby(["month", "weather"]).size().reset_index(name="days")
looks = ["light", "editorial", "academic", "studio", "echarts", "ink", "ink-dark", "dark", "echarts-dark"]
wide, high = 1440, 900
wall = Image.new("RGB", (wide * 2, high * 2))
hidden = {"show": False}
for i, look in enumerate(looks):
    chart = bar(sky, "month", "days", group="weather", stack=True, theme=look, width=wide, height=high, options={
        "grid": {"left": 0, "right": 0, "top": 330, "bottom": 0, "containLabel": False, "outerBoundsMode": "none"},
        "xAxis": hidden, "yAxis": {**hidden, "max": 28}, "legend": hidden, "toolbox": hidden,
        "series": {"barWidth": "72%", "itemStyle": {"borderRadius": 0}}})
    picture = Image.open(io.BytesIO(chart.to_image("png"))).convert("RGB").resize(wall.size)
    left, right = (round(k * wall.width / len(looks)) for k in (i, i + 1))
    wall.paste(picture.crop((left, 0, right, wall.height)), (left, 0))
wall.save(here / "looks.jpg", quality=92, subsampling=0)
(here / "data.js").write_text("const SLICES = %s;\nconst MONTHS = %s;\n" % (json.dumps(slices), json.dumps(months.tolist())))
