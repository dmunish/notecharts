# Chart

```python
from notecharts import Chart

Chart(options, *, width="100%", height=500, theme="light", renderer="canvas", pixel_ratio=1)
```

| Argument | Meaning |
|---|---|
| `options` | the ECharts option dict, as in <https://echarts.apache.org/en/option.html>. Copied, never modified. |
| `width`, `height` | CSS sizes; numbers are pixels (`700` → `700px`), strings pass through (`"100%"`, `"60vh"`). |
| `theme` | `"light"`, `"dark"`, a look (`"notecharts"` and `"notecharts-dark"` (clean web, the template default), `"editorial"`, `"academic"`, `"paper"`, `"paper-dark"`, `"studio"`; see [looks.md](looks.md)), or an ECharts theme dict. |
| `renderer` | `"canvas"` (default, fastest for large data) or `"svg"` (crisper text, smaller for simple charts). |
| `pixel_ratio` | pixel density of the canvas and of exported PNG/JPEG images; `2` or `3` for sharp images. |

Invalid `theme`, `renderer` or image format raise `ValueError` listing the supported values; non-dict options raise `TypeError`.

Attributes: `chart.options` (the plain, JSON-ready copy, with maps replaced by names), `width`, `height`, `theme`, `renderer`, `pixel_ratio`.

## Displaying

A chart displays itself as the last expression of a cell. Elsewhere in a cell, use `display(chart)` (IPython). Charts resize with their container.

```python
from IPython.display import display

for metric in ["loss", "accuracy"]:
    display(line(history, x="epoch", y=[metric, f"val_{metric}"], title=metric))
```

## Python values in options

notecharts converts Python values to what ECharts expects, **by their type**, anywhere in the options:

