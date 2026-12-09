# Recipes

Finished charts, each built from three decisions: a pattern from [patterns.md](patterns.md) (what the chart says), a look from [looks.md](looks.md) (how it sounds) and the features from [features.md](features.md) that carry it. Each recipe names those three, says why each design choice was made, and runs as written on illustrative data. To adapt one, swap the data and keep the reasons. To restyle one, change its theme and the colour constants, then look again. Colours beyond a look's roles come from [`palette()` variants](api.md#colour): the dark clean web recipes build each chart's fills, rims, glows and fades from one palette.

Titles come in two kinds, and the recipes use both ([patterns.md](patterns.md#say-the-point-in-the-title)). A chart that makes one point states it ("No party won a majority"). A dashboard or a chart to explore says plainly what the data is ("Checkout API latency"). Most charts here have no subtitle: one appears only where the headline needs its measure, in a few words.

| Recipe | Chart | Look | Title |
|---|---|---|---|
| [Stock explorer](#stock-explorer--clean-web) | lines with fades, hover focus | notecharts | descriptive |
| [Stock explorer, explained](#stock-explorer-explained--editorial) | indexed lines, log axis | editorial | finding |
| [Annotated line](#annotated-line--editorial) | line, events, levels | editorial | finding |
| [Tile map](#tile-map--editorial) | map from GeoJSON | editorial | finding |
| [Parliament](#parliament--editorial) | half donut | editorial | finding |
| [Regression figure](#regression-figure--academic) | scatter, fit, band, residuals | academic | none (caption) |
| [Forest plot](#forest-plot--academic) | custom series, log axis | academic | none (caption) |
| [KPI strip](#kpi-strip--paper) | big numbers, sparklines | paper | labels |
| [Radar](#radar--paper) | radar | paper | finding |
| [Service dashboard](#service-dashboard--clean-web-dark) | linked panels, band, zoom | notecharts-dark | descriptive |
| [Glowing radar](#glowing-radar--clean-web-dark) | radar, hover states | notecharts-dark | finding |
| [Neon pie](#neon-pie--clean-web-dark) | pie, gradients, glow | notecharts-dark | descriptive |
| [Dependency network](#dependency-network--clean-web-dark) | force graph | notecharts-dark | descriptive |
| [Income race](#income-race--clean-web-dark) | two-line race, recorded as MP4 | notecharts-dark | finding |
| [Noise cloud in 3D](#noise-cloud-in-3d--studio) | scatter3D, sliced field | studio | descriptive |
| [Contribution calendar](#contribution-calendar--a-custom-look) | calendar heatmap | custom theme | descriptive |

## Setup

```python
import json

import numpy as np
import pandas as pd
from notecharts import Chart, JS, gradient, palette

rng = np.random.default_rng(7)
NUMBER = JS("v => v == null ? '–' : v.toLocaleString(undefined, {maximumFractionDigits: 2})")
COMPACT = JS("v => new Intl.NumberFormat('en', {notation: 'compact'}).format(v)")
TOOLTIP = {"confine": True, "valueFormatter": NUMBER}
TOOLBOX = {"feature": {"saveAsImage": {"pixelRatio": 3}, "dataView": {"readOnly": True}, "restore": {}}}
ZOOM = [{"type": "inside"}]


def source(text, color="#666666", font=None):
    """A source line at the bottom left, as a graphic: charts that are read need their source."""
    return {"type": "text", "left": 24, "bottom": 16,
            "style": {"text": text, "fill": color, "fontSize": 12, "fontFamily": font}}
```

## Stock explorer · clean web

**Pattern:** several series to explore, none singled out. **Look:** `notecharts`. **Features:** one `dataset` with an `encode` per series, a fade under every line, `emphasis.focus` on hover, inside zoom, a vertical toolbox, timed animation.

- A descriptive title and a legend: the reader hunts for their own story, so no line is privileged. Hovering a line or its legend entry greys the others, which does the highlighting the title would otherwise do.
- Each fade runs from the line's own colour to the same colour fully transparent (`c + "00"`), so the line stays the sharpest edge. At rest the fades are faint (`opacity: 0.25`): five full fades stack into mud where the lines bunch up, and the tallest one tints everything under it. Hovering a line brings its fade up to full and sinks the others (`blur`), so the fade marks the series in focus.
- Google listed in 2004: its column is empty before then and the line starts there. `fillna(0)` would draw it crashing from zero.
- The legend sits top right beside the title, freeing the bottom for the plot; the toolbox stands vertically in the margin. Its switches redraw the lines as bars or a stack with a morphing animation: a way to explore, not a view to publish, since prices don't add up. Animation is short (600 ms, `cubicInOut`): long enough to show the lines grow from the axis, short enough not to make an explorer wait.

```python
from vega_datasets import data

stocks = data.stocks().pivot(index="date", columns="symbol", values="price").reset_index()
tickers = list(stocks.columns[1:])
colors = palette("Plasma", len(tickers))
Chart({
    "title": {"text": "Tech sector performance", "subtext": "Monthly closing price, 2000–2010"},
    "color": colors,
    "dataset": {"source": stocks},
    "tooltip": {"trigger": "axis", "valueFormatter": JS("v => v == null ? '–' : '$' + v.toFixed(2)"),
                "shadowColor": "rgba(0, 0, 0, 0.4)", "shadowOffsetY": 4},
    "toolbox": {"orient": "vertical", "feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3},
                                                  "magicType": {"type": ["bar", "stack"]}}},
    "dataZoom": ZOOM,
    "legend": {"top": 30, "right": "7%", "bottom": "auto", "itemGap": 18},
    "grid": {"top": 110, "left": "5%", "right": "7%", "bottom": 48},
    "xAxis": {"type": "time", "axisLabel": {"margin": 16, "hideOverlap": True}},
    "yAxis": {"axisLabel": {"formatter": "${value}", "hideOverlap": True}},
    "animationDuration": 600, "animationEasing": "cubicInOut",
    "series": [{"type": "line", "name": t, "encode": {"x": "date", "y": t}, "showSymbol": False,
                "lineStyle": {"width": 3}, "areaStyle": {"color": gradient([c, c + "00"], alpha=0.5), "opacity": 0.25},
                "emphasis": {"focus": "series", "areaStyle": {"opacity": 1}}, "blur": {"areaStyle": {"opacity": 0.05}}}
               for t, c in zip(tickers, colors)],
}, theme="notecharts", width=800, height=500)
```

## Stock explorer, explained · editorial

The same data for a reader with five seconds. **Pattern:** [compare growth on one scale](patterns.md#compare-growth-on-one-scale), [highlight one, grey the rest](patterns.md#highlight-one-grey-the-rest). **Look:** editorial. **Features:** a log axis in base 2, `endLabel`s with `labelLayout`, a title computed from the data.

- Prices in dollars compare companies by share price, which means nothing. Dividing each by its price when Google listed makes every line start at 1×, so height is growth.
- On a log axis in base 2 each gridline doubles, so equal slopes are equal growth rates and the small movers aren't flattened against the floor.
- The winner is found, not assumed: the title and the one coloured line both come from `best`. The rest are grey and named at their ends, so no legend is needed.

```python
since = stocks[stocks["date"] >= "2004-08-01"].set_index("date")
growth = (since / since.iloc[0]).round(3)
best = growth.iloc[-1].idxmax()
ACCENT, GREY, MUTED = "#1f4e79", "#bdbab3", "#666666"
Chart({
    "title": {"text": f"{best} grew {growth[best].iloc[-1]:.0f}-fold in the five years after Google listed",
              "subtext": "Share price as a multiple of its August 2004 price, log scale"},
    "tooltip": TOOLTIP | {"trigger": "axis", "valueFormatter": JS("v => v.toFixed(2) + '×'")},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "legend": {"show": False},
    "grid": {"top": 104, "right": 72, "bottom": 56},
    "dataset": {"source": growth.reset_index()},
    "xAxis": {"type": "time"},
    "yAxis": {"type": "log", "logBase": 2, "min": 0.5, "max": 16,
              "axisLabel": {"formatter": "{value}×", "inside": True, "verticalAlign": "bottom", "margin": 0,
                            "textBorderColor": "#fbfaf7", "textBorderWidth": 3}},
    "series": [{
        "type": "line", "name": t, "encode": {"x": "date", "y": t}, "showSymbol": False,
        "color": ACCENT if t == best else GREY, "lineStyle": {"width": 3 if t == best else 1.5},
        "z": 3 if t == best else 2, "emphasis": {"focus": "series"},
        "endLabel": {"show": True, "formatter": "{a}", "fontWeight": 700 if t == best else 400,
                     "color": ACCENT if t == best else MUTED},
        "labelLayout": {"moveOverlap": "shiftY"},
    } for t in tickers],
    "graphic": [source("SOURCE: VEGA DATASETS", MUTED)],
}, theme="editorial", width=720, height=460)
```

## Annotated line · editorial

**Pattern:** say the point in the title, annotate the events that explain it. **Look:** editorial. **Features:** `markLine` events and level segments, `markArea` periods, labels on the rules.

- The headline is the finding; the dashed level of each era *shows* "twice as fast", so the reader doesn't have to estimate it from a noisy line.
- Events are labelled where they happen, not in a legend. The recurring holiday spike is shaded once per year and named once, so it reads as season, not trend.
- The y axis starts at zero, so "twice as fast" is also twice as close to the floor; its labels sit outside the plot, because the first era runs along the 4-day gridline and an inside label would sit under the line. The subtitle is there because the headline needs its measure: what "fast" was measured in.
- The data ends before the third holiday season. A chart that ends on a spike invites "is it getting worse?", which the headline can't answer.

```python
weeks = pd.date_range("2023-01-02", periods=150, freq="W-MON")
eras = [("2023-01-02", "2023-10-02"), ("2023-10-02", "2024-11-04"), ("2024-11-04", "2025-11-10")]
level = np.select([weeks < eras[1][0], weeks < eras[2][0]], [4.3, 3.2], 2.1)
holiday = (weeks.month == 12) | ((weeks.month == 11) & (weeks.day > 20))
days = (level + 0.8 * holiday + rng.normal(0, 0.12, len(weeks))).round(2)
NAVY, INK, MUTED = "#1f4e79", "#121212", "#666666"

levels = [[{"coord": [a, m], "lineStyle": {"type": "dashed", "color": NAVY},
            "label": {"position": "insideMiddleTop", "formatter": f"{m:.1f} days", "color": NAVY,
                      "fontWeight": 600, "textBorderColor": "#fbfaf7", "textBorderWidth": 3}}, {"coord": [b, m]}]
          for a, b in eras for m in [days[(weeks >= a) & (weeks < b) & ~holiday].mean().round(1)]]
events = [{"xAxis": d, "label": {"formatter": text}} for d, text in
          [(eras[1][0], "First regional\ndepot opens"), (eras[2][0], "Second depot\nopens")]]
peaks = [[{"xAxis": f"{y}-11-20", "name": "Holiday\npeak" if y == 2023 else ""}, {"xAxis": f"{y + 1}-01-01"}]
         for y in (2023, 2024)]
Chart({
    "title": {"text": "Deliveries got twice as fast, in two steps",
              "subtext": "Average days from order to doorstep"},
    "tooltip": TOOLTIP | {"trigger": "axis", "valueFormatter": JS("v => v.toFixed(1) + ' days'")},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "grid": {"top": 120, "left": 44, "right": 40, "bottom": 56},
    "xAxis": {"type": "time", "min": "2023-01-01",
              "axisLabel": {"formatter": {"year": "{yyyy}", "month": "{MMM}"}, "hideOverlap": True}},
    "yAxis": {"min": 0, "max": 5, "interval": 1},
    "series": [
        {"type": "line", "name": "Days", "data": list(zip(weeks, days)), "showSymbol": False,
         "color": NAVY, "lineStyle": {"width": 2},
         "markArea": {"silent": True, "itemStyle": {"color": "rgba(18, 18, 18, 0.05)"},
                      "label": {"position": "insideTop", "color": MUTED, "fontSize": 12}, "data": peaks},
         "markLine": {"silent": True, "symbol": "none", "data": events + levels,
                      "lineStyle": {"color": INK, "type": "solid", "width": 1},
                      "label": {"position": "end", "color": INK, "fontSize": 12, "lineHeight": 15}}},
    ],
    "graphic": [source("SOURCE: ILLUSTRATIVE DATA", MUTED)],
}, theme="editorial", width=720, height=460)
```

## Tile map · editorial

**Pattern:** show where, with every region the same size. **Look:** editorial. **Features:** a `map` series from GeoJSON built in Python, a piecewise `visualMap` as the key.

- A tile grid gives Rhode Island the same weight as Texas, so the reader compares values, not land area. Real borders are the same code with a real GeoJSON or GeoDataFrame as `"map"`.
- Five bins, not a continuous ramp: readers can name a bin ("60–80%") and find it again in the key, which sits under the headline where the eye already is.
- One hue from pale to navy; labels flip to white on the dark tiles so every code stays legible.
- The illustrative data is built to match its headline: coverage falls with distance from the nearest coastal state, plus a little noise. Made-up data whose noise contradicts the title teaches the reader to distrust it; check the finished map against the headline as you would real data.

```python
GRID = """
AK .. .. .. .. .. .. .. .. .. ME
.. .. .. .. .. WI .. .. .. VT NH
WA ID MT ND MN IL MI .. NY MA ..
OR NV WY SD IA IN OH PA NJ CT RI
CA UT CO NE MO KY WV VA MD DE ..
.. AZ NM KS AR TN NC SC DC .. ..
.. .. .. OK LA MS AL GA .. .. ..
HI .. .. TX .. .. .. .. FL .. ..
"""
tiles = {code: (col, row) for row, cells in enumerate(GRID.split("\n")[1:-1])
         for col, code in enumerate(cells.split()) if code != ".."}
square = lambda c, r: [[[c, -r], [c + 0.92, -r], [c + 0.92, -r - 0.92], [c, -r - 0.92], [c, -r]]]
grid_map = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"name": code}, "geometry": {"type": "Polygon", "coordinates": square(c, r)}}
    for code, (c, r) in tiles.items()]}
coast = {(c, r) for code, (c, r) in tiles.items() if code in
         "WA OR CA ME NH MA RI CT NY NJ DE MD DC VA NC SC GA FL AL MS LA TX".split()}
inland = lambda c, r: min(max(abs(c - a), abs(r - b)) for a, b in coast)       # tiles to the nearest coast
coverage = {code: int(np.clip(76 - 21 * inland(c, r) + rng.normal(0, 5), 3, 97)) for code, (c, r) in tiles.items()}

BINS = [0, 20, 40, 60, 80, 100]
RAMP = palette(["#e9eff5", "#1f4e79"], 5)
Chart({
    "title": {"text": "Same-day delivery reaches the coasts, not the middle",
              "subtext": "Share of households in a same-day delivery zone"},
    "tooltip": TOOLTIP | {"formatter": "{b}: {c}%"},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "visualMap": {"type": "piecewise", "orient": "horizontal", "left": 20, "top": 84, "right": "auto",
                  "itemWidth": 28, "itemHeight": 12, "itemGap": 10, "itemSymbol": "rect", "showLabel": True,
                  "pieces": [{"min": a, "max": b, "label": f"{a}–{b}%"} for a, b in zip(BINS, BINS[1:])],
                  "inRange": {"color": RAMP}, "textStyle": {"fontSize": 12, "color": "#555555"}},
    "series": [{
        "type": "map", "map": grid_map, "aspectScale": 1, "top": 130, "bottom": 48, "left": 60, "right": 60,
        "selectedMode": False, "itemStyle": {"borderColor": "#fbfaf7", "borderWidth": 1},
        "emphasis": {"itemStyle": {"areaColor": "inherit", "borderColor": "#121212", "borderWidth": 1.5},
                     "label": {"color": "inherit"}},
        "label": {"show": True, "fontSize": 12, "fontWeight": 600},
        "data": [{"name": k, "value": v, "label": {"color": "#ffffff" if v >= 60 else "#333333"}}
                 for k, v in coverage.items()],
    }],
    "graphic": [source("SOURCE: ILLUSTRATIVE DATA")],
}, theme="editorial", width=680, height=520)
```

## Parliament · editorial

**Pattern:** a part of a whole, measured against a threshold. **Look:** editorial. **Features:** a half donut (`startAngle`/`endAngle`), rich-text labels, a `graphic` marker.

- A half circle reads as a chamber, and its top is exactly half the seats, so the majority line needs no scale: whoever crosses the top governs. Its label sits in the empty hole, where nothing competes with it.
- Parties sit in their political order, left to right, so coalitions are neighbouring slices.
- Each label leads with the number (bold), then the name; seat counts are the story, party names the key.

```python
seats = {"Green": 21, "Labour": 98, "Liberal": 42, "Centre": 18, "Conservative": 91, "Reform": 30}
colors = ["#5b8c6e", "#c8553d", "#e0a458", "#9a9a9a", "#1f4e79", "#6c9bc4"]
W, H, CY, R = 680, 460, 380, 250                         # canvas, chamber centre y, outer radius
Chart({
    "title": {"text": "No party won a majority",
              "subtext": "Seats won, of 300"},
    "tooltip": TOOLTIP | {"formatter": "{b}: {c} seats ({d}%)"},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "series": [{
        "type": "pie", "startAngle": 180, "endAngle": 0, "center": [W / 2, CY], "radius": [R * 0.55, R],
        "itemStyle": {"borderColor": "#fbfaf7", "borderWidth": 2}, "color": colors,
        "label": {"formatter": "{n|{c}}\n{b}", "lineHeight": 16, "color": "#555555", "fontSize": 12,
                  "rich": {"n": {"fontSize": 18, "fontWeight": 700, "color": "#121212", "lineHeight": 24}}},
        "labelLine": {"length": 10, "length2": 8, "lineStyle": {"color": "#999999"}},
        "data": [{"name": k, "value": v} for k, v in seats.items()],
    }],
    "graphic": [
        {"type": "line", "shape": {"x1": W / 2, "y1": CY - R * 0.55 + 12, "x2": W / 2, "y2": CY - R},
         "style": {"stroke": "#121212", "lineWidth": 1.5, "lineDash": [4, 3]}, "z": 10},
        {"type": "text", "x": W / 2, "y": CY - R * 0.55 + 18, "z": 10,
         "style": {"text": "151 seats\nto govern", "fill": "#121212", "fontSize": 13, "fontWeight": 600,
                   "align": "center", "lineHeight": 17}},
        source("SOURCE: ILLUSTRATIVE DATA"),
    ],
}, theme="editorial", width=W, height=H)
```

## Regression figure · academic

**Pattern:** show the fit and its uncertainty, then the evidence that the model holds. **Look:** academic, as SVG. **Features:** two `grid`s with panel letters, a confidence band from two stacked lines, a reference `markLine`.

- Panel (a) shows the claim, panel (b) the check a reviewer asks for next: residuals with no pattern around zero. One figure, one chart, so type and scale match.
- The confidence band is filled grey under the black fit line; the points are hollow so the band shows through them.
- Every axis is named with its unit; the equation sits in the panel, and the rest belongs in the caption.

```python
sleep = rng.uniform(4, 9, 80).round(2)
reaction = (420 - 22 * sleep + rng.normal(0, 14, 80)).round(1)
slope, intercept = np.polyfit(sleep, reaction, 1)
fitted = intercept + slope * sleep
residuals = reaction - fitted
xs = np.linspace(4, 9, 40)
se = np.sqrt((residuals ** 2).sum() / (len(sleep) - 2)
             * (1 / len(sleep) + (xs - sleep.mean()) ** 2 / ((sleep - sleep.mean()) ** 2).sum()))
low, high = intercept + slope * xs - 1.99 * se, intercept + slope * xs + 1.99 * se
r2 = 1 - (residuals ** 2).sum() / ((reaction - reaction.mean()) ** 2).sum()
GREY = "#bdbdbd"

Chart({
    "title": [{"text": "(a)", "left": 70, "top": 14}, {"text": "(b)", "left": 430, "top": 14}],
    "tooltip": TOOLTIP | {"trigger": "item"},
    "grid": [{"left": 70, "width": 290, "top": 48, "bottom": 64}, {"left": 430, "width": 266, "top": 48, "bottom": 64}],
    "xAxis": [{"type": "value", "min": 4, "max": 9, "name": "Sleep the night before (h)"},
              {"type": "value", "gridIndex": 1, "scale": True, "name": "Fitted reaction time (ms)"}],
    "yAxis": [{"type": "value", "min": 200, "max": 360, "interval": 40, "name": "Reaction time (ms)"},
              {"type": "value", "gridIndex": 1, "min": -45, "max": 45, "interval": 15, "name": "Residual (ms)"}],
    "series": [
        {"type": "line", "data": np.column_stack([xs, low]), "stack": "ci", "symbol": "none",
         "lineStyle": {"opacity": 0}, "silent": True},
        {"type": "line", "data": np.column_stack([xs, high - low]), "stack": "ci", "symbol": "none",
         "lineStyle": {"opacity": 0}, "areaStyle": {"color": GREY, "opacity": 0.45}, "silent": True},
        {"type": "line", "name": "OLS fit", "data": [[4, intercept + 4 * slope], [9, intercept + 9 * slope]],
         "symbol": "none", "color": "#000000", "lineStyle": {"width": 1.5}, "silent": True},
        {"type": "scatter", "name": "Participant", "data": np.column_stack([sleep, reaction]),
         "symbol": "emptyCircle", "symbolSize": 7, "color": "#000000"},
        {"type": "scatter", "name": "Residual", "xAxisIndex": 1, "yAxisIndex": 1, "symbol": "emptyCircle",
         "symbolSize": 7, "color": "#000000", "data": np.column_stack([fitted.round(1), residuals.round(1)]),
         "markLine": {"silent": True, "symbol": "none", "label": {"show": False}, "data": [{"yAxis": 0}],
                      "lineStyle": {"color": "#000000", "type": "dashed", "width": 1}}},
    ],
    "graphic": [{"type": "text", "right": 386, "top": 58, "style": {
        "text": f"y = {intercept:.0f} − {-slope:.1f}x\nR² = {r2:.2f}", "fontSize": 13, "lineHeight": 18,
        "align": "right", "fontFamily": "STIX Two Text", "fill": "#000000"}}],
}, theme="academic", renderer="svg", width=720, height=360)
```

*Figure 1. (a) Reaction time against sleep the night before (n = 80), with the least-squares fit and its 95% confidence band. (b) Residuals against fitted values show no trend or funnel.* The caption is Markdown under the chart, as in the paper; the chart carries no title.

## Forest plot · academic

**Pattern:** estimates with their intervals, against the line of no effect. **Look:** academic, as SVG. **Features:** a `custom` series (`renderItem`) for whiskers, weighted squares and the pooled diamond; a log axis; a second category axis as a text column.

- Squares are sized by each study's weight, so the eye goes to the studies that count; the pooled estimate is a diamond as wide as its interval, the convention readers expect.
- The x axis is a log scale with base 2, so an odds ratio of 0.5 and 2 sit the same distance from 1. It spans 0.25 to 2, just past the widest interval: empty axis beyond the data only shrinks the estimates.
- The right-hand axis is the table: each study's numbers on its own row, so the figure needs no separate table.

```python
studies = pd.DataFrame({
    "study": ["Trial A · 2011", "Trial B · 2013", "Trial C · 2014", "Trial D · 2016",
              "Trial E · 2018", "Trial F · 2020", "Trial G · 2022"],
    "or": [0.62, 0.81, 0.55, 1.08, 0.71, 0.66, 0.92],
    "lo": [0.38, 0.52, 0.27, 0.71, 0.55, 0.44, 0.58],
    "hi": [1.01, 1.26, 1.12, 1.64, 0.92, 0.99, 1.46],
})
log_se = (np.log(studies["hi"]) - np.log(studies["lo"])) / 3.92
weight = 1 / log_se ** 2
pooled = np.exp((weight * np.log(studies["or"])).sum() / weight.sum())
pooled_lo, pooled_hi = pooled * np.exp(np.array([-1.96, 1.96]) / np.sqrt(weight.sum()))
rows = [*studies["study"], "Pooled (fixed effect)"]
table = [f"{o:.2f} [{l:.2f}, {h:.2f}]" for o, l, h in
         [*studies[["or", "lo", "hi"]].itertuples(index=False), (pooled, pooled_lo, pooled_hi)]]
size = (6 + 14 * np.sqrt(weight / weight.max())).round(1)
data = [[i, *r, s, 0] for i, (r, s) in enumerate(zip(studies[["or", "lo", "hi"]].to_numpy(), size))]
data.append([len(studies), round(pooled, 3), round(pooled_lo, 3), round(pooled_hi, 3), 0, 1])
ONE = 190 + 340 * np.log2(1 / 0.25) / np.log2(2 / 0.25)   # x of OR = 1: grid left + width × its place on the axis

Chart({
    "tooltip": TOOLTIP | {"trigger": "item", "formatter": JS(
        "p => p.marker + p.name + ': ' + p.value[1].toFixed(2) + ' [' + p.value[2].toFixed(2) + ', ' + p.value[3].toFixed(2) + ']'")},
    "grid": {"left": 190, "right": 190, "top": 64, "bottom": 84, "show": False, "outerBoundsMode": "none"},
    "xAxis": {"type": "log", "logBase": 2, "min": 0.25, "max": 2, "name": "Odds ratio (log scale)",
              "nameLocation": "middle", "nameGap": 30, "axisLine": {"onZero": False}},
    "yAxis": [
        {"type": "category", "data": rows, "inverse": True, "name": "Study", "nameLocation": "start",
         "nameTextStyle": {"fontWeight": 600, "align": "right", "padding": [0, 8, 0, 0]},
         "axisLine": {"show": False}, "axisTick": {"show": False}, "minorTick": {"show": False}},
        {"type": "category", "data": table, "inverse": True, "position": "right", "name": "OR [95% CI]",
         "nameLocation": "start", "nameTextStyle": {"fontWeight": 600, "align": "left", "padding": [0, 0, 0, 12]},
         "axisLine": {"show": False}, "axisTick": {"show": False}, "minorTick": {"show": False}},
    ],
    "series": [{
        "type": "custom", "data": [{"name": n, "value": v} for n, v in zip(rows, data)],
        "encode": {"x": [1, 2, 3], "y": 0}, "color": "#000000",
        "renderItem": JS("""(params, api) => {
            const [x, y] = api.coord([api.value(1), api.value(0)]);
            const lo = api.coord([api.value(2), api.value(0)])[0], hi = api.coord([api.value(3), api.value(0)])[0];
            const ink = {fill: '#000', stroke: '#000'};
            if (api.value(5)) return {type: 'polygon', style: ink,
                shape: {points: [[lo, y], [x, y - 8], [hi, y], [x, y + 8]]}};
            const s = api.value(4);
            return {type: 'group', children: [
                {type: 'line', shape: {x1: lo, y1: y, x2: hi, y2: y}, style: {stroke: '#000', lineWidth: 1.2}},
                {type: 'rect', shape: {x: x - s / 2, y: y - s / 2, width: s, height: s}, style: ink}]};
        }"""),
        "markLine": {"silent": True, "symbol": "none", "label": {"show": False}, "data": [
            {"xAxis": 1, "lineStyle": {"color": "#000000", "type": "solid", "width": 1}},
            {"xAxis": round(pooled, 3), "lineStyle": {"color": "#000000", "type": "dashed", "width": 1}}]},
    }],
    "graphic": [{"type": "text", "x": x, "y": 372, "style": {
        "text": text, "align": align, "fontSize": 13, "fill": "#333333", "fontFamily": "STIX Two Text"}}
        for x, text, align in [(ONE - 8, "← favours treatment", "right"), (ONE + 8, "favours control →", "left")]],
}, theme="academic", renderer="svg", width=720, height=400)
```

## KPI strip · paper

**Pattern:** say each number, then its direction, then its shape. **Look:** paper. **Features:** several `grid`s in one chart, rich-text `title`s, per-series `tooltip`, item-level symbols.

- Three cards, one reading order: what it is, how much, which way, and the last twelve months as a sparkline that ends in a dot on the number above it.
- Everything is ink except the one figure that needs action: churn is up, so its delta and its last point take the accent. Good news stays quiet.
- Sparklines have no axes. Their job is shape; the exact values are a hover away.

```python
months = pd.date_range("2025-01-01", periods=12, freq="MS").strftime("%b %Y")
kpis = [
    ("Monthly recurring revenue", "$128k", "▲ 12% vs last quarter", np.linspace(84, 128, 12) + rng.normal(0, 3, 12), False),
    ("Active accounts", "8.4k", "▲ 3% vs last quarter", np.linspace(7.6, 8.4, 12) + rng.normal(0, 0.08, 12), False),
    ("Monthly churn", "3.1%", "▲ 0.6 pts vs last quarter", np.r_[np.linspace(2.4, 2.5, 8), [2.6, 2.8, 2.9, 3.1]], True),
]
INK, MUTED, ACCENT, W = "#22201c", "#6f6c64", "#e4572e", 300
Chart({
    "title": [{"left": 28 + i * W, "top": 22, "text": f"{{l|{label}}}\n{{n|{num}}}\n{{d|{delta}}}",
               "textStyle": {"rich": {
                   "l": {"fontSize": 13, "fontWeight": 500, "color": MUTED},
                   "n": {"fontSize": 40, "fontWeight": 800, "color": INK, "padding": [8, 0, 4, 0]},
                   "d": {"fontSize": 13, "fontWeight": 600, "color": ACCENT if bad else MUTED}}}}
              for i, (label, num, delta, _, bad) in enumerate(kpis)],
    "tooltip": TOOLTIP | {"trigger": "axis", "axisPointer": {"lineStyle": {"color": "#c9c6bd"}}},
    "grid": [{"left": 28 + i * W, "width": W - 64, "top": 142, "height": 56} for i in range(3)],
    "xAxis": [{"type": "category", "data": months, "gridIndex": i, "show": False, "boundaryGap": False} for i in range(3)],
    "yAxis": [{"type": "value", "gridIndex": i, "show": False, "scale": True} for i in range(3)],
    "series": [{
        "type": "line", "name": label, "xAxisIndex": i, "yAxisIndex": i, "symbol": "none",
        "color": INK, "lineStyle": {"width": 2},
        "tooltip": {"valueFormatter": JS("v => v.toFixed(1)")},
        "data": [*values[:-1].round(2), {"value": round(values[-1], 2), "symbol": "circle", "symbolSize": 8,
                                         "itemStyle": {"color": ACCENT if bad else INK}}],
    } for i, (label, _, _, values, bad) in enumerate(kpis)],
    "graphic": [{"type": "line", "shape": {"x1": x, "y1": 24, "x2": x, "y2": 206},
                 "style": {"stroke": "#dcd9d0", "lineWidth": 1}} for x in (W - 8, 2 * W - 8)],
}, theme="paper", width=3 * W, height=230)
```

## Radar · paper

**Pattern:** one profile against another, with the one regression called out. **Look:** paper. **Features:** `radar` with a polygon grid, rich-text `axisName`, vertex labels on the hero series only.

- The new model is ink, filled faintly; the old one is a grey dashed outline. Two series, two weights: no colour needed to tell them apart, and a two-entry legend under the title says which is which.
- Each axis name carries its change. Five gains are ink; the one loss (speed) takes the accent, and the title says so.
- Values sit on the new model's vertices only, so there's one number per axis.

```python
axes = ["Reasoning", "Coding", "Math", "Retrieval", "Safety", "Speed"]
v1 = [62, 58, 51, 70, 80, 88]
v2 = [74, 72, 69, 78, 84, 79]
names = {a: f"{{a|{a}}}\n{{{'down' if b < a_ else 'up'}|{b - a_:+d}}}" for a, a_, b in zip(axes, v1, v2)}
Chart({
    "title": {"text": "v2 beats v1 on everything except speed"},
    "legend": {"data": ["v2", "v1"], "top": 60},
    "tooltip": TOOLTIP,
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "radar": {"center": ["50%", "58%"], "radius": "62%", "shape": "polygon", "splitNumber": 4,
              "indicator": [{"name": names[a], "max": 100} for a in axes],
              "axisName": {"rich": {"a": {"fontSize": 13, "fontWeight": 600, "color": "#22201c"},
                                    "up": {"fontSize": 12, "fontWeight": 600, "color": "#6f6c64", "padding": [3, 0, 0, 0]},
                                    "down": {"fontSize": 12, "fontWeight": 700, "color": "#e4572e", "padding": [3, 0, 0, 0]}}},
              "axisNameGap": 10},
    "series": [{"type": "radar", "symbol": "circle", "symbolSize": 6, "data": [
        {"name": "v1", "value": v1, "symbol": "none", "itemStyle": {"color": "#a3a097"},
         "lineStyle": {"type": "dashed", "width": 1.5, "color": "#a3a097"}, "areaStyle": {"opacity": 0}},
        {"name": "v2", "value": v2, "itemStyle": {"color": "#22201c"}, "lineStyle": {"width": 2.5},
         "areaStyle": {"color": "#22201c", "opacity": 0.08},
         "label": {"show": True, "fontWeight": 700, "fontSize": 12, "color": "#22201c", "distance": 6,
                   "textBorderColor": "#f3f1ec", "textBorderWidth": 3}},
    ]}],
}, theme="paper", width=560, height=520)
```

## Service dashboard · clean web, dark

**Pattern:** a live signal against its limit, with the events that move it. **Look:** `notecharts-dark`. **Features:** one `dataset` for every series, two linked `grid`s, a band from stacked lines, `markLine` deploys and SLO, `markArea` incident, inside zoom plus a slider (720 points), linked `axisPointer`.

- A descriptive title: the data changes every hour, so the title names the signal and the chart shows what it's doing now.
- p50 is a line and p95 the top of a faint band above it, so the spread reads as one shape. The SLO is the only red line on the chart; the incident is the only red area.
- Errors get their own small panel under the latency, sharing its x axis, crosshair and zoom, so a spike in one is checked against the other at a glance.
- 30 days of hourly data earns the slider; it opens on the twelve days around the incident.

```python
hours = pd.date_range("2025-11-01", periods=24 * 30, freq="h")
daily = np.sin((hours.hour.to_numpy() - 9) / 24 * 2 * np.pi)
incident = (hours >= "2025-11-18 10:00") & (hours < "2025-11-19 09:00")
p50 = (120 + 25 * daily + 40 * incident + rng.normal(0, 4, len(hours))).round()
p95 = (p50 + 90 + 40 * daily.clip(0) + 170 * incident + rng.gamma(2, 8, len(hours))).round()
errors = rng.poisson(2, len(hours)) + incident * rng.poisson(30, len(hours))
latency = pd.DataFrame({"hour": hours, "p50": p50, "spread": p95 - p50, "errors": errors})
deploys = {"2025-11-07 14:00": "v2.14", "2025-11-18 10:00": "v2.15", "2025-11-24 16:00": "v2.16"}
TEAL, ORANGE, RED, MUTED = "#16bcad", "#ffaa2e", "#fc5774", "#8d95a5"
ms = JS("v => v == null ? '–' : v + ' ms'")

Chart({
    "title": {"text": "Checkout API latency", "left": 24, "top": 18},
    "legend": {"top": 22, "right": 24, "left": "auto", "bottom": "auto", "data": ["p50", "p95", "Errors"]},
    "tooltip": TOOLTIP | {"trigger": "axis", "axisPointer": {"type": "cross", "label": {"backgroundColor": "#2e3440"}}},
    "toolbox": TOOLBOX | {"top": 52, "right": 20},
    "axisPointer": {"link": [{"xAxisIndex": "all"}]},
    "dataset": {"source": latency},
    "grid": [{"left": 64, "right": 32, "top": 84, "height": 230}, {"left": 64, "right": 32, "top": 348, "height": 70}],
    "xAxis": [{"type": "time", "gridIndex": i, "axisLabel": {"show": i == 1, "hideOverlap": True,
              "formatter": {"day": "{d} {MMM}", "hour": "{HH}:{mm}"}}} for i in (0, 1)],
    "yAxis": [{"type": "value", "gridIndex": 0, "max": 600, "axisLabel": {"formatter": "{value} ms"}},
              {"type": "value", "gridIndex": 1, "name": "errors / h", "nameTextStyle": {"color": MUTED, "align": "left"},
               "splitNumber": 2, "minInterval": 1}],
    "dataZoom": [{"type": "inside", "xAxisIndex": [0, 1], "start": 40, "end": 80},
                 {"type": "slider", "xAxisIndex": [0, 1], "top": 452, "height": 28}],
    "series": [
        {"type": "line", "name": "p50", "encode": {"x": "hour", "y": "p50"}, "stack": "band", "color": TEAL,
         "showSymbol": False, "lineStyle": {"width": 1.5}, "tooltip": {"valueFormatter": ms},
         "markLine": {"silent": True, "symbol": "none", "lineStyle": {"color": MUTED, "type": "dotted"},
                      "label": {"formatter": "{b}", "color": MUTED, "fontSize": 12},
                      "data": [{"xAxis": t, "name": v} for t, v in deploys.items()]},
         "markArea": {"silent": True, "itemStyle": {"color": "rgba(252, 87, 116, 0.12)"},
                      "label": {"color": RED, "fontSize": 12, "position": "insideTopLeft"},
                      "data": [[{"name": "Incident · rolled back", "xAxis": "2025-11-18 10:00"},
                                {"xAxis": "2025-11-19 09:00"}]]}},
        {"type": "line", "name": "p95", "encode": {"x": "hour", "y": "spread"}, "stack": "band", "color": ORANGE,
         "showSymbol": False, "lineStyle": {"width": 1.5}, "areaStyle": {"color": ORANGE, "opacity": 0.12},
         "tooltip": {"valueFormatter": JS("v => v == null ? '–' : '+' + v + ' ms over p50'")},
         "markLine": {"silent": True, "symbol": "none", "lineStyle": {"color": RED, "type": "dashed"},
                      "label": {"formatter": "SLO 400 ms", "position": "insideStartTop", "color": RED, "fontSize": 12},
                      "data": [{"yAxis": 400}]}},
        {"type": "bar", "name": "Errors", "encode": {"x": "hour", "y": "errors"}, "xAxisIndex": 1, "yAxisIndex": 1,
         "color": RED, "barMaxWidth": 3, "large": True},
    ],
}, theme="notecharts-dark", width=760, height=500)
```

## Glowing radar · clean web, dark

**Pattern:** a few profiles, each with its own shape, to explore one at a time. **Look:** `notecharts-dark` in Poppins. **Features:** one `radar` series per role, a diagonal gradient fill that fades into the surface, `emphasis` and `blur` states, an HTML tooltip.

- A radar earns its place when each profile points somewhere different: here every role has its own spike, so the four shapes read apart even at rest, and the headline says what to see in them. Profiles that differ by a few percent on every spoke are a bar chart's job.
- Every spoke shares one scale, 0 to 100% of postings, with a ring every 25%; the subtitle says so once, where tick labels on six spokes would clutter. Per-spoke scales would make the shapes meaningless.
- Hover isolates one role: its fill turns solid, its line thickens and its glowing vertices appear, while the others thin to ghosts (`blur`). The legend does the same. The tooltip is the exact table.
- Each fill runs from the role's lightened colour to a darkened, fully transparent one, so polygons glow at one corner and sink into the surface at the other, and overlaps stay legible. The vertices are hidden (`opacity: 0`) until hover; the legend keeps its dots with `itemStyle.opacity: 1`, which it would otherwise inherit as invisible.

```python
skills = ["SQL", "Python", "Statistics", "Machine learning", "Pipelines", "Dashboards"]
roles = pd.DataFrame({"Analyst": [86, 44, 52, 9, 14, 81], "Data scientist": [61, 92, 78, 71, 18, 27],
                      "ML engineer": [33, 96, 38, 89, 52, 6], "Data engineer": [83, 74, 11, 16, 91, 22]},
                     index=skills).T                                    # share of job postings asking for each skill, %

bright = palette("agSunset", len(roles), lighten=0.5)
sunk = palette("agSunset", len(roles), lighten=-0.5, alpha=0)
Chart({
    "title": {"text": "Each data role asks for its own mix of skills",
              "subtext": "Share of job postings that mention each skill · rings every 25%"},
    "textStyle": {"fontFamily": "Poppins"},
    "tooltip": {"formatter": JS(f"""p => {{
        const skills = {json.dumps(skills)};
        return '<div style="font-size:15px;font-weight:600;margin-bottom:4px">' + p.marker + ' ' + p.name + '</div>'
            + '<hr style="margin:4px 0 8px;border:none;border-top:1px solid rgba(255,255,255,0.12)">'
            + p.value.map((v, i) => '<div style="display:flex;justify-content:space-between;gap:24px;font-size:13px">'
                + '<span>' + skills[i] + '</span><b>' + v + '%</b></div>').join('');
    }}""")},
    "legend": {"itemStyle": {"opacity": 1}},
    "toolbox": {"feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3}}},
    "radar": {"radius": "58%", "center": ["50%", "54%"], "splitNumber": 4,
              "indicator": [{"name": s, "max": 100} for s in skills]},
    "animationDuration": 900, "animationEasing": "quinticOut",
    "series": [{
        "type": "radar", "name": role, "data": [{"name": role, "value": roles.loc[role].tolist()}],
        "symbolSize": 10, "itemStyle": {"color": c, "opacity": 0, "shadowBlur": 10, "shadowColor": c},
        "lineStyle": {"color": c, "width": 2},
        "areaStyle": {"opacity": 0.3, "color": {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 1,
                                                 "colorStops": [{"offset": 0, "color": c}, {"offset": 1, "color": s}]}},
        "emphasis": {"focus": "series", "lineStyle": {"width": 3}, "itemStyle": {"opacity": 1}, "areaStyle": {"opacity": 1}},
        "blur": {"lineStyle": {"width": 1, "opacity": 0.3}, "areaStyle": {"opacity": 0.2}},
    } for role, c, s in zip(roles.index, bright, sunk)],
}, theme="notecharts-dark", width=600, height=560)
```

## Neon pie · clean web, dark

**Pattern:** a part of a whole, with few parts. **Look:** `notecharts-dark`. **Features:** a gradient and a glow per slice, each from the same palette, rounded corners from the theme, rich-text labels.

- Three colours per slice from one palette call each: a lightened top-left, a darkened bottom-right and a translucent glow. Every slice stays its own hue while the pie reads as lit from one side. The shift is small (±0.15): any stronger and a big slice's dark edge reads as a slice of its own.
- Each label line takes its slice's colour, so the eye follows it from name to slice. Labels carry the name and a rounded share, so the legend would only repeat them; it's gone.
- Five slices, sorted largest first from twelve o'clock, so they read clockwise as a ranking. A plain title: the labels carry the shares, and the dollar amounts are a hover away.

```python
funds = {"Wildlife": 480, "Forest": 350, "Ocean": 220, "Disaster tech": 115, "Community": 60}
n = len(funds)
light = palette("Plasma", n, lighten=0.15)
deep = palette("Plasma", n, lighten=-0.15, saturate=-0.05)
glow = palette("Plasma", n, lighten=-0.2, alpha=0.8)
Chart({
    "title": {"text": "Conservation fund allocation"},
    "tooltip": {"formatter": "{b}: ${c}k ({d}%)"},
    "toolbox": {"feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3}}},
    "series": [{
        "type": "pie", "radius": "60%", "center": ["50%", "56%"],
        "label": {"formatter": JS("p => `{b|${p.name}}\\n{d|${Math.round(p.percent)}%}`"), "rich": {
            "b": {"color": "#9ca3af", "fontSize": 13, "lineHeight": 20},
            "d": {"color": "#d1d5db", "fontSize": 15, "fontWeight": 700}}},
        "data": [{"name": k, "value": v, "labelLine": {"lineStyle": {"width": 2, "color": a}},
                  "itemStyle": {"shadowBlur": 25, "shadowColor": g, "color": {
                      "type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 1,
                      "colorStops": [{"offset": 0, "color": a}, {"offset": 1, "color": b}]}}}
                 for (k, v), a, b, g in zip(funds.items(), light, deep, glow)],
    }],
}, theme="notecharts-dark", width=700, height=500)
```

## Dependency network · clean web, dark

**Pattern:** who depends on whom, with the load-bearing nodes made big. **Look:** `notecharts-dark` in Montserrat. **Features:** a force-directed `graph`, `categories` styled from one palette, `emphasis.focus: "adjacency"`, roam and drag.

- Node area grows with the number of dependents (`symbolSize` is a diameter, so it takes the square root), and the reversed palette gives the brightest colour to the arrays family everything leans on. Utilities, the most numerous, take the dimmest and recede.
- Every node has a lighter, desaturated rim from the same palette call: on a dark surface it separates touching nodes better than a border in the background colour.
- Every node is named: an unnamed dot is noise. Two weights keep the names calm: hubs (two or more dependents) in bold near-white, the rest in muted grey, all with a halo in the surface colour; `hideOverlap` drops a name only where two collide, and hover brings it back, when the adjacency focus greys everything but a node's neighbours. Arrows point from a package to what it needs.
- The layout starts from a circle and settles before the first frame (`initLayout`, `layoutAnimation: False`), so every render lands the same way, and a saved image matches what the notebook showed. Dragging a node still re-runs the forces.

```python
needs = {
    "pandas": ["numpy", "python-dateutil", "pytz", "tzdata"],
    "scipy": ["numpy"], "patsy": ["numpy"], "contourpy": ["numpy"], "xarray": ["numpy", "pandas", "packaging"],
    "matplotlib": ["numpy", "pillow", "pyparsing", "kiwisolver", "cycler", "fonttools", "contourpy",
                   "packaging", "python-dateutil"],
    "seaborn": ["numpy", "pandas", "matplotlib"],
    "scikit-learn": ["numpy", "scipy", "joblib", "threadpoolctl"],
    "statsmodels": ["numpy", "scipy", "pandas", "patsy", "packaging"],
    "dask": ["cloudpickle", "fsspec", "packaging", "partd", "pyyaml", "toolz", "click"], "partd": ["locket", "toolz"],
    "plotly": ["narwhals", "packaging"], "altair": ["jinja2", "jsonschema", "narwhals", "packaging", "typing-extensions"],
    "notecharts": ["ipython", "palettable", "websocket-client", "typing-extensions"],
}
families = {"Arrays and frames": ["numpy", "pandas", "xarray", "dask", "narwhals"],
            "Science and ML": ["scipy", "scikit-learn", "statsmodels", "patsy"],
            "Plotting": ["matplotlib", "seaborn", "plotly", "altair", "notecharts", "contourpy"]}
groups = [*families, "Utilities"]
family = {p: i for i, ps in enumerate(families.values()) for p in ps}
dependents = {p: sum(p in v for v in needs.values()) for p in sorted({p for k, v in needs.items() for p in [k, *v]})}

fill = palette("Plasma", len(groups), reverse=True)
rim = palette("Plasma", len(groups), reverse=True, lighten=0.4, saturate=-0.3)
Chart({
    "title": {"text": "Dependencies of the Python data stack"},
    "textStyle": {"fontFamily": "Montserrat"},
    "toolbox": {"feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3}}},
    "legend": {"data": groups},
    "series": [{
        "type": "graph", "layout": "force", "roam": True, "draggable": True, "top": 100, "bottom": 90,
        "categories": [{"name": g, "itemStyle": {"color": f, "borderColor": r, "borderWidth": 3}}
                       for g, f, r in zip(groups, fill, rim)],
        "data": [{"name": p, "value": d, "category": family.get(p, 3), "symbolSize": round(10 * np.sqrt(d + 1), 1),
                  "label": {"color": "#e5e7eb", "fontWeight": 600} if d >= 2 else {}} for p, d in sorted(dependents.items(), key=lambda pd_: -pd_[1])],
        "links": [{"source": k, "target": t} for k, v in needs.items() for t in v],
        "force": {"initLayout": "circular", "repulsion": 240, "gravity": 0.22, "edgeLength": [32, 64], "layoutAnimation": False},
        "label": {"show": True, "position": "right", "fontSize": 12, "color": "#8b93a3",
                  "textBorderColor": "#0e1117", "textBorderWidth": 3},
        "labelLayout": {"hideOverlap": True},
        "edgeSymbol": ["none", "arrow"], "edgeSymbolSize": 6,
        "lineStyle": {"color": "source", "opacity": 0.5, "curveness": 0.1},
        "emphasis": {"focus": "adjacency", "label": {"show": True}, "lineStyle": {"width": 2.5, "opacity": 1}},
    }],
}, theme="notecharts-dark", width=760, height=620)
```

## Income race · clean web, dark

**Pattern:** an overtaking, told in the order it happened. **Look:** `notecharts-dark`. **Features:** a line race (a long `animationDuration`), end labels whose values count as the lines draw (`valueAnimation`), a palette pair, recorded as MP4.

- Two lines and nothing else: the title names both countries, so any other line would be a distraction. End labels name them and carry the value, so there is no legend.
- The two colours come from one diverging palette (`BlueOrange8`), so they read as a pair of opposites.
- `quinticOut` over five seconds: the early decades sweep past and the race slows into the two crossings at the end.
- Decade ticks (`minInterval` and `maxInterval` of ten years): the time axis's own choice landed on 1961, 1972, …
- In a notebook the race plays once and then stays explorable, with the tooltip and an inside zoom. `save` records it; the video ends a second after the lines finish.

```python
from urllib.request import urlopen
import json
import pandas as pd
from notecharts import Chart, JS, palette

rows = json.load(urlopen("https://echarts.apache.org/examples/data/asset/data/life-expectancy-table.json"))
world = pd.DataFrame(rows[1:], columns=rows[0])
income = world[world["Year"] >= 1950].pivot(index="Year", columns="Country", values="Income")
income.index = pd.to_datetime(income.index.astype(str))
ACCENT, ACCENT2 = palette("BlueOrange8", 2)
DECADE = 10 * 365.25 * 24 * 3600 * 1000   # ms, so the ticks fall on 1950, 1960, …

race = Chart({
    "title": {"text": "Poland has overtaken Russia twice", "subtext": "Income per person, inflation-adjusted"},
    "tooltip": {"trigger": "axis", "valueFormatter": JS("v => '$' + v.toLocaleString()")},
    "legend": {"show": False},
    "grid": {"top": 80, "left": 24, "right": 110, "bottom": 30},
    "xAxis": {"type": "time", "minInterval": DECADE, "maxInterval": DECADE},
    "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v / 1000 + 'k'")}},
    "dataZoom": {"type": "inside"},
    "animationDuration": 5_000, "animationEasing": "quinticOut",
    "series": [{
        "type": "line", "name": name, "data": list(zip(income.index, income[name])),
        "showSymbol": False, "color": color, "lineStyle": {"width": 3},
        "endLabel": {"show": True, "valueAnimation": True, "color": color, "fontWeight": 600,
                     "formatter": JS("p => p.seriesName + '  $' + (p.value[1] / 1000).toFixed(1) + 'k'")},
    } for name, color in [("Russia", ACCENT2), ("Poland", ACCENT)]],
}, theme="notecharts-dark", width="720px", height="540px", pixel_ratio=2)
race.save("income-race.mp4")
race
```

## Noise cloud in 3D · studio

**Pattern:** a field with a real third dimension, explored by turning it. **Look:** studio. **Features:** ECharts-GL `scatter3D` with 69k points, an orthographic camera that rotates by itself, a `visualMap` whose handles slice the field.

- 3D earns its place: the value lives at every point of a cube, and the shape of its high regions is the thing to see. An orthographic camera keeps near and far points the same size, so size and colour mean value, not depth.
- The `visualMap` spans only the top quarter of the field (4.5 and up, from its percentiles): lower values fall outside it and vanish, and the whole colour ramp is spent on what's left. Spread over the full range, the visible quarter got one band of orange and the cloud read as a flat silhouette. Dragging the handles thins it down to the cores.
- Colour, opacity and area all rise with the value, on the reversed LaJolla ramp (dark red to pale, nudged brighter and more saturated for the navy surface). The faint red shells let the bright cores show through them, which is what gives the cloud depth. Area, not diameter, follows the value: the square root again.

```python
from opensimplex import OpenSimplex

scale, number = 15, 40
grid = np.arange(number + 1)
noise = OpenSimplex(23).noise3array(grid / scale, grid / scale, grid / scale)   # indexed [k, j, i]
k, j, i = np.meshgrid(grid, grid, grid, indexing="ij")
cloud = np.column_stack([i.ravel(), j.ravel(), k.ravel(), (noise.ravel() * 2 + 4).round(3)])
hidden = {"show": False}
Chart({
    "title": {"text": "3D noise field"},
    "toolbox": {"feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3}}},
    "visualMap": {"dimension": 3, "min": 4.5, "max": 5.6, "precision": 1, "orient": "vertical",
                  "right": 24, "top": "middle", "left": "auto", "bottom": "auto", "itemHeight": 220,
                  "inRange": {"color": palette("LaJolla", 8, reverse=True, saturate=0.15, lighten=0.1),
                              "colorAlpha": [0.08, 0.95]},
                  "outOfRange": {"colorAlpha": 0}},
    "grid3D": {"axisLine": {"lineStyle": {"color": "#3a4060"}}, "axisLabel": hidden, "axisTick": hidden,
               "splitLine": hidden, "axisPointer": hidden,
               "viewControl": {"projection": "orthographic", "orthographicSize": 200, "autoRotate": True,
                               "autoRotateSpeed": 20, "damping": 0.9, "alpha": 30, "beta": 45}},
    "xAxis3D": {"name": ""}, "yAxis3D": {"name": ""}, "zAxis3D": {"name": ""},
    "series": [{"type": "scatter3D", "data": cloud, "emphasis": {"label": hidden},
                "symbolSize": JS("v => 10 * Math.sqrt(Math.max(v[3] - 4.5, 0) / 1.1)")}],
}, theme="studio", width=720, height=600)
```

## Contribution calendar · a custom look

**Pattern:** a year of days, at a glance. **Look:** a terminal look designed for it, following [looks.md](looks.md#design-a-look). **Features:** `calendar` with a `heatmap`, a piecewise `visualMap` key, a theme built from a built-in one.

- The look, decision by decision: a near-black surface and an amber ink (contrast 10:1); greys mixed from the two; a ramp from surface to ink, because colour encodes an order; JetBrains Mono, because the subject is code; flat square cells; a title and a key; a glance.
- A descriptive title with the total, and nothing else. The key reads "less → more" with no numbers: the exact count is a hover away.
- Cells are separated by the surface colour (`borderColor` = background), so gaps read as a grid without drawing one.

```python
from notecharts.themes import THEMES

BG, INK = "#14120e", "#ffb547"
DIM, RULE = palette([BG, INK], 6)[3], palette([BG, INK], 6)[1]
terminal = THEMES["notecharts-dark"] | {
    "backgroundColor": BG,
    "textStyle": {"fontFamily": "JetBrains Mono, monospace", "color": INK},
    "title": {"left": 28, "top": 24, "itemGap": 8, "textStyle": {"fontSize": 18, "fontWeight": 700, "color": INK},
              "subtextStyle": {"fontSize": 12, "color": DIM}},
    "tooltip": {"backgroundColor": INK, "borderWidth": 0, "padding": [6, 10], "extraCssText": "border-radius: 0;",
                "textStyle": {"color": BG, "fontSize": 12, "fontFamily": "JetBrains Mono"}},
    "gradientColor": palette([RULE, INK], 5),
}

days = pd.date_range("2025-01-01", "2025-12-31")
rate = np.where(days.day_of_week < 5, 5, 0.8) * np.where((days.month == 8) & (days.day < 22), 0.05, 1)
commits = rng.poisson(rate * rng.gamma(2, 0.6, len(days)))
Chart({
    "title": {"text": f"{commits.sum():,} commits in 2025"},
    "tooltip": {"formatter": JS("p => p.value[0] + '  ' + p.value[1] + ' commits'")},
    "visualMap": {"type": "piecewise", "orient": "horizontal", "right": 32, "top": 34, "left": "auto",
                  "itemWidth": 13, "itemHeight": 13, "itemGap": 3, "itemSymbol": "rect", "showLabel": False,
                  "text": ["more", "less"], "textStyle": {"color": DIM, "fontSize": 12}, "textGap": 8,
                  "pieces": [{"min": 0, "max": 0}, {"min": 1, "max": 2}, {"min": 3, "max": 5},
                             {"min": 6, "max": 9}, {"min": 10, "max": 999}],
                  "inRange": {"color": palette([RULE, INK], 5)}},
    "calendar": {"range": "2025", "left": 64, "right": 32, "top": 104, "cellSize": ["auto", 15],
                 "splitLine": {"show": False}, "yearLabel": {"show": False},
                 "itemStyle": {"color": BG, "borderColor": BG, "borderWidth": 3},
                 "dayLabel": {"firstDay": 1, "nameMap": ["S", "M", "T", "W", "T", "F", "S"], "color": DIM, "fontSize": 12},
                 "monthLabel": {"color": DIM, "fontSize": 12}},
    "series": [{"type": "heatmap", "coordinateSystem": "calendar",
                "data": [[d, int(c)] for d, c in zip(days.strftime("%Y-%m-%d"), commits)]}],
}, theme=terminal, width=900, height=250)
```

## Other chart types in brief

The shapes ECharts expects for series not shown above. Each takes the same baseline, look and title rules.

| Series | Data shape | Notes |
|---|---|---|
| `candlestick` | `[open, close, low, high]` per item | ECharts' order, not OHLC. Tooltip `"trigger": "axis"`, inside zoom plus a slider for long histories. |
| `sankey` | `data`: `[{"name"}]`, `links`: `[{"source", "target", "value"}]` | Nodes must not form a cycle; more in [flows and networks](features.md#show-flows-and-networks). |
| `heatmap` on a `calendar` | `[["2025-03-14", 7], ...]` | See [the contribution calendar](#contribution-calendar--a-custom-look). |
| `gauge` | `[{"value", "name"}]` | A tick gauge for one share of a whole: [looks.md](looks.md#paper). |
| `custom` | any rows; `renderItem` draws each | Gantt bars, error bars, intervals, the [forest plot](#forest-plot--academic). |
