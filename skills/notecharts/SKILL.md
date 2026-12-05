---
name: notecharts
description: Make interactive Apache ECharts charts in Jupyter, VS Code notebooks and Colab with the notecharts Python library, and export them as PNG, JPEG, SVG or HTML. Use when a notebook needs a chart (bar, line, scatter, histogram, boxplot, heatmap, pie, radar, maps, graphs, 3D, or anything in the ECharts gallery), when converting an ECharts JavaScript example to Python, or when styling charts with palettes, themes and fonts.
---

# notecharts

notecharts renders [Apache ECharts](https://echarts.apache.org) in notebooks. An ECharts option is written as a Python dict, **exactly as in the ECharts docs**, and `Chart(options)` displays it. Templates (`bar`, `line`, …) build those options from a DataFrame in one line.

```bash
pip install notecharts
```

## Choose the approach

| Need | Use |
|---|---|
| A common chart from a DataFrame, fast | a **template**: `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie`, `radar` |
| A template, slightly adjusted | the template with `options={...}` (deep-merged on top) |
| Anything else, or a gallery example | `Chart({...})` with ECharts options |

Templates return a `Chart` whose `.options` are plain ECharts options. Start from a template, print `chart.options`, then copy and extend them into `Chart(...)` when a template can't express what's needed.

## Templates

The snippets below use these small frames. Swap in your own with the same kind of columns.

```python
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
df = pd.DataFrame({"day": ["Mon", "Tue", "Wed", "Thu", "Fri"],
                   "sales": [120, 135, 128, 160, 172], "costs": [80, 90, 85, 95, 110]})
runs = pd.DataFrame({"epoch": [*range(1, 11)] * 2, "run": ["a"] * 10 + ["b"] * 10,
                     "val_loss": [*np.linspace(1.0, 0.3, 10), *np.linspace(1.0, 0.4, 10)]})
importances = pd.DataFrame({"feature": ["age", "income", "tenure", "region"],
                            "importance": [0.42, 0.31, 0.18, 0.09]})
penguins = pd.DataFrame({"species": np.repeat(["Adelie", "Gentoo"], 50),
                         "bill_length": np.r_[rng.normal(39, 2.5, 50), rng.normal(47, 3, 50)],
                         "body_mass": np.r_[rng.normal(3700, 450, 50), rng.normal(5100, 500, 50)]})
prices = pd.DataFrame({"returns": rng.normal(0, 0.02, 500)})
tips = pd.DataFrame({"day": np.repeat(["Thu", "Fri", "Sat", "Sun"], 30), "tip": rng.gamma(2, 1.5, 120)})
teams = pd.DataFrame({"team": ["Alpha", "Beta"], "speed": [80, 65], "quality": [70, 90], "cost": [60, 75]})
```

```python
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar

line(runs, x="epoch", y="val_loss", group="run")          # one line per run
bar(df, x="day", y=["sales", "costs"], stack=True)        # one series per y column
bar(importances, x="feature", y="importance", horizontal=True)
scatter(penguins, x="bill_length", y="body_mass", group="species")  # z="depth" for 3D
histogram(prices, x="returns", bins=40)
boxplot(tips, x="day", y="tip")
heatmap(penguins.corr(numeric_only=True))                 # or heatmap(df, x=..., y=..., value=...)
pie(values={"Apples": 40, "Pears": 25})
radar(teams, names="team", max=100)
```

- **Data rule:** with `data` (a DataFrame or dict of columns), `x`/`y`/… are column names; without it, they are the values themselves. A list of `y` columns makes one series each; a dict `{"Label": "column"}` names them.
- **Shared keywords:** `title`, `palette`, `font`, `options`, plus every `Chart` keyword (`width`, `height`, `theme`, …). Templates default to `theme="notecharts"` and `width=700`.

Every signature, and how to adjust a template: [references/api.md](references/api.md#templates).

## Chart

```python
from notecharts import Chart, JS, palette

Chart({
    "title": {"text": "Weekly sales"},
    "tooltip": {"trigger": "axis", "confine": True},
    "toolbox": {"feature": {"saveAsImage": {"pixelRatio": 3}, "dataView": {"readOnly": True}, "restore": {}}},
    "legend": {"type": "scroll"},
    "dataset": {"source": df},                    # DataFrame rows; the index is NOT included
    "xAxis": {"type": "category"},
    "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v.toLocaleString()")}},
    "series": [{"type": "bar"}, {"type": "bar"}], # one per remaining column
    "color": palette("Set2", 2),
}, width=700, height=400, theme="notecharts")
```

`Chart(options, *, width="100%", height=500, theme="light", renderer="canvas", pixel_ratio=1)`. Numbers are pixels. The chart displays as a cell's last expression or with `display(chart)`.

Python values are accepted wherever ECharts expects JSON, **recognised by type**:

- DataFrames become row objects (for `dataset.source`); call `df.reset_index()` first to keep the index.
- numpy arrays and pandas Series become lists; numpy scalars become numbers.
- dates and timestamps become ISO strings; NaN, inf and NaT become `null` (a gap in a line).
- GeoJSON dicts, GeoDataFrames and shapely shapes go **where the map name goes**: `"map": gdf`. There is no `registerMap`.
- `JS("...")` is raw JavaScript, for formatters, `renderItem`, and other function options.

The options dict is never modified. Full API, maps, 3D, exports and editor types: [references/api.md](references/api.md).

## Export

```python
chart = bar(df, x="day", y="sales")
chart.to_image("png")      # bytes; displays as an image when it's the cell's last expression
chart.save("chart.svg")    # format from the suffix: .html, .png, .jpeg or .svg (not .jpg)
chart.save("chart.html")   # a whole page that embeds ECharts and the fonts, so it opens offline
chart.to_html()            # embeddable <div> + <script> fragment
```

Images render in a local headless Chromium-based browser (Chrome, Brave, Chromium, Edge; `NOTECHARTS_BROWSER` picks one). It stays open between exports, so only the first is slow. On Colab or bare Linux: `pip install playwright && playwright install --with-deps chromium`.

## Live charts

Two ways to redraw a chart while its data changes. Pick by what the reader needs:

| | `display_id` (IPython, built in) | `chart.widget()` |
|---|---|---|
| Install | nothing | `pip install "notecharts[widget]"` |
| Each update | a new chart replaces the old one | the same chart animates to the new options |
| Clicks back in Python | no | `w.clicked` |
| Reopened notebook, HTML export | shows the last chart | needs the kernel running |
| Use it for | training curves and other loops | exploring, morphing chart types, reacting to clicks |

A chart that follows a loop, such as a training run:

```python
from IPython.display import display

handle = display(display_id=True)   # an empty output, filled by update()
rows = []
for epoch in range(1, 21):
    rows.append({"epoch": epoch, "loss": round(1 / epoch, 3)})   # one epoch of training
    handle.update(line(pd.DataFrame(rows), x="epoch", y="loss", options={"animation": False}))
```

A chart that stays live after the cell has run:

```python
w = bar(df, x="day", y="sales").widget()   # show w as a cell's last expression
w.update({"series": [{"type": "pie", "data": [{"name": d, "value": v} for d, v in zip(df["day"], df["sales"])]}]})
w.clicked                                  # {'seriesIndex', 'seriesName', 'name', 'dataIndex', 'value'} or None
```

Details for both: [references/api.md](references/api.md#live-charts).

## Styling

- `theme=`: a look, `"notecharts"` and `"notecharts-dark"` (clean web, the template default), `"editorial"`, `"academic"`, `"paper"`, `"paper-dark"`, `"studio"`; stock `"light"` (the Chart default) or `"dark"`; or an ECharts theme dict. Each look brings its own Google Font.
- `palette("Viridis", 5)` gives colours for `"color"`; `gradient("Plasma")` gives a gradient for any single colour option such as `areaStyle.color`. `browse_palettes()` shows all 185 palettes.
- Any `fontFamily` is loaded from Google Fonts: `"textStyle": {"fontFamily": "Inter"}`, or `font="Inter"` on templates.

Choosing and pulling off a look (editorial, academic, paper, studio): [references/looks.md](references/looks.md). What ECharts can do beyond the templates, by goal (annotations, small multiples, flows, beeswarms, axis breaks, timelines): [references/features.md](references/features.md). Palette, theme and font APIs: [references/api.md](references/api.md#colour).

## Converting ECharts JavaScript examples

Copy the `option = {...}` object and translate the JavaScript syntax only; never rename keys:

| JavaScript | Python |
|---|---|
| `true` / `false` / `null` | `True` / `False` / `None` |
| `function (p) { ... }`, `p => ...` | `JS("function (p) { ... }")` |
| `new echarts.graphic.LinearGradient(0, 0, 0, 1, [...])` | `{"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [...]}` or `gradient(...)` |
| `echarts.registerMap('HK', geoJson)` + `map: 'HK'` | `"map": geo_json` |
| `myChart.setOption(option)` | `Chart(option)` |
| data computed in JS loops | compute it in Python, pass lists, arrays or DataFrames |

Finished charts that combine a pattern, a look and features (annotated lines, maps, a parliament, a regression figure, a forest plot, KPI cards, radar, a dashboard, a network, a radial clock, a 3D surface, a calendar): [references/recipes.md](references/recipes.md).

## Rules of thumb

- A hand-written `Chart` gets the baseline the templates add for free: a tooltip (`"trigger": "axis"` for line and bar), a toolbox (save at 3×, data view, restore), wheel zoom (`"dataZoom": [{"type": "inside"}]`) once the x axis has about 30 points, a zoom slider only for long data (hundreds of points), and a scrolling legend for two or more series. Then formatted numbers and dates, and the other finishing touches: [references/features.md](references/features.md#the-baseline).
- Titles: state the finding when the chart makes one point for someone else; say plainly what the data is for dashboards, live data and exploration. Skip the subtitle unless it carries something important the title can't, such as the measure behind a finding, and then keep it to a few words.
- Keep options declarative and as in the ECharts docs; look keys up at <https://echarts.apache.org/en/option.html> (3D: <https://echarts.apache.org/en/option-gl.html>).
- Prefer `dataset` + `encode` for tabular data; it keeps data in one place and compresses well.
- Large data is fine: numeric and timestamp columns are compressed (100k points ≈ 300 KB). Round floats (`df.round(2)`) to shrink it further.
- `JS` runs arbitrary JavaScript in the notebook; only use trusted code.
- First render needs internet (libraries load from jsDelivr, fonts from Google Fonts); image exports and saved `.html` pages cache both locally and then work offline. `NOTECHARTS_OFFLINE=1` makes notebook charts embed them too (1.5–2.5 MB each).

Problems and their fixes: [references/api.md](references/api.md#problems).
