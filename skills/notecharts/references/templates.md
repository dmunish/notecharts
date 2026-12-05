# Templates

Templates turn data into a `Chart` with readable ECharts options. They exist for what notebook users plot every day (exploratory analysis, ML, the social sciences, coursework), and for charts where building the options is the hard part (binning, quartiles, correlation scales).

```python
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar
```

## Data references

One rule for every template:

- **With `data`** (a DataFrame, or a dict of equal-length columns), each reference is a **column name**.
- **Without `data`**, each reference is the **values** themselves (a list, array or Series).
- For `y` (and boxplot's `y`): a single reference makes one series, a **list** makes one series per column, and a **dict** `{"Series name": reference}` names them.
- `group="column"` (bar, line, scatter) makes one series per distinct value of that column, for long-format data.

```python
bar(df, x="day", y="sales")                              # columns of df
bar(x=["Mon", "Tue"], y=[3, 5])                          # plain values
bar(df, x="day", y=["sales", "costs"])                   # two series
bar(df, x="day", y={"Revenue": "sales", "Spend": "costs"})  # two named series
line(long_df, x="epoch", y="loss", group="run")          # one series per run
```

Columns of different lengths raise `ValueError("Columns differ in length")`.

## Shared keywords

Every template accepts these (declared once, in `Style`, so editors autocomplete them):

| Keyword | Meaning |
|---|---|
| `title` | chart title text |
| `palette` | a palette name (`"Viridis"`), a list of colours, or `palette()` keywords as a dict: `{"palette": "Viridis", "reverse": True}` |
| `font` | font family for all text, loaded from Google Fonts |
| `options` | ECharts options **deep-merged on top** of what the template built |
| `width`, `height`, `theme`, `renderer`, `pixel_ratio` | passed to `Chart`; templates default to `width=700`, `theme="notecharts"` |

### `options`: adjusting a template

`options` is a deep merge: dicts merge key by key, other values replace. **One extra rule:** a `"series"` *dict* applies to every series.

```python
bar(df, x="day", y=["sales", "costs"],
    options={
        "legend": {"top": 0},                       # merges into the template's legend
        "series": {"label": {"show": True}},        # every series gets labels
        "yAxis": {"name": "USD"},
    })
```

A `"series"` *list* replaces the series entirely. To change one series, take `chart.options`, edit, and build a `Chart` (see below).

### Going beyond a template

```python
chart = line(df, x="date", y="price")
print(chart.options)                       # plain ECharts options
options = chart.options                    # plain dicts and lists
options["series"][0]["markLine"] = {"data": [{"type": "average"}]}
Chart(options, width=700, theme="notecharts")
```

## bar

```python
bar(data=None, x=None, y=None, *, group=None, stack=False, horizontal=False, **style)
```

Bars of one or more `y` series over the categories in `x`.

- `stack=True` piles the series (`stack: "total"`).
- `horizontal=True` lays bars sideways, first category on top (category axis on `y`, inverted).
- Ungrouped bars use `dataset` + `encode`; grouped ones use per-series `data`.

```python
bar(survey, x="question", y=["agree", "neutral", "disagree"], stack=True, horizontal=True, palette="RdYlGn")
bar(importances.sort_values("importance", ascending=False).head(15),
    x="feature", y="importance", horizontal=True, title="Feature importance")
bar(sales, x="month", y="revenue", group="region")
```

## line

```python
line(data=None, x=None, y=None, *, group=None, **style)
```

The x axis follows the data: numbers get a **value** axis (epochs, iterations), dates and timestamps a **time** axis, anything else **categories**. On value and time axes, points are hidden and vertical grid lines dropped, so dense lines stay clean.

```python
line(history, x="epoch", y=["loss", "val_loss"], title="Training")
line(prices, x="date", y="close")                           # time axis
line(runs, x="step", y="reward", group="seed", palette="Tableau")
```

For an area chart: `options={"series": {"areaStyle": {}}}`. For a smooth line: `options={"series": {"smooth": True}}`.

## scatter

```python
scatter(data=None, x=None, y=None, z=None, *, group=None, **style)
```

Points at (`x`, `y`); with `z`, a 3D scatter (`scatter3D`, ECharts-GL, with `grid3D`). Axes are scaled to the data (`scale: True`), not forced to zero. One colour per `group` value.

```python
scatter(iris, x="sepal_length", y="petal_length", group="species")
scatter(embedding, x="umap_1", y="umap_2", group="cluster", options={"series": {"symbolSize": 4}})
scatter(points, x="x", y="y", z="z")
```

## histogram

```python
histogram(data=None, x=None, *, bins=20, **style)
```

Counts of `x` in `bins` equal-width bins, or between given edges (`bins=[0, 10, 50, 100]`). Missing values are skipped; the top edge falls in the last bin. Drawn as a `custom` series with bars spanning each bin edge to edge, on a value axis.

```python
histogram(df, x="age", bins=30, title="Age")
histogram(x=residuals, bins=50)
```

## boxplot

```python
boxplot(data=None, x=None, y=None, **style)
```

Box-and-whisker plots: one box per `x` group, one per column in a list of `y`, or a single box. Quartiles use linear interpolation (numpy's default); whiskers reach the furthest points within 1.5 IQR; points beyond are drawn as grey outliers. Groups keep the order they first appear in.

```python
boxplot(tips, x="day", y="tip")
boxplot(scores, y=["math", "reading", "writing"])
boxplot(y=values)
```

## heatmap

```python
heatmap(data=None, x=None, y=None, value=None, **style)
```

Coloured cells: `value` at each (`x`, `y`) pair, or a whole matrix when only `data` is given (columns across, index down), such as `df.corr()` or a confusion matrix DataFrame.

- Values on both sides of zero get a **diverging** scale (`RdBu`, reversed) centred on zero, symmetric (−1…1 for correlations).
- Otherwise the theme's **sequential** scale (`gradientColor`: Teal in `"notecharts"`, ink in `"paper"`); dark themes run it dark to bright.
- Cells are labelled (2 decimals, no `-0`) up to 200 cells; more than 8 columns rotate the labels 45°.
- `palette=` overrides the scale.

```python
heatmap(df.corr(numeric_only=True), title="Correlation")
heatmap(pd.DataFrame(confusion, index=labels, columns=labels), palette="Blues")
heatmap(activity, x="hour", y="weekday", value="count")
```

## pie

```python
pie(data=None, names=None, values=None, **style)
```

Slices sized by `values`, labelled by `names`; or `values={"name": value, ...}`.

```python
pie(market, names="company", values="share")
pie(values={"Yes": 62, "No": 30, "Unsure": 8}, title="Survey")
pie(market, names="company", values="share", options={"series": {"radius": ["40%", "70%"]}})  # donut
```

## radar

```python
radar(data=None, axes=None, names=None, values=None, max=None, **style)
```

One polygon per row of `data` over the `axes` columns (default: all columns except `names`), or per entry of `values={"series": [value per axis]}`. `max` sets axis maximums: one number for all, a list, or `{"axis": max}`; ECharts picks them otherwise.

```python
radar(players, names="player", axes=["pace", "shooting", "passing"], max=100)
radar(axes=["speed", "power", "skill"], values={"A": [7, 5, 9], "B": [6, 8, 4]}, max=10)
```

## What templates set, and what the theme sets

Templates add only what a theme can't: the dataset, encodings, axis types, tooltip triggers and a toolbox (restore, and save as image at 3× resolution). `bar` and `line` also enable scroll-wheel zoom on the category or x axis (`dataZoom` of type `inside`) and toolbox buttons to switch between line, bar and stacked. The look (font sizes, grid, legend position, colours, line widths, pie radius, boxplot style) lives in the `"notecharts"` theme. So `theme="light"` on a template gives stock ECharts styling with the same data, and a custom theme dict restyles every template at once.
