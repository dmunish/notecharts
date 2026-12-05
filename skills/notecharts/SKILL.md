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

```python
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar

line(runs, x="epoch", y="val_loss", group="run")          # one line per run
bar(df, x="day", y=["sales", "costs"], stack=True)        # one series per y column
bar(importances, x="feature", y="importance", horizontal=True)
scatter(df, x="height", y="weight", group="species")      # z="depth" for 3D
histogram(df, x="returns", bins=40)
boxplot(tips, x="day", y="tip")
heatmap(df.corr(numeric_only=True))                       # or heatmap(df, x=..., y=..., value=...)
pie(values={"Apples": 40, "Pears": 25})
radar(teams, names="team", max=100)
```

- **Data rule:** with `data` (a DataFrame or dict of columns), `x`/`y`/… are column names; without it, they are the values themselves. A list of `y` columns makes one series each; a dict `{"Label": "column"}` names them.
- **Shared keywords:** `title`, `palette`, `font`, `options`, plus every `Chart` keyword (`width`, `height`, `theme`, …). Templates default to `theme="notecharts"` and `width=700`.

Details and every signature: [references/templates.md](references/templates.md).

## Chart

```python
from notecharts import Chart, JSCode, palette

Chart({
    "title": {"text": "Weekly sales"},
    "tooltip": {"trigger": "axis"},
    "legend": {},
    "dataset": {"source": df},                    # DataFrame rows; the index is NOT included
    "xAxis": {"type": "category"},
    "yAxis": {"axisLabel": {"formatter": JSCode("v => '$' + v.toLocaleString()")}},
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
- `JSCode("...")` is raw JavaScript, for formatters, `renderItem`, and other function options.

The options dict is never modified. Full API, maps, images and exports: [references/chart.md](references/chart.md).

## Export

```python
chart.to_image("png")      # bytes; displays as an image when it's the cell's last expression
chart.save("chart.svg")    # format from the suffix: .html, .png, .jpeg or .svg (not .jpg)
chart.to_html()            # embeddable <div> + <script> fragment
```

Images render in a local headless Chromium-based browser (Windows WebView2, Chrome, Edge, Brave, Chromium; `NOTECHARTS_BROWSER` picks one). On Colab or bare Linux: `pip install playwright && playwright install --with-deps chromium`.

## Styling

- `theme=`: a look, `"notecharts"` and `"notecharts-dark"` (clean web, the template default), `"editorial"`, `"academic"`, `"paper"`, `"paper-dark"`, `"studio"`; stock `"light"` (the Chart default) or `"dark"`; or an ECharts theme dict. Each look brings its own Google Font.
- `palette("Viridis", 5)` gives colours for `"color"`; `gradient("Plasma")` gives a gradient for any single colour option such as `areaStyle.color`. `browse_palettes()` shows all 185 palettes.
- Any `fontFamily` is loaded from Google Fonts: `"textStyle": {"fontFamily": "Inter"}`, or `font="Inter"` on templates.

Choosing and pulling off a look (editorial, academic, paper, studio): [references/looks.md](references/looks.md). Palette and font APIs: [references/styling.md](references/styling.md).

## Converting ECharts JavaScript examples

Copy the `option = {...}` object and translate the JavaScript syntax only; never rename keys:

| JavaScript | Python |
|---|---|
| `true` / `false` / `null` | `True` / `False` / `None` |
| `function (p) { ... }`, `p => ...` | `JSCode("function (p) { ... }")` |
| `new echarts.graphic.LinearGradient(0, 0, 0, 1, [...])` | `{"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [...]}` or `gradient(...)` |
| `echarts.registerMap('HK', geoJson)` + `map: 'HK'` | `"map": geo_json` |
| `myChart.setOption(option)` | `Chart(option)` |
| data computed in JS loops | compute it in Python, pass lists, arrays or DataFrames |

Worked recipes (dual axes, time series with zoom, stacked areas, mark lines, graphs, maps, 3D, custom series, dashboards): [references/recipes.md](references/recipes.md).

## Rules of thumb

- Keep options declarative and as in the ECharts docs; look keys up at <https://echarts.apache.org/en/option.html> (3D: <https://echarts.apache.org/en/option-gl.html>).
- Prefer `dataset` + `encode` for tabular data; it keeps data in one place and compresses well.
- Large data is fine: numeric and timestamp columns are compressed (100k points ≈ 300 KB). Round floats (`df.round(2)`) to shrink it further.
- `JSCode` runs arbitrary JavaScript in the notebook; only use trusted code.
- First render needs internet (libraries load from jsDelivr); image exports cache them locally and then work offline.

Problems and their fixes: [references/troubleshooting.md](references/troubleshooting.md).
