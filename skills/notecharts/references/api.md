# API: the library in full

Everything notecharts exports, and how it treats the options you give it. What to draw, how it looks and which ECharts features carry it are in [patterns.md](patterns.md), [looks.md](looks.md) and [features.md](features.md). This file is the library itself.

**Contents:** [Chart](#chart) · [Python values](#python-values-in-options) · [JS](#js) · [templates](#templates) · [colour](#colour) · [themes](#themes) · [maps](#maps) · [3D](#3d-echarts-gl) · [export](#export) · [charts as code](#charts-as-code) · [video](#video) · [live charts](#live-charts) · [editor support](#editor-support) · [size and speed](#size-and-speed) · [problems](#problems)

## Setup

The examples use these frames.

```python
import numpy as np
import pandas as pd
from notecharts import Chart, JS, Option, palette, gradient, browse_palettes, theme, set_defaults
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar

rng = np.random.default_rng(0)
days = pd.date_range("2025-01-01", periods=90, freq="D")
prices = pd.DataFrame({"date": days, "close": (100 + rng.normal(0, 1, 90).cumsum()).round(2),
                       "volume": rng.integers(1_000, 5_000, 90)})
week = pd.DataFrame({"day": ["Mon", "Tue", "Wed", "Thu", "Fri"],
                     "sales": [120, 200, 150, 80, 70], "costs": [90, 110, 120, 60, 50]})
history = pd.DataFrame({"epoch": range(1, 21), "loss": np.linspace(1, 0.2, 20).round(3),
                        "val_loss": (np.linspace(1, 0.3, 20) + rng.normal(0, 0.02, 20)).round(3)})
runs = pd.DataFrame({"step": [*range(50)] * 3, "seed": np.repeat(["0", "1", "2"], 50),
                     "reward": (np.tile(np.linspace(0, 1, 50), 3) + rng.normal(0, 0.05, 150)).round(3)})
penguins = pd.DataFrame({"species": np.repeat(["Adelie", "Gentoo", "Chinstrap"], 40),
                         "bill": np.r_[rng.normal(39, 2.5, 40), rng.normal(47, 3, 40), rng.normal(49, 3, 40)].round(1),
                         "mass": np.r_[rng.normal(3700, 450, 40), rng.normal(5100, 500, 40), rng.normal(3700, 400, 40)].round()})
penguins["flipper"] = (150 + penguins["mass"] * 0.012 + rng.normal(0, 4, 120)).round()
```

## Chart

`Chart(options, *, theme=None, width=None, height=None, renderer=None, pixel_ratio=None)`, where `None` is the default: `"light"`, 700 × 500 px, `"canvas"` and `"auto"`, unless [`set_defaults`](#defaults-for-every-chart) changed them.

| Argument | Meaning |
|---|---|
| `options` | the ECharts option dict, as in <https://echarts.apache.org/en/option.html>. Copied, never modified. |
| `width`, `height` | CSS sizes: numbers are pixels, strings pass through (`"100%"` fills the cell, `"60vh"`). Exports need pixel numbers. |
| `theme` | a built-in look (`"light"`, `"dark"`, `"editorial"`, `"academic"`, `"ink"`, `"ink-dark"`, `"studio"`), ECharts' stock `"echarts"` or `"echarts-dark"`, or an ECharts theme dict, such as one from `theme()`. See [themes](#themes). |
| `renderer` | `"canvas"` (default; fastest with large data) or `"svg"` (vector exports, crisp text). |
| `pixel_ratio` | pixel density. `"auto"`: the screen's own in the notebook, 2 for PNG/JPEG and the toolbox's `saveAsImage`, and 1 for videos, whose every frame costs time in proportion to its pixels. A number applies everywhere: 3 for print, 2 for crisp video. |

A bad `theme`, `renderer` or image format raises `ValueError` listing the allowed values; options that aren't a dict raise `TypeError`. A key that is a near miss of an ECharts key (`"itemstyle"`, `"symbolsize"`, a series `"type": "lines"` for `"line"`) raises an `OptionWarning` that names the key ECharts knows, since ECharts ignores unknown keys silently; other unknown keys pass. Attributes: `chart.options` (the plain, JSON-ready copy), `width`, `height`, `theme`, `renderer`, `pixel_ratio`. Set a setting to change it (`chart.width = 600`, `chart.theme = "dark"`), checked as when given, and edit `chart.options` in place like any dict. Every chart with one grid and no title or legend gets back the space the look keeps for them when it is drawn, unless its `grid` sets `top` or `bottom`, so a title added in place gets its room. `repr(chart)` sums it up: `<Chart bar×2, line · 700×500 · theme 'light'>`.

A chart displays as a cell's last expression; elsewhere in a cell, such as in a loop, call `chart.show()`. In a script or at a Python prompt, `show()` opens the chart in the web browser, as a page in the temporary folder that loads ECharts from the internet; without a browser it warns with the page's path. To look at a chart yourself, save a PNG instead. A chart resizes with its container.

**`chart.with_options(options=None, *, theme, width, height, renderer, pixel_ratio)`** returns a copy with more options merged in (the same deep merge as a template's `options=`) or other settings. The original is left as it was, which suits variants of one chart.

```python
base = bar(week, x="day", y="sales")
base.with_options({"title": {"text": "Sales"}}, theme="dark", renderer="svg")
```

### Defaults for every chart

`set_defaults(*, theme, width, height, renderer, pixel_ratio)` sets what every chart made afterwards takes, unless it gives its own: once at the top of a notebook instead of on every call. Each call changes only what it names; `set_defaults()` restores the built-in ones. Only appearance can be set, never bins or axis types, so a cell means the same in any notebook.

```python
set_defaults(theme="academic", width=600, height=360)
set_defaults()
```

```python
for metric in ["loss", "val_loss"]:
    line(history, x="epoch", y=metric, title=metric, height=260).show()
```

## Python values in options

Values are converted **by their type**, anywhere in the options:

| Python value | Becomes |
|---|---|
| `pandas.DataFrame`, `polars.DataFrame` | row objects `[{"col": v, ...}]`, for `dataset.source`. **A pandas index is dropped**: `df.reset_index()` keeps it. |
| numpy arrays, pandas and polars Series, Index | lists; a 2D array becomes a list of rows |
| numpy scalars | numbers |
| `Decimal` | floats, the only numbers JavaScript has: digits past about the 16th are lost |
| `datetime`, `date`, `pd.Timestamp`, `np.datetime64` | ISO strings without a timezone, which ECharts reads as the viewer's local time |
| `NaN`, `inf`, `NaT`, `pd.NA` | `null`: a gap in a line, an empty cell elsewhere |
| `pd.Period`, `pd.Interval` | their text, `"2025Q1"`, `"(0, 10]"`: categories on an axis, in the order given. `.to_timestamp()` turns periods into dates, for a time axis. |
| tuples, `range` | lists |
| GeoJSON dicts, GeoDataFrames, shapely shapes | a map, named automatically: see [maps](#maps) |
| `JS("...")` | raw JavaScript: see [JS](#js) |

**`dataset` + `encode`** is the way to chart a DataFrame: the data sits in one place, series pick columns by name, and numeric and date columns are stored compactly.

```python
Chart({
    "dataset": {"source": prices},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "time"},
    "yAxis": [{"scale": True}, {"splitLine": {"show": False}}],
    "series": [{"type": "line", "encode": {"x": "date", "y": "close"}, "showSymbol": False},
               {"type": "bar", "encode": {"x": "date", "y": "volume"}, "yAxisIndex": 1, "itemStyle": {"opacity": 0.3}}],
}, height=360)
```

Without `encode`, ECharts maps the first column to the category axis and each later column to a series, in order. Several datasets: `"dataset": [{"source": a}, {"source": b}]` and `"datasetIndex": 1` on a series.

**Plain `data`** works too, from lists, arrays or Series. Scatter data is rows of `[x, y]`:

```python
Chart({
    "tooltip": {},
    "xAxis": {"scale": True, "name": "bill (mm)", "nameLocation": "middle", "nameGap": 30},
    "yAxis": {"scale": True, "name": "mass (g)"},
    "series": [{"type": "scatter", "data": penguins[["bill", "mass"]].to_numpy()}],
}, width=500, height=340)
```

## JS

`JS` puts raw JavaScript, unquoted, wherever the ECharts docs accept a function: `formatter`, `valueFormatter`, `renderItem`, `symbolSize`, `itemStyle.color`, `animationDelay`.

```python
Chart({
    "tooltip": {"trigger": "axis", "valueFormatter": JS("v => v == null ? '–' : '$' + v.toLocaleString()")},
    "xAxis": {"type": "category", "data": week["day"]},
    "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v")}},
    "series": [{"type": "bar", "data": week["sales"] - week["costs"],
                "itemStyle": {"color": JS("p => p.value < 40 ? '#e8506b' : '#4766e5'")}}],   # never red against green
}, width=500, height=300)
```

- String templates often do the job without JavaScript: `"{b}: {c} ({d}%)"`, `"{value} °C"`.
- The `echarts` global is available inside functions: `echarts.format.addCommas(v)`, `echarts.time.format(v, '{yyyy}-{MM}-{dd}')`.
- JS works in image exports, which run in a real browser.
- It runs arbitrary JavaScript in the notebook page: use only trusted code.

## Templates

Templates turn a DataFrame into a `Chart` with plain, readable options. They cover what notebooks plot every day, and charts where building the options is the hard part (bins, quartiles, correlation scales).

**One data rule:** with `data` (a pandas or polars DataFrame, or a dict of equal-length columns), each reference is a column name, a string or not (`y=2024` after a pivot); without it, each reference is the values themselves. A Series, array or list as `data` is the values to draw: the `y` of `bar`, `line` and `boxplot`, the `x` of `histogram`, the `values` of `pie`; a Series' name names the series. Left out, the `x` of `bar` and `line` is the pandas index, or 0, 1, 2, … for data without one, and the `names` of `pie` are the index. For `y`, a list makes one series per column and a dict `{"Name": reference}` names them. `group="column"` (bar, line, scatter) makes one series per value of that column. `facet="column"` on the same three makes one panel per value, titled with it, in one chart on shared axes, with one legend: it needs `data` and `x`, takes `group` too, and can't stack or take `z`. Its panels sit in ECharts' `matrix` (`chart.to_python()` shows the grids, one per cell), wrapped about square from four panels. A column that isn't in `data`, which the error lists beside those that are, and columns of different lengths raise `ValueError`, and a missing argument `TypeError`, which names it.

```python
bar(week, x="day", y="sales")                               # columns of week
bar(x=["Mon", "Tue"], y=[3, 5])                             # plain values
bar(penguins["species"].value_counts())                     # a Series over its index
bar(week, x="day", y={"Revenue": "sales", "Spend": "costs"})  # two named series
line(runs, x="step", y="reward", group="seed")              # one series per seed
```

| Template | Signature | Notes |
|---|---|---|
| `bar` | `bar(data, x, y, *, group, stack=False, horizontal=False, facet)` | `stack=True` piles series; `horizontal=True` puts the first category on top. One row per bar: a repeated `x` (per `group`) raises `ValueError`, so aggregate first, `df.groupby("day", as_index=False)["sales"].sum()`. |
| `line` | `line(data, x, y, *, group, facet)` | `facet=("region", "year")` draws a grid, rows then columns; `(None, "year")` one row, `("region", None)` one column. The x axis follows the data: numbers get a value axis, dates a time axis, anything else categories (pandas periods too). Dense lines drop their dots and vertical grid; a point with gaps on both sides keeps its dot, through a `symbol` function, unless `options` sets `symbol`, `showSymbol` or `connectNulls`. Past 5,000 points, `sampling` draws each pixel's lowest and highest. |
| `scatter` | `scatter(data, x, y, *, group, facet, z)` | Axes fit the data, not zero, and are named after their columns; `options={"xAxis": {"name": "Bill (mm)"}}` renames one. Past 5,000 points, small see-through dots show density. With `z`, a 3D scatter. |
| `histogram` | `histogram(data, x, *, bins=20, group, normalize=False, facet)` | `facet=` draws a histogram per value of a column, on the same bins and count axis. Equal-width bins, or edges (`bins=[0, 10, 50]`). Missing values skipped. `group=` overlaps two or three groups, translucent, on shared bins (past three, `boxplot`). `normalize=True` draws each bin's share of its group, so groups of different sizes compare; unequal `bins` give density instead, share per unit of `x`. |
| `boxplot` | `boxplot(data, x, y, *, facet)` | `facet=` draws a panel per value of a column, every group in each on one value axis. Linear-interpolation quartiles, whiskers at 1.5 IQR, outliers as points. One box per `x` group or per `y` column; one with only missing values leaves its slot empty. |
| `heatmap` | `heatmap(data, x, y, *, value)` | Or a whole matrix as `data`: `df.corr()`, labelled by its columns and index (a polars frame has none, so its rows are numbered), or a 2D array or a list of rows, numbered from 0. Label an array with `pd.DataFrame(matrix, index=labels, columns=labels)`. Values on both sides of zero get a diverging scale centred on zero, where it fades to the theme's background; otherwise the theme's sequential scale. Up to 200 cells are labelled. |
| `pie` | `pie(data, names, values)` | Or a dict, `pie({"name": value})`, or a Series, `pie(df["col"].value_counts())`. Labels show each name and share; `options={"legend": {}}` adds a legend. |
| `radar` | `radar(data, *, axes, names, values, max)` | One polygon per row; `max` is a number, a list or `{"axis": max}`. |

```python
line(history, x="epoch", y=["loss", "val_loss"], title="Training")
scatter(penguins, x="bill", y="mass", group="species")
histogram(prices, x="close", bins=25)                       # or histogram(prices["close"], bins=25)
boxplot(penguins, x="species", y="mass")
heatmap(penguins.corr(numeric_only=True), title="Correlation")
confusion, labels = np.array([[50, 3], [8, 39]]), ["cat", "dog"]
heatmap(pd.DataFrame(confusion, index=labels, columns=labels),   # an array alone is numbered 0, 1, ...
        title="Actual class (rows) by predicted class (columns)")
pie({"Yes": 62, "No": 30, "Unsure": 8})
radar(axes=["speed", "power", "skill"], values={"A": [7, 5, 9], "B": [6, 8, 4]}, max=10)
```

**Shared keywords**, last on every template: `title`; `theme`, as on `Chart`; `palette` (a name, `"Viridis_r"` reversed, or a list of colours); `width` and `height`, as on `Chart`; `options`. A font is part of a look: `theme=theme("light", font="Inter")`. The renderer and pixel ratio are drawing settings: `.with_options(renderer="svg")`, or `set_defaults`. Arguments past `x` and `y` (`names` and `values` on `pie`) are keyword-only.

**`options` adjusts a template.** It is deep-merged on top: dicts merge key by key, anything else replaces. One extra rule: a `"series"` dict applies to every series (a list replaces them).

```python
bar(week, x="day", y=["sales", "costs"],
    options={"series": {"label": {"show": True, "position": "top"}}, "yAxis": {"name": "USD"}})
```

**Later, or beyond a template:** `with_options` merges the same way into a copy, so `bar(d, options=o)` and `bar(d).with_options(o)` are the same chart. When a merge can't say it, such as one series' own change, `chart.to_python()` prints the `Chart(...)` call the template built, to copy into a cell and edit:

```python
chart = line(prices, x="date", y="close")
chart.with_options({"series": {"markLine": {"data": [{"type": "average", "name": "Average"}]}}}, height=400)
chart.to_python()                                          # Chart({...}, ...) as code
```

**pandas' `.plot`** builds the same templates once notecharts is its backend:

```python
pd.options.plotting.backend = "notecharts"
week.set_index("day").plot.bar(y=["sales", "costs"], stacked=True, title="Sales and costs")
```

| pandas `kind` | template |
|---|---|
| `line`, `area` | `line`; `area` fills and stacks unless `stacked=False` |
| `bar`, `barh` | `bar`, `horizontal=True` for `barh` |
| `scatter`, `pie` | `scatter`, `pie` (one `y`) |
| `hist`, `box` | `histogram` (one `y`, `bins` default 10, as in pandas), `boxplot` (`by=` groups one `y`) |
| `kde`, `hexbin` | `NotImplementedError` |

As in the templates, the index is the x axis (or the slice names) unless `x` is given; `y` defaults to every numeric column. `title`, `stacked`, `color`, `legend`, `xlabel`, `ylabel`, `bins` and `by` translate; template keywords (`theme`, `options`, `palette`, …) pass through; any other pandas keyword raises `TypeError`. `df.hist(column=...)` and `df.boxplot()` work too.

Templates add only what a theme can't: the dataset, encodings, axis types, the tooltip trigger, a toolbox (save as image; `bar` and `line` also restore, the way back from their wheel zoom) and wheel zoom on `bar` and `line`. The look is the theme's, so `theme="echarts"` gives stock ECharts with the same data.

## Colour

`palette(colors, n=None, *, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> list[str]` returns `n` CSS colours (`#rrggbb`, or `rgba()` below full opacity) for `color`, `visualMap.inRange.color` or any colour key.

- `colors` is a name (case-insensitive; `_r` at the end runs it backwards, as in matplotlib: `"Viridis_r"`), one colour, or a list of colours to blend between. Colours keep their opacity: `"#4e79a700"` is transparent, and a blend fades between opacities too.
- Qualitative palettes (Tableau, Set2, Dark2, Bold, Safe) hand out their own colours in order, repeating past their size; without `n`, all of them. A scale has no size of its own, so a sequential or diverging name needs `n`. Sequential and diverging ones (Viridis, Blues, RdBu) are sampled evenly, skipping 10% at each end, where they are near white or black.
- `lighten` and `saturate` shift by −1 to 1; `alpha` multiplies each colour's opacity.

```python
[palette("Viridis", 5), palette("Set2"), palette(["#003566", "#ffc300"], 5),
 palette("Magma_r", 4, lighten=0.2, alpha=0.8)]
```

`gradient(colors, *, horizontal=False, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> dict` is a five-stop linear gradient, top to bottom or left to right, for any single-colour option (`areaStyle.color`, `itemStyle.color`, `backgroundColor`). It is the dict form of JavaScript's `new echarts.graphic.LinearGradient(0, 0, 0, 1, [...])`; diagonal and radial gradients are dicts too (`{"type": "radial", "x": 0.5, "y": 0.5, "r": 0.5, "colorStops": [...]}`).

```python
Chart({
    "xAxis": {"type": "time"}, "yAxis": {"scale": True}, "tooltip": {"trigger": "axis"},
    "series": [{"type": "line", "data": prices[["date", "close"]].to_numpy(), "showSymbol": False,
                "areaStyle": {"color": gradient("Teal", alpha=0.5)}}],
}, width=600, height=300)
```

A chart's colour variants come from the same palette with different keywords, so they stay one set of hues:

| Variant | Call | For, or used in |
|---|---|---|
| a fade under a line | `gradient([c, c + "00"], alpha=0.5)` | [clean web](looks.md#clean-web) |
| a gradient's light and dark ends | `palette(name, n, lighten=0.15)`, `palette(name, n, lighten=-0.15)` | [neon donut](recipes.md#neon-donut) |
| a glow | `palette(name, n, lighten=-0.2, alpha=0.8)` as `shadowColor` | [neon donut](recipes.md#neon-donut) |
| a stop that sinks into the surface | `palette(name, n, lighten=-0.5, alpha=0)` | the far end of a gradient fill |
| a rim that separates nodes on dark | `palette(name, n, lighten=0.4, saturate=-0.3)` | [dependency network](recipes.md#dependency-network) |
| the brightest colour for what matters | `reverse=True` | [dependency network](recipes.md#dependency-network) |
| a ramp between your own colours | `palette(["#e9eff5", "#1f4e79"], 5)` | [tile map](recipes.md#tile-map) |

`browse_palettes(palettes=None, *, type=None, n=6, mode="discrete")` shows all 185 palettes as swatches, those of one kind (`type="sequential"`, `"diverging"` or `"qualitative"`), or some (`browse_palettes(["Viridis", "Teal"], n=8)`), or a custom blend (`browse_palettes(["#003566", "#ffc300"])`); `mode="gradient"` shows strips. Clicking a swatch or name copies it.

| Colour encodes | Kind | Good choices |
|---|---|---|
| unordered categories | qualitative | `Tableau`, `Set2`, `Dark2`, `Bold`, `Safe` (colour-blind safe), `Vivid` |
| order, low → high | sequential | `Viridis`, `Magma`, `Teal`, `Blues`, `YlGnBu`, `YlOrRd`, `Batlow` |
| distance from a midpoint | diverging | `RdBu`, `PuOr`, `BrBG`, `Balance`, `Vik`, `Berlin` |

Names come from Palettable's ColorBrewer, CARTOColors, cmocean, Scientific, Light & Bartlein, Tableau and Wes Anderson collections; `PaletteName` lists them, so editors complete them. Which colours a chart should use at all is a design question: [looks.md](looks.md#design-a-look).

## Themes

A theme sets defaults and options override them. The built-in looks, and how to design one, are in [looks.md](looks.md). Mechanically:

- `theme=` takes a name or any ECharts theme dict, such as JSON from the [Theme Builder](https://echarts.apache.org/en/theme-builder.html) (`theme=json.load(open("theme.json"))`).
- A theme's top-level keys apply to the component or series type of that name: `"title"`, `"legend"`, `"categoryAxis"`, `"valueAxis"`, `"bar"`, `"line"`. `"gradientColor"` is the default sequential scale for `visualMap` and heatmaps.
- A theme can't set a component's subtype (`legend.type: "scroll"`) or anything that differs per series (glow, hatching, which series is the point): those are options.
- `theme(base="light", overrides=None, *, font=None, colors=None)` returns a copy of a look, as a dict, with its font, series colours or any key changed. `overrides` merges deeply, so a key you change keeps its siblings. `"echarts-dark"` is drawn by ECharts itself and has no dict to start from.

```python
mine = theme("light", {"legend": {"icon": "rect"}}, font="Inter", colors="Bold")
bar(week, x="day", y=["sales", "costs"], title="Sales and costs", theme=mine)
```

- `set_defaults(theme=mine)` uses it for every chart made afterwards.

For one chart, set the option instead: `"backgroundColor": "transparent"` (for slides), `"color": [...]`.

**Fonts:** every `fontFamily` in the options or theme loads from Google Fonts in weights 300–800 (`theme(font="Inter")` for a whole look). A name containing a digit must be quoted (`"'Source Serif 4', serif"`), or canvas text falls back to 10 px. Choosing and pairing them: [looks.md](looks.md#fonts).

## Maps

Put the GeoJSON itself where ECharts expects a map name. There is no `registerMap`: notecharts names the map by its content, and a map used twice is embedded once. `chart.options` keeps the GeoJSON, so a map chart's options can be edited into a new `Chart` like any other's.

```python
def box(name, x, y):
    ring = [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]
    return {"type": "Feature", "properties": {"name": name}, "geometry": {"type": "Polygon", "coordinates": [ring]}}

regions = {"type": "FeatureCollection", "features": [box("North", 0, 1), box("South", 0, 0), box("East", 1, 0)]}
Chart({
    "tooltip": {"trigger": "item"},
    "visualMap": {"min": 0, "max": 100, "orient": "vertical", "right": 20, "top": "middle"},
    "series": [{"type": "map", "map": regions, "aspectScale": 1, "layoutCenter": ["42%", "50%"], "layoutSize": 260,
                "label": {"show": True, "color": "#1c2230", "backgroundColor": "#ffffff", "padding": [3, 6], "borderRadius": 4},
                "data": [{"name": "North", "value": 80}, {"name": "South", "value": 35}, {"name": "East", "value": 60}]}],
}, width=500, height=360)
```

- A real map is the same code with a GeoJSON file (`json.load(open(...))`) or a GeoDataFrame: `"map": gdf`.
- It works in `series.map`, `geo.map`, and ECharts-GL's `geo3D.map` and `map3D`.
- `data` names match each feature's `properties.name`; `"nameProperty": "NAME_EN"` picks another property.
- Points or routes on a map: put the map on `geo`, then series with `"coordinateSystem": "geo"` and `[lon, lat, value]` data.
- GeoJSON is drawn as longitude and latitude, squashed vertically by `aspectScale` 0.75. Set `"aspectScale": 1` for shapes in plain coordinates, as in [the tile map](recipes.md#tile-map). Size a map with `layoutCenter` and `layoutSize`: setting `top`, `bottom`, `left` and `right` together stretches it.
- SVG maps (`{"svg": ...}`) aren't supported.

```python
Chart({
    "geo": {"map": regions, "aspectScale": 1, "itemStyle": {"areaColor": "#eef1f4", "borderColor": "#ffffff"}},
    "tooltip": {},
    "series": [{"type": "scatter", "coordinateSystem": "geo", "symbolSize": JS("v => 4 * Math.sqrt(v[2])"),
                "data": [[0.5, 1.5, 90], [1.4, 0.3, 40], [0.2, 0.6, 25]]}],
}, width=500, height=360)
```

## 3D (ECharts-GL)

ECharts-GL loads by itself when a GL series or component appears; its options are at <https://echarts.apache.org/en/option-gl.html>. Image exports work for 3D.

```python
points = rng.normal(0, 1, (300, 3)).round(3)
Chart({
    "grid3D": {}, "xAxis3D": {}, "yAxis3D": {}, "zAxis3D": {},
    "visualMap": {"show": False, "dimension": 2, "min": -2.5, "max": 2.5, "inRange": {"color": palette("Viridis", 7)}},
    "series": [{"type": "scatter3D", "data": points, "symbolSize": 5}],
}, width=600)
```

Other GL series: `bar3D`, `line3D`, `surface`, `scatterGL` (millions of 2D points), `graphGL`, `lines3D`, `map3D`, `polygons3D`, `flowGL`. A finished one: [the noise cloud](recipes.md#noise-cloud-in-3d).

## Export

```python
chart = bar(week, x="day", y="sales", width=600, height=360)
chart.save("sales.png")              # format from the suffix: .png, .jpg, .svg, .pdf or .html
chart.with_options(renderer="svg").save("sales.svg")   # vector, for papers
chart.save("sales.html")             # a whole page, ECharts and fonts inside: opens offline
chart.save("figure", format="png")   # explicit format
html = chart.to_html()               # <div> + <script>, for embedding in a page
page = chart.to_html(page=True, inline=False)   # a small whole page that loads ECharts online
chart.to_image("png")                # bytes; shows as an image as a cell's last expression
```

- Exports use `width` and `height`, so give them in pixels. PNG and JPEG are scaled by `pixel_ratio`, 2 unless given: this one is 1200 × 720.
- `.svg` and `.pdf` are vector, with fonts inside and selectable text, whatever the `renderer`. A PDF is one page of the chart's size, 96 pixels to an inch: `width=624` for a 6.5-inch column. A 3D chart goes in as an image.
- `.jpg` and `.jpeg` are the same format. A path without a suffix needs `format=`. `fps` and `duration` are only for videos: on an image they raise `TypeError`.
- Images take the background from the option or theme, switch animation off and leave the toolbox out.
- Exports run the chart in a local headless Chromium-based browser: `$NOTECHARTS_BROWSER`, then the one `install_browser()` downloaded, then browsers on `PATH`, then known install locations (Chrome, Edge, Brave, Chromium, Vivaldi, Opera and others, their beta channels, Snap, Flatpak, Playwright and Puppeteer), skipping any that can't render headless (Edge 158 on Windows can't). The browser stays open between exports and closes after a minute without one. On a machine with none (Colab, Docker, a server), `notecharts.install_browser()` downloads Google's Chrome headless shell once (about 120 MB) into notecharts' cache; run it again to update it. On Linux it may need system libraries too: `install_browser(with_deps=True)` installs the missing ones with `apt-get` first (as root or with password-free `sudo`, as on Colab and in Docker; elsewhere it does nothing), and when it can't, or without it, `install_browser()`'s error prints the `apt-get` command to run yourself.

- The libraries and Google Fonts are downloaded once into a local cache, so exports then work offline.
- A saved `.html`, or `to_html(page=True)`, is a complete page with ECharts and the fonts embedded (1.5–3.5 MB), so it opens anywhere without internet. `to_html()` is a fragment that loads them from jsDelivr and Google Fonts. `inline=` picks either way for either one.
- `NOTECHARTS_OFFLINE=1` (in a notebook: `%env NOTECHARTS_OFFLINE=1`) makes `to_html()` and notebook charts embed them too, for machines without internet. Each chart then carries 1.5–3.5 MB.

## Charts as code

Three methods move a chart between the notebook, Python code and ECharts' own JavaScript. Each returns the code as a string that notebooks show highlighted.

- `chart.to_python(data=False)` is the `Chart(...)` call that draws the chart: the options a template built, and only the settings that differ from the built-in defaults. Long `data` and `source` tables show three rows and a comment; `data=True` writes them all.
- `chart.to_js()` is the same chart for ECharts alone, for a web page: `echarts.init`, `registerMap` and `registerTheme` for what notecharts did itself, and `setOption`. `JS` values come out as the functions they are.
- `from_js(js)` turns an ECharts example in JavaScript (the gallery, the docs, a web page) into the Python code that draws it. It runs the code, in the export browser with no network, and keeps the first `setOption`. Functions come back in `JS("...")`; one that reads a variable from outside itself won't find it, so check them.

```python
from notecharts import from_js

bar(week, x="day", y="sales").to_python()
from_js("option = {xAxis: {data: ['a', 'b']}, yAxis: {}, series: [{type: 'bar', data: [3, 5]}]};")
```

## Video

A chart's animation, recorded frame by frame: its entry, or a timeline playing through. What moves, how long and in what order is set in the options (`animationDuration`, `animationEasing`, `animationDelay`, `timeline.playInterval`), as in ECharts; Python only records it.

```python
race = Chart({
    "baseOption": {
        "timeline": {"axisType": "category", "autoPlay": True, "playInterval": 1000, "data": ["Mon", "Tue", "Wed"]},
        "title": {"text": "Sales by day"},
        "xAxis": {"type": "value", "max": "dataMax"},
        "yAxis": {"type": "category", "data": ["North", "South", "East", "West"], "inverse": True},
        "series": [{"type": "bar", "realtimeSort": True, "label": {"show": True, "position": "right"}}],
        "animationDurationUpdate": 1000, "animationEasingUpdate": "linear",
    },
    "options": [{"series": [{"data": d}]} for d in ([120, 200, 150, 80], [180, 210, 260, 120], [240, 230, 330, 200])],
}, width=640, height=360)
race.save("race.mp4")                         # format from the suffix: .gif, .mp4 or .webp
race.save("race.gif", fps=20)                 # fps and duration as in to_video
bar(week, x="day", y="sales", width=600, height=360).to_video("webp", duration=3)   # bytes; plays as a cell's last expression
```

- `to_video(format="gif", fps=25, duration=None)`. Without `duration` it records until nothing moves any more, a playing timeline has reached its last period, and then a second of the finished chart, so a looping GIF can be read. A longer `duration` holds the end longer; a shorter one cuts it.
- A timeline plays once (`loop` is ignored). Endless motion, such as `effectScatter` ripples or ECharts-GL's `autoRotate`, needs a `duration`: without one the recording stops after 60 s with an error saying so.
- Which format: **MP4** for slides, social posts and pages (H.264, plays everywhere video does, the smallest by far). **GIF** where only images go: READMEs, chat, email (256 colours a frame; fine for flat colours, banded on gradients and glows). **WebP** for the web and GitHub: lossless and smaller than GIF, but not every app plays it.
- Frames come from the same browser as images, at `width` × `height` scaled by `pixel_ratio` (1 unless given; `.with_options(pixel_ratio=2)` for slides, at about twice the recording time), with the canvas renderer and without the toolbox. A transparent background becomes white, because GIF has no partial transparency and MP4 none at all.
- A video is the same file every time: the chart runs on a clock notecharts steps, not on real time, so a slow machine takes longer but records the same frames. Recording costs about 20–40 ms a frame that changed; frames where nothing moved cost almost nothing.
- Encoding uses ffmpeg: the first one with the format's encoder, on `PATH` first (Colab, most Linux images and conda have one), else the one `pip install "notecharts[video]"` installs. `pip install "notecharts[all]"` installs it with the widget.

## Live charts

Two ways to redraw a chart while its data changes. `display_id` needs nothing beyond IPython and leaves an ordinary chart in the notebook. `chart.widget()` keeps one chart alive, so updates animate and clicks come back to Python, but it needs a running kernel to show.

### Updating an output with `display_id`

```python
from IPython.display import display

handle = display(display_id=True)   # an empty output, filled by update()
rows = []
for step in range(0, 200, 10):
    rows.append({"step": step, "reward": round(1 - 0.9 ** (step / 10), 3)})   # one evaluation
    handle.update(line(pd.DataFrame(rows), x="step", y="reward", title="Reward",
                       options={"animation": False}))
```

- Each `update()` replaces the output with a new chart, drawn from scratch. `"animation": False` stops it replaying the entry animation every time.
- Update every few steps, not every batch: each update sends the whole chart to the notebook.
- `display(chart, display_id=True)` shows a first chart and returns the handle, when there is one to show before the loop.
- What's left in the notebook is a normal chart, so it survives saving, reopening and HTML export.

### A live widget with `chart.widget()`

`chart.widget()` returns a live chart (an [anywidget](https://anywidget.dev), so it needs `pip install "notecharts[widget]"`). It draws with the same code as `Chart`.

```python
w = line(prices, x="date", y="close").widget()   # show w as a cell's last expression
w.update(w.chart.with_options({"series": {"areaStyle": {}}}))
w.update(bar(week, x="day", y="sales"))           # a Chart replaces size, theme and all
w.clicked                                         # the last click, or None
w.on_click(lambda click: print(click["name"]))    # runs on every click, the same bar twice too
```

- `update(options)` keeps the widget's size, theme and renderer; `update(chart)` takes the chart's.
- The new options replace the old ones (`notMerge`), and ECharts animates between them. Give the series the same `id` and `"universalTransition": True` to morph one chart type into another, such as bars into a pie.
- `clicked` is `{"seriesIndex", "seriesName", "name", "dataIndex", "value"}`. `seriesName` is `None` for a series without a `name`. `on_click(callback)` calls the callback with it on every click, including a second click on the same item, which leaves `clicked` unchanged; `on_click(callback, remove=True)` stops it.
- `w.chart` is the `Chart` shown now.
- A widget is drawn by the kernel: a notebook reopened without running it, or exported to HTML, shows no chart there.

## Editor support

In VS Code (Pylance) and PyCharm, option keys complete inside `Chart({...})`, choices such as `"cubicOut"` are suggested, and hovering a key shows its ECharts docs. After `"type": "bar"` in a series, bar keys complete. Annotate a variable as `Option` to check its values as well:

```python
options: Option = {"title": {"text": "Sales"}, "series": [{"type": "line", "data": [1, 2, 3]}]}
```

Unknown keys are always allowed (newer options, extension series), so valid ECharts never fails to type-check. Jupyter's and Colab's own completion don't use these types; in every editor, a near miss of a known key raises an `OptionWarning` when the chart is made.

## Size and speed

- Numeric and timestamp columns in `dataset.source` and `data` arrays (4+ rows) are packed and compressed: 100,000 timestamped points take about 300 KB in the notebook. Rounding floats (`df.round(2)`) shrinks them much further.
- Hundreds of thousands of points: `scatter()` and `line()` handle them ([how, and in a `Chart`](features.md#untangle-dense-data)). A million draw in about five seconds; colouring point by point is slow past 20,000. `"large": True` helps bars, and `scatterGL` draws millions.
- Notebook files carry the data of every chart in them. Aggregate first when the reader needs the shape, not the points.

## Problems

| Symptom | Cause and fix |
|---|---|
| `OptionWarning: 'itemstyle' is not an ECharts key; did you mean 'itemStyle'?` | ECharts would ignore the key. Use the name it suggests. |
| An error in the chart's place | ECharts rejected an option or a `JS` function threw. Check the key at <https://echarts.apache.org/en/option.html>. |
| Nothing at all | The first render loads libraries from `cdn.jsdelivr.net`: the notebook needs internet. |
| The chart is 0 px tall | A percentage `height` needs a sized parent. Use pixels. |
| A series is missing with `dataset` | Without `encode`, columns map to series in order. Add `encode` per series. |
| The index is missing | DataFrames become rows of their columns: `df.reset_index()`. |
| Times are shifted | Timestamps become local-time strings. Localize them (`tz_localize("UTC")`) or set `"useUTC": True`. |
| Every date is its own label | The axis is `"category"`; use `"type": "time"`. |
| A line breaks | A NaN became `null`. That gap is usually honest; `"connectNulls": True` bridges it. |
| The font doesn't show | Not on Google Fonts under that exact name (`"Source Sans 3"`, not `"Source Sans Pro"`), or a name with a digit isn't quoted. |
| `ValueError: x has 'Mon' more than once` | `bar` draws one bar per row, and these would cover each other. Aggregate with `groupby`, as the message shows, or pass `group=`. |
| `ValueError: line() draws numbers, but 'x' holds text` (or dates) | Convert the column with `pd.to_numeric`, or give the axis its type through `options=`, as the message shows. |
| `TypeError: bar() has no color=` (or `hue=`) | `group=` splits a column's values into series; `palette=` picks the colours. The other templates name theirs: `names=` (pie, radar), `value=` (heatmap), `x=` or `facet=` (boxplot). |
| `UserWarning: pie() has 14 slices` | Colours repeat past the look's own (10 in light). Fold the small slices into "Other", as the warning shows, or draw [sorted bars](patterns.md#rank-the-parts); a `palette=` that gives each slice a colour silences it. |
| `UserWarning: The data has no rows` | A filter or join left nothing: the chart is drawn empty. |
| A palette name fails | `ValueError` names the problem; `browse_palettes()` shows every name. |
| A qualitative palette repeats | It has fewer colours than series: fewer series, or [highlight one](patterns.md#highlight-one-grey-the-rest). |
| `ImportError: Chart.widget() needs anywidget` | `pip install "notecharts[widget]"`. |
| `RuntimeError: Exporting MP4 needs ffmpeg with the libx264 encoder` | `pip install "notecharts[video]"`. The lines after it name each ffmpeg found and what it lacks (minimal builds have no libx264). |
| `RuntimeError: The chart was still animating after 60 s` | Endless motion (ripples, `autoRotate`): pass `duration=` in seconds. |
| A video is a still | Nothing in it animates: `"animation": False` in the options or the theme (academic), or a timeline without `autoPlay`. |
| `RuntimeError: ... needs a Chromium-based browser` | `notecharts.install_browser()` (`with_deps=True` on Linux), or install Chrome, Edge, Brave or Chromium, or set `NOTECHARTS_BROWSER`. |
| `RuntimeError: ... needs system libraries this machine lacks` | `install_browser(with_deps=True)`, or run the `apt-get` command it prints and `install_browser()` again. |
| `RuntimeError: sudo -n apt-get update failed: ... a password is required` | A notebook can't type `sudo`'s password: run the printed command in a terminal. |
| `RuntimeError: The chart failed to render: ...` | The JavaScript error: an invalid option or a typo inside `JS(...)`. |
| `RuntimeError: ... did not render the chart.` or `... did not start headless.` | That browser can't run headless; the lines after the message are its own output. Try another with `NOTECHARTS_BROWSER`. |
| The image is the wrong size or blurry | Give `width` and `height` in pixels; `.with_options(pixel_ratio=3)` for print, or `set_defaults(pixel_ratio=3)` for all. A blurry video: `pixel_ratio=2`. |
| The first export is slow | It starts the browser, and downloads the libraries and fonts into the cache once. Later exports reuse both. |
| A template is almost right | `options={...}`, or `.with_options({...})` later, for small changes; else `chart.to_python()` and edit the code. |
| A JavaScript example to use | `from_js("...")` prints the Python. |
| A valid `Option` value is flagged | Remove the annotation, and report it as a notecharts bug. |
