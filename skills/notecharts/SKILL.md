---
name: notecharts
description: Plots, charts and visualises data in Jupyter, VS Code notebooks and Colab with the notecharts Python library (Apache ECharts), and exports them as PNG, JPEG, SVG, PDF or HTML, or records their animation as GIF, MP4 or WebP. Use when a notebook needs a chart or dashboard (bar, line, scatter, histogram, boxplot, heatmap, pie, radar, maps, networks, 3D, anything in the ECharts gallery), when a chart should be clearer, publication-ready or styled with palettes, themes and fonts, or when converting an ECharts JavaScript example to Python.
---

# notecharts

notecharts renders [Apache ECharts](https://echarts.apache.org) in notebooks. An ECharts option is written as a Python dict, **exactly as in the ECharts docs**, and `Chart(options)` displays it. Templates (`bar`, `line`, …) build those options from a DataFrame in one line. Install with `pip install notecharts`.

## Workflow

Copy this list into your notes and work through it for every chart someone else will see:

1. **Explore, explain or show?** Exploring alone: a template, its defaults and tooltips are enough, and the [rules](#rules) still apply. Explaining: one point per chart, and as many charts as there are conclusions. Showing (a landing page, a post, a portfolio, a report's cover, "make it beautiful"): one point, and the chart is composed like a poster. Interaction (hover, zoom, a timeline) only helps where the reader will have the chart live, in a notebook or an HTML page, and needs more than one view; an image keeps only what's drawn.
2. **Choose the chart** by the relationship the point is about ([below](#choose-the-chart)).
3. **Find the pattern.** If the situation is in [patterns.md](references/patterns.md) (movers, gaps to a target, Likert scales, growth, forecasts, highlight one, small multiples, …), adapt its "but this" code.
4. **Choose the look** by where the chart ends up ([looks.md](references/looks.md#choose-a-look)); when nothing is said, `"light"` for exploring, and for the rest the look that suits the subject.
5. **Compose it**, unless you are exploring: decide what dominates, what goes and what fills the frame ([how](references/looks.md#compose-the-chart)). A theme changes colours and fonts, never the form; thin lines on a labelled grid look like a monitoring dashboard in every look. Start from the nearest [recipe](references/recipes.md).
6. **Build it.** A template when one fits; otherwise `Chart({...})` with [the baseline](references/features.md#the-baseline) and the [features](references/features.md) the point needs.
7. **Render it and look at the image:** `chart.save("check.png")`, then open the PNG. Code that looks right still collides, hides the point or falls back to the wrong font ([what to check](references/looks.md#check-it-by-looking)).
8. **Before you show it**, answer the [seven questions](#before-you-show-it). Fix and render again until each is yes.

## Choose the chart

Readers judge position most accurately, then length, then angle and area, then colour. Put the comparison the point is about on a shared axis.

| The point is about | Chart | In notecharts |
|---|---|---|
| change over time | line; bars for a few periods | `line(...)`; [difference](references/patterns.md#show-the-difference), [growth](references/patterns.md#compare-growth-on-one-scale), [seasons](references/patterns.md#show-the-seasons) |
| ranking | sorted horizontal bars, dot plot | `bar(..., horizontal=True)` on sorted data |
| magnitude | bars from zero; dots when the values are far from zero | `bar(...)`, `scatter` series on a category axis |
| deviation from a reference | diverging bars, a target line | [gap to a target](references/patterns.md#show-the-gap-to-a-target), [balance](references/patterns.md#show-the-balance) |
| part of a whole | sorted bars; a pie for 2–5 parts; a 100% bar per whole | [rank the parts](references/patterns.md#rank-the-parts); [one dot per unit](references/recipes.md#seats-in-parliament); `treemap`, `sunburst` when nested |
| distribution | histogram, boxes with their points, beeswarm | `histogram`, `boxplot`, [points behind the summary](references/patterns.md#show-the-points-behind-the-summary), [ridgeline](references/recipes.md#fuel-economy-ridges) |
| correlation | scatter; heatmap for a matrix | `scatter(...)`, `heatmap(df.corr())`, [density](references/patterns.md#show-the-density) |
| change between two states | slope chart, dumbbell | [movers](references/patterns.md#show-the-movers), [span](references/patterns.md#show-the-span) |
| where | choropleth of rates, tile map | `map` series ([tile map](references/recipes.md#tile-map)) |
| flow or connection | sankey, chord, network | [flows and networks](references/features.md#show-flows-and-networks), [a finished sankey](references/recipes.md#where-the-money-goes) |

## Rules

This section is their only statement. The first table is about honesty and legibility, and holds in every look, pattern and showpiece. The second makes ordinary charts easy to read; a [composed chart](references/looks.md#compose-the-chart) may trade one of those away when something on the chart does its job better, such as written values in place of gridlines.

### Always

| Rule | Why | How |
|---|---|---|
| Bars and areas start at zero | length or area is the value | no `min` on a bar's value axis; lines and dots may zoom (`"scale": True`); small differences far from zero: dots, not bars |
| Up means more | a reversed value axis reads as the opposite trend | no `inverse` on value axes (`inverse` on a category axis, to put the first item on top, is fine) |
| Dates on a time axis | category axes space irregular dates evenly | `"xAxis": {"type": "time"}` with `[date, value]` pairs or a date column |
| Ordered x gets a line; categories never do | a line between categories invents a trend | lines for time and ordered bins; bars or dots for categories |
| Missing is not zero | `fillna(0)` invents values | leave NaN in; it becomes a gap ([pattern](references/patterns.md#show-whats-missing)) |
| Normalise before comparing groups | totals mostly show which group is bigger | per capita, per 1,000, share; maps show rates, never raw counts |
| Stack only what adds up | sums of rates mean nothing; only the bottom layer has a flat baseline | stack counts and money; otherwise lines or small multiples |
| One y-axis | two scales make any two lines look related | [index to a common start](references/patterns.md#compare-growth-on-one-scale) |
| Scale bubbles by area | `symbolSize` is a diameter: double it, quadruple the area | `"symbolSize": JS("v => Math.sqrt(v[2]) * 4")`; never `visualMap` `inRange.symbolSize` |
| No 3D for 2D data | perspective distorts every value | 3D only for a real third dimension the reader can rotate |
| Smooth only monotonically | plain smoothing overshoots, drawing peaks that never happened | `"smooth": True` always with `"smoothMonotone": "x"`, or don't smooth |
| Hue must mean something | a hue per bar implies a difference that isn't there | one series, one hue; `"colorBy": "data"` only when colour encodes a variable; a gradient within one mark is finish, and fine |
| Same thing, same colour | readers carry colour meaning between charts | fix each category's colour across all charts; never reuse it for something else |
| Sequential runs light to dark; diverging needs a real centre | hue order doesn't read as quantity; rainbows draw false boundaries | `palette("Viridis", n)`; `palette("RdBu", n)` centred on 0 or the average |
| Never colour alone | 1 in 12 men confuse some hues; printers go grey | a second cue: label, pattern, shape; never red against green ([pattern](references/patterns.md#dont-rely-on-colour-alone)) |
| Text ≥ 12 px, horizontal | small or rotated text gets skipped | [wrap, shorten or flip the axis](references/patterns.md#make-labels-easy-to-read); category names along the bottom wrap by themselves, and slant only when a word is wider than its bar |

### Unless the composition does better

| Rule | Why | How |
|---|---|---|
| Lines wider than tall | slopes are what's read | about 2:1 for long time series |
| Sort unordered categories by value | the ranking shows at a glance | keep natural orders (months, ratings, age bands); sort boxes by median |
| Plot the quantity the point is about | readers won't subtract two lines or sum a stack in their heads | plot the difference, share or change itself |
| Grouped bars: few series, tight groups | past about 3 series the clusters blur | `"barGap": "10%"`; more series: small multiples |
| Log axis for skew and ratios | a few giants flatten the rest | `"type": "log"` when values span 100× or more; dots or lines, not bars |
| Fade dense scatters | overlap hides where points pile up | from ~1k points `"symbolSize": 4, "itemStyle": {"opacity": 0.3}`; past ~5k [hexbin](references/patterns.md#show-the-density) |
| Try two or three bin widths | one width can hide or invent peaks | `histogram(df, x="price", bins=10)`, then 30, then 60 |
| At most about 7 colours | past that, readers keep checking the key | [highlight one, grey the rest](references/patterns.md#highlight-one-grey-the-rest), fold into "Other", or facet |
| Name series on the chart | a legend makes readers match colours back and forth | lines: `endLabel` up to ~5; past that, [highlight one, grey the rest](references/patterns.md#highlight-one-grey-the-rest) or facet, even when exploring; a legend only where labels can't sit (bars, areas, scatter groups) |
| Bar values at the bar end | mid-bar text breaks the length | inside the end (`"insideTop"`/`"insideRight"`) when every bar holds its label in a colour that contrasts with the bar; just outside (`"top"`/`"right"`) otherwise; every bar labelled: hide the value axis |
| Labels over lines get a halo | gridlines and other series cut through text | `"textBorderColor"`: the background, `"textBorderWidth": 3` |
| Gridlines faint, across the value axis only | the eye reads values along them, nothing else | the looks do this; none at all when every value is labelled |
| Round for people | extra digits are noise | 2–3 significant digits, `27%` not `27.03%`; units in the axis name or tooltip |

## Before you show it

1. **One point?** Could a reader say it after five seconds, without hovering?
2. **Does the title say it**, and does the chart literally show what the title claims? A finding as the title when the chart makes one point for someone; plain words for what the data is in notebook work (loss curves, distributions, model checks), on dashboards and for live data, where the next run would make a finding false ([which title](references/patterns.md#or-name-the-data)).
3. **Does the eye land on the point?** Its context is quieter: grey, thinner or fainter. If every series matters, colour them all and name them on the chart.
4. **Is every label direct, horizontal and at least 12 px**, with no legend an end label could replace?
5. **Is it honest?** No bar axis off zero, gaps drawn through, dates on a category axis, two y-axes, stacked rates, raw totals where rates belong.
6. **Does it survive export and greyscale?** Key values written on, a second cue besides colour, and alt text for an exported image: the point in one sentence, then what is plotted.
7. **Is it more than a dashboard panel?** For a chart meant to explain or show, cover the title: if what's left could come from any monitoring tool, the theme changed and the form didn't. [Compose it](references/looks.md#compose-the-chart) again. (When exploring, or for an actual dashboard, that is the right form.)

## Templates

```python
import numpy as np
import pandas as pd
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar

rng = np.random.default_rng(0)
df = pd.DataFrame({"day": ["Mon", "Tue", "Wed", "Thu", "Fri"],
                   "sales": [120, 135, 128, 160, 172], "costs": [80, 90, 85, 95, 110]})
runs = pd.DataFrame({"epoch": [*range(1, 11)] * 2, "run": ["a"] * 10 + ["b"] * 10,
                     "val_loss": [*np.linspace(1.0, 0.3, 10), *np.linspace(1.0, 0.4, 10)]})
penguins = pd.DataFrame({"species": np.repeat(["Adelie", "Gentoo"], 50),
                         "bill_length": np.r_[rng.normal(39, 2.5, 50), rng.normal(47, 3, 50)],
                         "body_mass": np.r_[rng.normal(3700, 450, 50), rng.normal(5100, 500, 50)]})
```

```python
line(runs, x="epoch", y="val_loss", group="run")          # one line per run
line(runs, x="epoch", y="val_loss", facet="run")          # one panel per run, same axes
bar(df, x="day", y=["sales", "costs"], stack=True)        # one series per y column
bar(df.sort_values("sales"), x="day", y="sales", horizontal=True)
scatter(penguins, x="bill_length", y="body_mass", group="species")  # z="depth" for 3D
histogram(penguins, x="body_mass", group="species", normalize=True)   # shares, on shared bins
boxplot(penguins, x="species", y="body_mass")
heatmap(penguins.corr(numeric_only=True))                 # or a 2D array; or heatmap(df, x=..., y=..., value=...)
pie({"Apples": 40, "Pears": 25})                         # or pie(df["fruit"].value_counts())
radar(axes=["speed", "quality", "cost"], values={"Alpha": [80, 70, 60], "Beta": [65, 90, 75]}, max=100)
```

- **Data rule:** with `data` (a pandas or polars DataFrame, or a dict of columns), `x`/`y`/… are column names; without it, they are the values themselves. A Series, array or list as `data` is the values to draw (`histogram(df["price"])`, `bar(df["city"].value_counts())`), and `x` left out is the pandas index, or 0, 1, 2, …. `facet="column"` (bar, line, scatter, histogram, boxplot) draws one panel per value on shared axes, and `facet=("row_column", "column_column")` a grid; `None` on a side keeps one row or column. A list of `y` columns makes one series each; a dict `{"Label": "column"}` names them. `bar` takes one row per bar: aggregate with `groupby` first.
- **Shared keywords:** `title`, `palette` (a name, `"Viridis_r"` reversed, or a list), `options` (deep-merged on top; a `"series"` dict applies to every series), `theme`, `width` and `height`. Arguments past `x` and `y` are keyword-only.
- **pandas `.plot`:** after `pd.options.plotting.backend = "notecharts"`, `df.plot(...)` returns the same templates' charts; unsupported pandas keywords raise.
- **Later, or beyond a template:** `chart.with_options({...}, theme=..., renderer=...)` returns a copy with more options merged in, the same as `options=`. When a merge can't say it, `chart.to_python()` prints the `Chart(...)` call the template built, to edit.

Every signature: [api.md](references/api.md#templates).

## Chart

```python
from notecharts import Chart, JS

Chart({
    "title": {"text": "Sales passed costs every day"},
    "tooltip": {"trigger": "axis", "confine": True},
    "toolbox": {"feature": {"saveAsImage": {"pixelRatio": 3}, "dataView": {"readOnly": True}, "restore": {}}},
    "dataset": {"source": df},                    # DataFrame rows; the index is NOT included
    "xAxis": {"type": "category"},
    "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v.toLocaleString()")}},
    "series": [{"type": "bar", "encode": {"x": "day", "y": "sales"}, "name": "Sales"},
               {"type": "bar", "encode": {"x": "day", "y": "costs"}, "name": "Costs"}],
}, height=400)
```

`Chart(options, *, theme=None, width=None, height=None, renderer=None, pixel_ratio=None)`: by default `"light"`, 700 × 500 px, `"canvas"` and `"auto"` (the screen's pixel ratio in the notebook, 2 for images and 1 for videos), unless `set_defaults(...)` at the top of the notebook changed them. Numbers are pixels. The chart displays as a cell's last expression or with `chart.show()`, which in a script opens it in the web browser, and the options dict is never modified. Python values stand in for JSON, **recognised by type**:

- pandas and polars DataFrames become row objects (for `dataset.source`, with `encode` picking columns by name); `df.reset_index()` keeps a pandas index.
- numpy arrays and Series become lists; dates become ISO strings; NaN, inf, NaT and `pd.NA` become `null` (a gap); pandas periods and intervals become their text (`"2025-01"`, `"(0, 10]"`).
- GeoJSON, GeoDataFrames and shapely shapes go **where the map name goes**: `"map": gdf`. There is no `registerMap`.
- `JS("...")` is raw JavaScript for formatters, `renderItem` and other functions. It runs in the notebook: only trusted code.

Prefer `dataset` + `encode` for DataFrames; plain `data` lists when items need their own style or label. A near miss of an ECharts key (`"itemstyle"`) raises an `OptionWarning` naming the right one: fix it, since ECharts ignores unknown keys. Look keys up at <https://echarts.apache.org/en/option.html> (3D: <https://echarts.apache.org/en/option-gl.html>). Full API, maps, 3D and editor types: [api.md](references/api.md).

## Export and live charts

```python
chart = bar(df, x="day", y="sales")
chart.to_image("png")      # bytes; displays as an image when it's the cell's last expression
chart.save("chart.svg")    # format from the suffix: .html, .png, .jpg, .svg or .pdf
chart.save("chart.html")   # a whole page that embeds ECharts and the fonts, so it opens offline
chart.save("chart.mp4")    # the animation, recorded: .gif, .mp4 or .webp; to_video() for bytes
```

- **A social post** is `theme="studio"` laid out at half size with double the pixels: `width=540, height=675` and `.with_options(pixel_ratio=2)` save 1080 × 1350 (4:5, the feed's largest format); `540 × 540` for a square. Type sizes: [looks.md](references/looks.md#studio).
- Images render in a local headless Chromium-based browser (`NOTECHARTS_BROWSER` picks one). With none installed (Colab, Docker, a server): `notecharts.install_browser(with_deps=True)` once; `with_deps` installs the system libraries Linux lacks with `apt-get`, and does nothing elsewhere.
- **A video** records what the options animate: the entry, or a `timeline` with `autoPlay`, played once, then holds the end for a second. MP4 for slides and posts, GIF where only images go. It needs ffmpeg on `PATH` or `pip install "notecharts[video]"`. Details: [api.md](references/api.md#video).
- The first render in a notebook needs internet (jsDelivr, Google Fonts); exports and saved pages cache both and then work offline.
- A chart that follows a loop: `handle = display(display_id=True)`, then `handle.update(chart)` each step. A chart that animates between updates and reports clicks (`w.on_click(callback)`): `chart.widget()` (`pip install "notecharts[widget]"`). Details: [api.md](references/api.md#live-charts).

## Styling

- `theme=`: a look, `"light"` (the default) and `"dark"`, `"editorial"`, `"academic"`, `"ink"`, `"ink-dark"`, `"studio"`; ECharts' stock `"echarts"` or `"echarts-dark"`; or a theme dict, such as `theme("light", font="Inter", colors="Set2")`, which adjusts a look. Each look brings its own Google Font. Choosing, adapting and designing looks: [looks.md](references/looks.md).
- `palette("Viridis", 5)` gives colours for `"color"` (`palette("Set2")` a qualitative palette's own); `gradient("Plasma")` a gradient for any single colour option. `browse_palettes()` shows all 185.
- Any `fontFamily` loads from Google Fonts: `"textStyle": {"fontFamily": "Inter"}` for one chart, or `theme("light", font="Inter")` for a whole look.

## Converting ECharts JavaScript examples

`from_js("...")` does it for you: paste the whole example and it returns the `Chart(...)` code (it runs the JavaScript, without network access, so check any `JS` function that reads a variable from outside itself). By hand, copy the `option = {...}` object and translate the JavaScript syntax only; never rename current keys:

| JavaScript | Python |
|---|---|
| `true` / `false` / `null` | `True` / `False` / `None` |
| `function (p) { ... }`, `p => ...` | `JS("function (p) { ... }")` |
| `new echarts.graphic.LinearGradient(0, 0, 0, 1, [...])` | `{"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [...]}` or `gradient(...)` |
| `echarts.registerMap('HK', geoJson)` + `map: 'HK'` | `"map": geo_json` |
| `myChart.setOption(option)` | `Chart(option)`; the reverse, for a web page, is `chart.to_js()` |
| data computed in JS loops | compute it in Python, pass lists, arrays or DataFrames |
| `myChart.on(...)`, `setInterval`, `dispatchAction` | no equivalent; keep the declarative part ([what's not available](references/features.md#not-available-from-python)) |

Examples written before ECharts 5 carry keys that are deprecated now. Update them while converting:

| Old | Now |
|---|---|
| `itemStyle: {normal: {...}, emphasis: {...}}` | `itemStyle: {...}` and a separate `emphasis: {itemStyle: {...}}` (same for `label`, `lineStyle`) |
| `barBorderRadius` | `itemStyle.borderRadius` |
| `grid.containLabel: true` | `grid.outerBoundsMode: "same"` (the looks set it) |
| a grey bar series behind the data, for a track | `"showBackground": True` on the bar series |
| `textStyle` inside `label`, `axisLabel` | the text keys directly on `label`, `axisLabel` |
| `hoverAnimation` | `emphasis.scale` |

Finished charts that combine a pattern, a look and features: [recipes.md](references/recipes.md). Problems and their fixes: [api.md](references/api.md#problems).
