# Features: what ECharts can do

ECharts can do far more than the templates show. This file is arranged by what you want the chart to do. Find the goal in the index, then take the option keys or the example. Every example is plain ECharts options, so the [option reference](https://echarts.apache.org/en/option.html) documents each key, and `Option` types in notecharts complete and explain them in the editor. Features marked **v6** are new in ECharts 6, so older examples on the web won't show them.

What to draw comes from [patterns.md](patterns.md); how it looks comes from [looks.md](looks.md); the [rules](../SKILL.md#rules) hold throughout. Features are the means. Start every hand-written chart from [the baseline](#the-baseline), then add the [finishing touches](#finishing-touches) that fit.

## Index

| I want to… | Use | Keys |
|---|---|---|
| finish a hand-written chart (tooltip, save, zoom) | [the baseline](#the-baseline) | `tooltip`, `toolbox`, `dataZoom`, `legend` |
| format numbers, dates and long labels | [axes and numbers](#axes-and-numbers) | `axisLabel.formatter`, `valueFormatter`, `overflow` |
| show a third or fourth variable | [visual mapping](#show-more-variables) | `visualMap` (`inRange`: color, opacity), `symbolSize` by area |
| colour by threshold (above target, below zero) | [piecewise visual map](#show-more-variables) | `visualMap.pieces` |
| see every point of a dense category | [beeswarm, jitter](#untangle-dense-data) **v6** | `xAxis.jitter`, `jitterOverlap` |
| plot 100k+ points | [large mode, sampling](#untangle-dense-data) | `large`, `sampling: "lttb"`, `progressive` |
| show one huge value beside small ones | [axis breaks](#span-huge-ranges) **v6**, log axis | `yAxis.breaks`, `type: "log"` |
| mark a target, period, peak | [annotations](#annotate) | `markLine`, `markArea`, `markPoint` |
| label lines at their ends | [end labels](#annotate) | `endLabel` |
| stop labels colliding | [label layout](#annotate) | `labelLayout: {hideOverlap, moveOverlap}` |
| style parts of a label | [rich text](#annotate) | `label.rich`, `{style\|text}` |
| draw small multiples or a table of charts | [matrix](#lay-out-small-multiples-and-tables) **v6** | `matrix`, `coordinateSystem: "matrix"`, `coord` |
| show who connects to whom, and how much | [flows and networks](#show-flows-and-networks) | `chord` **v6**, `sankey`, `graph` |
| show open, high, low and close prices | `candlestick` with `"trigger": "axis"` | `data`: `[open, close, low, high]`, not OHLC order |
| show parts nested in parts | [hierarchies](#show-flows-and-networks) | `treemap`, `sunburst`, `tree` |
| let readers select, filter, highlight | [exploration](#let-readers-explore) | `brush`, `emphasis.focus`, `legend.selectedMode`, `axisPointer` |
| sync crosshairs and zoom across panels | [several panels](#several-panels) | `axisPointer.link`, `dataZoom.xAxisIndex` |
| step through years or scenarios | [timeline](#step-through-time) | `baseOption` + `options`, `timeline` |
| draw a mark ECharts doesn't have | [custom drawing](#draw-anything) | `pictorialBar`, `custom` + `renderItem`, `graphic` |
| work in greyscale or for screen readers | [accessibility](#make-it-accessible) | `aria.decal`, `aria.label.description` |
| fit narrow and wide containers | [responsive layout](#several-panels) | `baseOption` + `media` |
| get a vector figure | [renderer](#choose-a-renderer) | `renderer="svg"` |

## Setup

```python
import random
import pandas as pd
from notecharts import Chart, JS, palette, line, scatter

LOOK = {"width": 640, "height": 400, "theme": "light"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
regions = {"North": [12, 14, 13, 17, 19, 22, 24, 23, 27, 29, 31, 34],
           "South": [10, 11, 12, 12, 13, 13, 15, 14, 15, 16, 16, 17],
           "West": [8, 7, 9, 10, 9, 11, 10, 12, 11, 13, 12, 14]}
random.seed(1)
```

## The baseline

Templates add a tooltip, a toolbox and wheel zoom on their own. A hand-written `Chart` starts with none of them, and that is the commonest gap between a chart an agent writes and a finished one. Define these once and use them in every chart:

```python
NUMBER = JS("v => v == null ? '–' : v.toLocaleString(undefined, {maximumFractionDigits: 2})")
COMPACT = JS("v => new Intl.NumberFormat('en', {notation: 'compact'}).format(v)")  # 1.2k, 3.4M

TOOLTIP = {"confine": True, "valueFormatter": NUMBER}   # + "trigger": "axis" for line and bar
TOOLBOX = {"feature": {"saveAsImage": {"pixelRatio": 3}, "dataView": {"readOnly": True}, "restore": {}}}
ZOOM = [{"type": "inside"}]                              # + {"type": "slider"} only for long data
```

| Part | Add | Notes |
|---|---|---|
| `tooltip` | always | `"trigger": "axis"` for line, bar and candlestick, so one hover reads every series at that x; the default `"item"` for scatter, pie and everything else. `confine` keeps it inside narrow notebook cells, and `"order": "valueDesc"` lists the biggest series first. |
| `toolbox` | interactive charts | `saveAsImage` at 3× gives a crisp PNG, `dataView` shows the numbers as a table, and `restore` undoes zoom. Exports leave the toolbox out. |
| `dataZoom` | x axes with about 30+ points | Start with `inside` alone: wheel or pinch zoom, and drag to pan, with nothing added to the chart. Add `{"type": "slider"}` only when the data is long (hundreds of points, years of daily values), where readers need the overview strip to see where they are; it costs about 60 px of height. A scatter zooms both axes: `[{"type": "inside", "xAxisIndex": 0}, {"type": "inside", "yAxisIndex": 0}]`. Skip zoom for a dozen categories. |
| `legend` | two or more series that can't be [named on the chart](../SKILL.md#rules) | `"type": "scroll"` keeps many entries on one row. Lines take [end labels](#annotate) instead; one series needs neither. |
| `emphasis` | three or more lines or series | `"emphasis": {"focus": "series"}` fades the rest on hover, so one line can be followed through a tangle. |

The examples below use these four names.

## Finishing touches

Small options that separate a finished chart from a default one. Each is cheap; pick the ones the chart needs.

### Axes and numbers

- **Compact numbers:** `"axisLabel": {"formatter": COMPACT}` turns 1200000 into 1.2M. The tooltip keeps full precision through `valueFormatter`.
- **Units:** `"formatter": "{value}%"` on axis labels, or the unit in the axis `name` once (`"name": "$ thousands"`), never in every tick.
- **Counts:** `"minInterval": 1` stops an axis of people or orders showing 2.5.
- **Dates:** a `"type": "time"` axis with `"axisLabel": {"formatter": {"year": "{yyyy}", "month": "{MMM}", "day": "{d} {MMM}"}}` prints each level of date once: the year at January, months between.
- **Screen readers:** every chart describes itself: its title and subtitle, its type, and each series' values, or their count and ranges past ten. Say what it shows instead with `"aria": {"label": {"description": "Sales doubled in 2024"}}`.
- **Crowded labels:** `"axisLabel": {"hideOverlap": True}` drops labels that would collide.
- **Long category names:** names along the bottom wrap onto up to three lines by themselves, and slant when a word is wider than its category. `"axisLabel": {"width": 90, "overflow": "truncate"}` cuts them instead, and the tooltip shows the full name ([pattern](patterns.md#make-labels-easy-to-read)).
- **Lines meet the axes:** `"boundaryGap": False` on a category x axis starts the line at the y axis instead of half a step in.
- **Two value axes:** `"alignTicks": True` on the second axis lines its gridlines up with the first.

### Lines

- **Dots:** `"showSymbol": False` past a dozen points; the dot still appears under the cursor with an axis tooltip.
- **Steps:** `"step": "end"` for values that jump and hold: prices, rates, plan tiers.
- **Gaps:** `connectNulls` defaults to false, so missing values stay visible as gaps. Turn it on only when the gap means nothing.
- **Area:** a fill that fades to transparent (`areaStyle` with a linear gradient) reads as volume without hiding the gridlines.

### Bars

- **Width:** `"barMaxWidth": 40` keeps three bars from becoming slabs.
- **Values:** `"label": {"show": True, "position": "insideTop", "color": "#ffffff", "formatter": ...}` with compact numbers, placed by [the rule](../SKILL.md#rules); with many bars, label only the extremes or the one that matters. `"showBackground": True` draws a faint track behind each bar, for progress toward 100%.
- **Corners:** round only the outer end: `[4, 4, 0, 0]` on vertical bars, `[0, 4, 4, 0]` on horizontal ones.
- **Order:** horizontal bars read top-down, so `"yAxis": {"inverse": True}` puts the first (largest, after sorting) on top.
- **Entrance:** `"animationDelay": JS("i => i * 40")` raises bars one after another.

### Pies and donuts

- **Labels at the edge:** `"label": {"alignTo": "edge", "edgeDistance": 10, "formatter": "{b}\n{d}%"}` lines labels up in two neat columns with their leader lines.
- **Small slices:** group anything under about 3% into "Other" rather than letting labels collide; `"minShowLabelAngle": 5` hides the labels of slivers that remain.
- **Gaps between slices:** the looks part slices with an even border in their background colour. On another background, set `"itemStyle": {"borderColor": ...}` to it. `padAngle` (degrees) needs no colour, but its gaps widen towards the rim: barely on a donut, visibly on a full pie.
- **Donut centre:** the total or the key share as a centred rich-text `title` ([looks.md](looks.md#studio)).

### Several panels

- **Linked crosshairs:** `"axisPointer": {"link": [{"xAxisIndex": "all"}]}` moves the crosshair in every panel at once.
- **Linked zoom:** one `dataZoom` with `"xAxisIndex": [0, 1, 2]` zooms all panels together.
- **Comparable scales:** give every panel the same `min` and `max`, or the eye compares the wrong things.
- **Responsive layout:** put the options in `baseOption` and list overrides in `media`, each with a `query` such as `{"maxWidth": 500}`. ECharts applies the matching ones whenever the chart resizes, so a chart that fills a cell can move its legend below and drop labels when the cell narrows.

### Dense data on dark backgrounds

- `"blendMode": "lighter"` on a scatter makes overlaps brighter, so density glows instead of piling up.

### All together

A two-year daily series with compact numbers, year-then-month dates, sampling, and a zoom slider because it is long; a ranking with long names, compact value labels, outer-end corners and a staggered entrance; a donut with its labels aligned at the edges.

```python
dates = pd.date_range("2024-01-01", periods=730, freq="D")
visits = [round(1200 + 400 * (i / 365) + 300 * ((i % 7) < 5) + random.gauss(0, 120)) for i in range(730)]
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis"}, "toolbox": TOOLBOX,
    "dataZoom": ZOOM + [{"type": "slider"}], "grid": {"bottom": 80},  # 730 points: worth a slider
    "xAxis": {"type": "time", "boundaryGap": False,
              "axisLabel": {"formatter": {"year": "{yyyy}", "month": "{MMM}"}, "hideOverlap": True}},
    "yAxis": {"axisLabel": {"formatter": COMPACT}, "minInterval": 1},
    "series": [{"type": "line", "name": "visits", "data": list(zip(dates, visits)), "showSymbol": False,
                "sampling": "lttb", "lineStyle": {"width": 1.5}}],
}, **LOOK)
```

```python
teams = {"Customer Success and Support": 1840000, "Platform Engineering": 1520000, "Growth Marketing": 980000,
         "Data and Analytics": 760000, "Design": 410000}
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis", "axisPointer": {"type": "shadow"}}, "toolbox": TOOLBOX,
    "xAxis": {"type": "value", "show": False},                       # every bar is labelled
    "yAxis": {"type": "category", "data": list(teams), "inverse": True,
              "axisLabel": {"width": 130, "overflow": "truncate"}},
    "series": [{"type": "bar", "data": list(teams.values()), "barMaxWidth": 28,
                "itemStyle": {"borderRadius": [0, 4, 4, 0]},
                "label": {"show": True, "position": "insideRight", "color": "#ffffff", "formatter": JS(
                    "p => new Intl.NumberFormat('en', {notation: 'compact'}).format(p.value)")},
                "animationDelay": JS("i => i * 60")}],
}, **LOOK)
```

```python
Chart({
    "tooltip": TOOLTIP | {"trigger": "item"},
    "series": [{"type": "pie", "radius": ["40%", "62%"],
                "label": {"alignTo": "edge", "edgeDistance": 10, "formatter": "{b}\n{d}%"},
                "data": [{"name": "Search", "value": 41}, {"name": "Direct", "value": 23},
                         {"name": "Social", "value": 17}, {"name": "Email", "value": 11},
                         {"name": "Other", "value": 8}]}],
}, **LOOK)
```

## Show more variables

`visualMap` maps a value to colour or opacity. Its `dimension` picks the column (`2` is the third value of each point), and `inRange` lists the visual channels. Size is different: `inRange.symbolSize` scales the diameter, so area grows with the square of the value. Size bubbles with a `JS` function of the square root instead, as here.

```python
countries = [[random.uniform(1, 60), random.uniform(55, 85), random.uniform(1, 300)] for _ in range(40)]
Chart({
    "xAxis": {"name": "GDP per person ($k)", "nameLocation": "middle", "nameGap": 30},
    "yAxis": {"name": "Life expectancy", "scale": True},
    "tooltip": TOOLTIP, "toolbox": TOOLBOX,
    "dataZoom": [{"type": "inside", "xAxisIndex": 0}, {"type": "inside", "yAxisIndex": 0}],
    "series": [{"type": "scatter", "data": countries, "itemStyle": {"opacity": 0.7},
                "symbolSize": JS("v => Math.sqrt(v[2]) * 2.3")}],      # area ∝ population: 300 → 40 px
}, **LOOK)
```

Piecewise maps colour bands of values: here, the line is red wherever it drops below target. `seriesIndex` limits the map to one series. Give every piece both bounds (`gte` and `lt`): in ECharts 6.1, an open-ended piece on a line series fails with "Cannot read properties of undefined (reading 'coord')".

```python
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis"}, "toolbox": TOOLBOX,
    "xAxis": {"type": "category", "data": MONTHS, "boundaryGap": False}, "yAxis": {},
    "visualMap": {"show": False, "seriesIndex": 0, "dimension": 1,
                  "pieces": [{"gte": 0, "lt": 15, "color": "#e8506b"}, {"gte": 15, "lte": 100, "color": "#4766e5"}]},
    "series": [{"type": "line", "data": [18, 17, 14, 12, 13, 16, 19, 21, 18, 14, 17, 20],
                "markLine": {"symbol": "none", "data": [{"yAxis": 15, "name": "target"}],
                             "label": {"formatter": "target", "position": "insideEndTop"}}}],
}, **LOOK)
```

## Untangle dense data

**Beeswarm (v6):** on a category axis, `jitter` spreads points sideways by up to that many pixels, and `"jitterOverlap": False` packs them so none overlap. Every point stays visible, and the value axis stays exact. With `"jitterOverlap": True` the offsets are random: faster, for thousands of points.

```python
values = [[g, round(random.gauss(m, 1), 2)] for g, m in [("A", 5), ("B", 7), ("C", 6)] for _ in range(60)]
Chart({
    "tooltip": TOOLTIP, "toolbox": TOOLBOX,
    "xAxis": {"type": "category", "data": ["A", "B", "C"], "jitter": 40, "jitterOverlap": False},
    "yAxis": {"name": "score"},
    "series": [{"type": "scatter", "data": values, "symbolSize": 6}],
}, **LOOK)
```

**Many points:**
- **`scatter()` and `line()` do this themselves** past 5,000 points, except for a scatter with a `visualMap` or `JS` styles and a line with gaps, uneven x or stacks. In a `Chart`:
- **Scatter:** `"large": True` draws above `largeThreshold` (2000) points in one pass, one colour per series. Give it `"symbolSize": 3` and `"itemStyle": {"opacity": 0.2, "borderWidth": 0}`: density shows only under 4 px, and outlines hide it. Give each `dataZoom` `"filterMode": "none"`, or the chart goes blank when a zoom leaves a series no points. It needs canvas; SVG and PDF files show an even cloud, so save a PNG.
- **Lines:** `"sampling": "minmax"` keeps every peak while drawing two points per pixel. It bridges gaps, so leave it off for a line with missing values.
- **Rendering:** `"progressive"` draws in chunks, so the page stays responsive.
- **Payload:** notecharts compresses the data (see [api.md](api.md#size-and-speed)), but a million rows still makes a heavy notebook. Aggregate first when the reader needs the shape, not the points.

## Span huge ranges

**Axis breaks (v6)** cut a stretch out of a value axis and draw a torn edge, so one huge value can sit beside small ones. Clicking the break restores the true scale. Bars with a break no longer have lengths that match their values, so label them.

```python
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis", "axisPointer": {"type": "shadow"}}, "toolbox": TOOLBOX,
    "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed", "Thu", "Fri"]},
    "yAxis": {"breaks": [{"start": 80, "end": 900, "gap": "3%"}]},
    "series": [{"type": "bar", "data": [42, 51, 47, 960, 55], "label": {"show": True, "position": "top"}}],
}, **LOOK)
```

When the values span orders of magnitude throughout (populations, incomes), use a log axis instead: `"yAxis": {"type": "log"}`. Equal steps are then equal ratios, and every value stays honest.

## Annotate

Annotations belong to a series:
- **`markLine`:** lines at values (`{"yAxis": 15}`), statistics (`{"type": "average"}`) or between two points.
- **`markArea`:** spans, such as a recession or a promotion: `[[{"xAxis": "Mar"}, {"xAxis": "May"}]]`.
- **`markPoint`:** pins on `{"type": "max"}`, `{"type": "min"}` or a coordinate.

Each item takes its own `label` and style.

```python
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis"}, "toolbox": TOOLBOX,
    "xAxis": {"type": "category", "data": MONTHS}, "yAxis": {},
    "series": [{
        "type": "line", "data": regions["North"],
        "markArea": {"itemStyle": {"color": "rgba(0, 0, 0, 0.05)"},
                     "data": [[{"name": "campaign", "xAxis": "Apr"}, {"xAxis": "Jun"}]]},
        "markLine": {"symbol": "none", "lineStyle": {"type": "dashed"},
                     "data": [{"type": "average", "name": "average"}],
                     "label": {"formatter": "average {c}", "position": "insideEndTop"}},
        "markPoint": {"data": [{"type": "max", "name": "peak"}]},
    }],
}, **LOOK)
```

- **End labels:** `"endLabel": {"show": True, "formatter": "{a}  {c}"}` names a line at its last point and follows it as it animates. Hide the legend and widen `grid.right`.
- **Collisions:** `"labelLayout": {"hideOverlap": True}` drops labels that would overlap; `{"moveOverlap": "shiftY"}` nudges them apart instead. Use it on scatter and line labels.
- **Halo:** `"textBorderColor"` set to the background with `"textBorderWidth": 3` keeps a label legible where a line or gridline crosses it.
- **Rich text:** `"formatter": "{big|{c}}\n{small|{b}}"` with `"rich": {"big": {...}, "small": {...}}` styles parts of one label. Styles take `fontSize`, `fontWeight`, `color`, `backgroundColor`, `padding`, `borderRadius`, `width` and `align`, enough for badges, icons and two-line value labels.
- **Free text and shapes:** the `graphic` component draws text, rectangles and images at pixel positions, for source lines, logos and callouts.

## Lay out small multiples and tables

**Matrix (v6)** is a table layout. Its `x` and `y` give the column and row headers (hide them for plain panels). Anything with `"coordinateSystem": "matrix"` and a `coord` of `[column, row]` fills that cell: a grid with its axes, a pie, a title. The [small multiples pattern](patterns.md#show-each-one-on-its-own) is a worked example. Give each grid `"outerBoundsMode": "none"`, so every plot is the same size whether or not its axis labels show, and share axis limits, a linked axis pointer and zoom across the panels ([several panels](#several-panels)).

With matrix headers and a `heatmap` in its cells (`"coordinateSystem": "matrix"`, data `[column, row, value]`), a matrix is also a table of coloured values: a correlation or confusion matrix with real header cells. Rows nest by giving `y.data` items `children`. A `grid` list with pixel or percent positions still works for irregular layouts, such as the [two-panel figure](looks.md#academic).

## Show flows and networks

| Data | Series | Note |
|---|---|---|
| flows between groups, in both directions | `chord` **v6** | `data` (nodes) + `links` with `value`; `"lineStyle": {"color": "gradient"}` blends source into target |
| flows through stages (budget, funnel of users) | `sankey` | `nodes` + `links`; `"emphasis": {"focus": "adjacency"}` traces a path |
| who links to whom | `graph` | `"layout": "force"` or `"circular"`; size nodes by degree |
| a hierarchy as areas | `treemap`, `sunburst` | nested `children`; `"leafDepth"` and `levels` control drilling |
| a hierarchy as a tree | `tree` | `"orient": "LR"`, `"initialTreeDepth"` |

```python
leagues = ["Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1"]
transfers = [("La Liga", "Premier League", 30), ("Serie A", "Premier League", 22),
             ("Bundesliga", "Premier League", 18), ("Ligue 1", "La Liga", 12),
             ("Serie A", "La Liga", 9), ("Ligue 1", "Bundesliga", 7)]
Chart({
    "tooltip": TOOLTIP, "toolbox": TOOLBOX,
    "series": [{"type": "chord", "padAngle": 3, "label": {"show": True},
                "data": [{"name": n} for n in leagues],
                "links": [{"source": s, "target": t, "value": v} for s, t, v in transfers],
                "lineStyle": {"color": "gradient", "opacity": 0.4},
                "emphasis": {"focus": "adjacency"}}],
}, **LOOK)
```

## Let readers explore

Interaction works in the notebook and in HTML exports. Images keep only the first frame, so put the point in the static view and let interaction add detail. [The baseline](#the-baseline) covers tooltip, toolbox, zoom and legend; these go further:

- **Crosshairs:** `"axisPointer": {"type": "cross"}` in the tooltip adds both axes' readouts at the cursor, for reading exact values off a scatter or a dense line.
- **Zoom edges:** `"filterMode": "none"` on a `dataZoom` keeps lines continuous to the edges of the zoomed window instead of cutting them at the last point inside.
- **Highlight:** `"blurScope": "coordinateSystem"` limits the hover fade to one panel.
- **Select:** `"brush": {"toolbox": ["rect", "polygon", "clear"]}` selects points by drawing a region; `"brushLink": "all"` highlights the same rows in the other series.
- **Legend as a switch:** clicking a legend item toggles its series; `"selectedMode": "single"` shows one at a time, and `"selected": {"West": False}` starts with a series hidden.

```python
Chart({
    "tooltip": TOOLTIP | {"trigger": "axis", "order": "valueDesc", "axisPointer": {"type": "cross"}},
    "toolbox": TOOLBOX,
    "legend": {"top": 8, "type": "scroll"}, "grid": {"top": 48},   # twelve points: no zoom needed
    "xAxis": {"type": "category", "data": MONTHS, "boundaryGap": False}, "yAxis": {},
    "series": [{"type": "line", "name": n, "data": v, "emphasis": {"focus": "series"}}
               for n, v in regions.items()],
}, **LOOK)
```

## Step through time

A timeline holds one chart per step: `baseOption` has what stays fixed, and each entry in `options` has what changes. Readers play it or drag along the steps. ECharts animates the bars and points between steps, which shows change better than a grid of panels when there are many steps. Exports show the first step.

```python
Chart({
    "baseOption": {
        "tooltip": TOOLTIP | {"trigger": "axis"}, "toolbox": TOOLBOX,
        "timeline": {"axisType": "category", "data": ["2023", "2024", "2025"], "autoPlay": False},
        "xAxis": {"type": "category", "data": list(regions)}, "yAxis": {"max": 40},
        "series": [{"type": "bar", "label": {"show": True, "position": "insideTop", "color": "#ffffff"}}],
    },
    "options": [{"title": {"text": year}, "series": [{"data": values}]}
                for year, values in [("2023", [20, 15, 9]), ("2024", [26, 16, 11]), ("2025", [34, 17, 14])]],
}, **LOOK)
```

## Draw anything

- **`pictorialBar`:** bars drawn with a symbol: repeated (`"symbolRepeat": True`) for unit charts, or a custom path (`"symbol": "path://..."`) for icons ([ink look](looks.md#ink)).
- **`custom` series:** `renderItem` is a JavaScript function, written with `JS`. It receives each data item and returns shapes (rect, circle, polygon, text, or a group of them) in pixel space via `api.coord`. The histogram template is one, and so is the [radial weather year](recipes.md#seattle-day-by-day).
- **`graphic`:** free shapes and text at fixed positions, outside the data.

ECharts 6's published custom series (violin, contour, bar range, line range, segmented doughnut, stage) are separate JavaScript packages that register themselves with ECharts. notecharts doesn't load them, so `renderItem: "violin"` fails. Draw the shape with a `custom` series and a `JS` `renderItem` instead, or use the `boxplot` template for distributions.

## Make it accessible

- **Description:** every chart has one for screen readers, generated from the title, series and data. Write your own with `"aria": {"label": {"description": "..."}}`: the point first, then what is plotted.
- **`"aria": {"enabled": True, "decal": {"show": True}}`:** adds a hatch pattern per series, so print and colour-blind readers can tell series apart without colour. Customise them with `aria.decal.decals`, or per item with `itemStyle.decal` ([worked example](looks.md#worked-example-hatched-monochrome)).
- **Exported images** carry no description: give each one alt text where it's placed (`![...](chart.png)`, a slide's alt text field), written like the aria description, and offer the numbers (`dataView`, or the table beside it).

## Choose a renderer

| `renderer=` | Choose it for |
|---|---|
| `"canvas"` (default) | large data, effects, PNG and JPEG exports (always canvas) |
| `"svg"` | crisp vector figures (`chart.save("fig.svg")`), small charts, many charts on one page (less memory) |

A template's chart takes it afterwards, `bar(...).with_options(renderer="svg")`, and `set_defaults(renderer="svg")` sets it for every chart.

ECharts-GL (3D, `scatterGL`) always draws with WebGL; see [api.md](api.md#3d-echarts-gl).

## Not available from Python

These need JavaScript running against a live chart after it is drawn, which notecharts' one-shot rendering doesn't provide:
- **Events and actions:** `chart.on("click", ...)`, `dispatchAction`, and linking two charts.
- **Updates:** live data streaming, bar races (`realtimeSort` needs repeated `setOption`), and morphing between two charts (`universalTransition`).
- **Theme switching at runtime:** `setTheme` and following the system's dark mode. Choose a theme with `theme=` instead.
- **Dragging points** to edit data, and init options such as `useCoarsePointer`.
- **Registered custom series**, as above.

Inside one chart, the interactive parts all work: tooltips, zoom, brush, legend toggling and timeline playback. For a dashboard of linked charts, use a web framework instead.