| Python value | Becomes |
|---|---|
| `pandas.DataFrame` | a list of row objects `[{"col": v, ...}, ...]`, for `dataset.source`. **The index is dropped**: use `df.reset_index()` to keep it. |
| numpy arrays, pandas Series/Index | lists (`tolist()`); 2D arrays become lists of rows |
| numpy scalars (`np.int64`, `np.float32`) | numbers |
| `datetime`, `date`, `time`, `pd.Timestamp` | ISO strings, e.g. `"2024-01-01T09:30:00"`, which ECharts reads as local time |
| `NaN`, `inf`, `pd.NaT` | `null`: a gap in lines, a missing cell elsewhere |
| tuples | lists |
| GeoJSON dicts, GeoDataFrames, shapely shapes (`__geo_interface__`) | a registered map, see [Maps](#maps) |
| `JSCode("...")` | raw JavaScript, see [JSCode](#jscode) |

```python
Chart({
    "dataset": {"source": df.reset_index()},              # index as a column
    "xAxis": {"type": "time", "min": pd.Timestamp("2024-01-01")},
    "yAxis": {"max": df["value"].max()},                  # numpy scalar
    "series": [{"type": "line", "encode": {"x": "date", "y": "value"}, "showSymbol": False}],
})
```

### dataset + encode

For tabular data, prefer a `dataset` with the DataFrame and `encode` per series. ECharts maps columns by name, and the payload stores columns compactly.

```python
Chart({
    "dataset": {"source": df},                            # columns: date, open, close, volume
    "xAxis": {"type": "time"},
    "yAxis": [{"scale": True}, {"scale": True, "splitLine": {"show": False}}],
    "series": [
        {"type": "line", "encode": {"x": "date", "y": "close"}, "showSymbol": False},
        {"type": "bar", "encode": {"x": "date", "y": "volume"}, "yAxisIndex": 1},
    ],
})
```

Without `encode`, ECharts maps the first column to the category axis and each later column to one series, in order.

Several datasets: `"dataset": [{"source": a}, {"source": b}]` and `"datasetIndex": 1` on a series.

### Plain data

Per-series `data` works too, as lists, arrays or Series:

```python
Chart({
    "xAxis": {"type": "category", "data": df["day"]},
    "yAxis": {},
    "series": [{"type": "bar", "data": df["sales"]}],
})
```

For a scatter series, pairs: `"data": df[["x", "y"]].to_numpy()`.

## JSCode

`JSCode` places raw JavaScript, unquoted, into the options. Use it wherever the ECharts docs accept a function: `formatter`, `valueFormatter`, `renderItem`, `symbolSize`, `itemStyle.color`, `sort`, `animationDelay`, and so on.

```python
from notecharts import JSCode

"tooltip": {"trigger": "axis", "valueFormatter": JSCode("v => v == null ? '–' : v.toFixed(2) + ' ms'")}
"yAxis": {"axisLabel": {"formatter": JSCode("v => (v / 1e6) + 'M'")}}
"series": [{"type": "scatter", "symbolSize": JSCode("d => Math.sqrt(d[2]) * 2")}]
"itemStyle": {"color": JSCode("p => p.value < 0 ? '#e15759' : '#59a14f'")}
```

- String templates are often enough and need no JS: `"formatter": "{b}: {c} ({d}%)"`, `"formatter": "{value} °C"`.
- The `echarts` global is available inside functions (e.g. `echarts.format.addCommas(v)`, `echarts.time.format(v, '{yyyy}-{MM}-{dd}')`).
- It works in image exports too: they run in a real browser.
- `JSCode` executes arbitrary JavaScript in the notebook page. Only use trusted code.

## Maps

ECharts draws maps from GeoJSON registered under a name. In notecharts, put the GeoJSON itself where the name goes; it's registered automatically under a content hash, and a map used twice is embedded once.

```python
import json
hk = json.load(open("hong_kong.geojson"))

Chart({
    "tooltip": {"trigger": "item"},
    "visualMap": {"min": 0, "max": 100, "calculable": True, "inRange": {"color": palette("YlOrRd", 5)}},
    "series": [{"type": "map", "map": hk, "roam": True,
                "data": [{"name": "Central and Western", "value": 42}, {"name": "Wan Chai", "value": 17}]}],
})
```

- Works for `series.map`, `geo.map`, and GL's `geo3D.map` / `series-map3D.map`.
- GeoPandas: `"map": gdf`. Data names match each feature's `properties.name`; set `nameProperty` on the series or `geo` to match a different property: `"nameProperty": "NAME_EN"`.
- Scatter or lines on a map: put the map on `geo`, then `"coordinateSystem": "geo"` series with `[lon, lat, value]` data.
- SVG maps (`{"svg": ...}`) aren't supported.

```python
Chart({
    "geo": {"map": world_gdf, "roam": True, "itemStyle": {"areaColor": "#e5e7eb"}},
    "series": [{"type": "scatter", "coordinateSystem": "geo", "symbolSize": 6,
                "data": cities[["lon", "lat", "population"]].to_numpy()}],
})
```

## 3D (ECharts-GL)

ECharts-GL loads automatically. 3D options live at <https://echarts.apache.org/en/option-gl.html>.

```python
Chart({
    "grid3D": {}, "xAxis3D": {}, "yAxis3D": {}, "zAxis3D": {},
    "visualMap": {"dimension": 2, "min": z.min(), "max": z.max(), "inRange": {"color": palette("Viridis", 7)}},
    "series": [{"type": "scatter3D", "data": points, "symbolSize": 4}],   # points: (n, 3) array
}, height=600)
```

Other GL series: `bar3D`, `line3D`, `surface`, `scatterGL` (millions of 2D points), `graphGL`, `lines3D`, `map3D`, `polygons3D`, `flowGL`. Image export works for 3D charts too.

## Images and files

```python
image = chart.to_image("png")        # "png" (default), "jpeg" or "svg"; returns bytes
image                                # as a cell's last expression, shows the image
chart.save("figure.png")             # format from the suffix
chart.save("figure.jpeg")
chart.save("figure.svg")
chart.save("figure.html")            # the interactive fragment (needs internet to load ECharts)
chart.save("out.bin", format="png")  # explicit format
html = chart.to_html()               # <div> + <script>, for embedding in a page
```

- Images use the chart's `width` and `height`; a percentage width renders at the browser's default size, so pass numbers for exports: `Chart(..., width=800, height=450, pixel_ratio=2)`.
- PNG/JPEG are scaled by `pixel_ratio`; `pixel_ratio=2` or `3` for slides and papers.
- `.jpg` is not recognised as a suffix; use `.jpeg` or `format="jpeg"`.
- The background comes from the theme or the option's `backgroundColor`; animation is off, and the toolbox is left out.
- Exports run the chart in a local headless Chromium-based browser, in order: `$NOTECHARTS_BROWSER`, browsers on `PATH`, then known install locations (on Windows the WebView2 runtime comes first, then Chrome, Edge, Chromium and Brave; Playwright's Chromium last). On Colab, Docker or bare Linux, install one once:

```bash
pip install playwright && playwright install --with-deps chromium
```

- Libraries are downloaded once into a local cache (`%LOCALAPPDATA%\notecharts`, `~/Library/Caches/notecharts`, or `~/.cache/notecharts`), so exports work offline afterwards.

To produce a static image instead of an interactive chart in a cell, make the image the cell's last expression: `line(...).to_image()`.

## Editor support

In VS Code (Pylance) and PyCharm, option keys autocomplete inside `Chart({...})`, choices such as `"cubicOut"` are suggested, and hovering a key shows its ECharts documentation with a link. After `{"type": "bar", ...}` in `series`, bar-specific keys complete.

Annotate a variable as `Option` to also check its values:

```python
from notecharts import Option

options: Option = {"title": {"text": "Sales"}, "series": [{"type": "line", "data": [1, 2]}]}
```

Unknown keys are always allowed (newer ECharts options, extension series), so valid ECharts never fails to type-check. Jupyter and Colab's own completion don't use these types.

## Size and performance

- The options are compressed (columnar encoding + zstd). Numeric and timestamp columns in `dataset.source` or `data` arrays of 4+ rows are packed; 100,000 timestamped points take about 300 KB in the notebook.
- Round floats before charting (`df.round(2)`): fewer digits compress much better.
- For hundreds of thousands of points, use `"sampling": "lttb"` on line series, `"large": True` on bar/scatter series, or `scatterGL`.
- `"animation": False` speeds up very large charts.
