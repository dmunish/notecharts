# Recipes

Finished charts, each built from three decisions: a pattern from [patterns.md](patterns.md) (what the chart says), a look from [looks.md](looks.md) (how it sounds) and the features from [features.md](features.md) that carry it. Each recipe names those three, says why each design choice was made, and runs as written on illustrative data. To adapt one, swap the data and keep the reasons. To restyle one, change its theme and the colour constants, then look again.

Titles come in two kinds, and the recipes use both ([patterns.md](patterns.md#say-the-point-in-the-title)). A chart that makes one point states it ("No party won a majority"). A dashboard, a chart to explore, or a showpiece says plainly what the data is ("Checkout API latency"). Most charts here have no subtitle: one appears only where the headline needs its measure, in a few words.

| Recipe | Chart | Look | Title |
|---|---|---|---|
| [Annotated line](#annotated-line--editorial) | line, events, levels | editorial | finding |
| [Tile map](#tile-map--editorial) | map from GeoJSON | editorial | finding |
| [Parliament](#parliament--editorial) | half donut | editorial | finding |
| [Regression figure](#regression-figure--academic) | scatter, fit, band, residuals | academic | none (caption) |
| [Forest plot](#forest-plot--academic) | custom series, log axis | academic | none (caption) |
| [KPI strip](#kpi-strip--paper) | big numbers, sparklines | paper | labels |
| [Radar](#radar--paper) | radar | paper | finding |
| [Service dashboard](#service-dashboard--clean-web-dark) | linked panels, band, zoom | notecharts-dark | descriptive |
| [Dependency network](#dependency-network--clean-web) | force graph | notecharts | descriptive |
| [Radial clock](#radial-clock--studio) | polar bars | studio | descriptive |
| [Loss surface in 3D](#loss-surface-in-3d--studio) | surface, line3D | studio | descriptive |
| [Contribution calendar](#contribution-calendar--a-custom-look) | calendar heatmap | custom theme | descriptive |

## Setup

```python
import numpy as np
import pandas as pd
from notecharts import Chart, JSCode, palette

rng = np.random.default_rng(7)
NUMBER = JSCode("v => v == null ? '–' : v.toLocaleString(undefined, {maximumFractionDigits: 2})")
COMPACT = JSCode("v => new Intl.NumberFormat('en', {notation: 'compact'}).format(v)")
TOOLTIP = {"confine": True, "valueFormatter": NUMBER}
TOOLBOX = {"feature": {"saveAsImage": {"pixelRatio": 3}, "dataView": {"readOnly": True}, "restore": {}}}
ZOOM = [{"type": "inside"}]


def source(text, color="#666666", font=None):
    """A source line at the bottom left, as a graphic: charts that are read need their source."""
    return {"type": "text", "left": 24, "bottom": 16,
            "style": {"text": text, "fill": color, "fontSize": 12, "fontFamily": font}}
```

## Annotated line · editorial

**Pattern:** say the point in the title, annotate the events that explain it. **Look:** editorial. **Features:** `markLine` events and level segments, `markArea` periods, labels on the rules.

- The headline is the finding; the dashed level of each era *shows* "twice as fast", so the reader doesn't have to estimate it from a noisy line.
- Events are labelled where they happen, not in a legend. The recurring holiday spike is shaded once per year and named once, so it reads as season, not trend.
- Numbers sit on their gridlines (`inside` axis labels). The subtitle is there because the headline needs its measure: what "fast" was measured in.

```python
weeks = pd.date_range("2023-01-02", periods=156, freq="W-MON")
eras = [("2023-01-02", "2023-10-02"), ("2023-10-02", "2024-11-04"), ("2024-11-04", "2025-12-22")]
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
         for y in (2023, 2024, 2025)]
Chart({
    "title": {"text": "Deliveries got twice as fast, in two steps",
              "subtext": "Average days from order to doorstep"},
    "tooltip": TOOLTIP | {"trigger": "axis", "valueFormatter": JSCode("v => v.toFixed(1) + ' days'")},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "grid": {"top": 120, "right": 40, "bottom": 56},
    "xAxis": {"type": "time", "axisLabel": {"formatter": {"year": "{yyyy}", "month": "{MMM}"}, "hideOverlap": True}},
    "yAxis": {"min": 0, "max": 6, "interval": 1,
              "axisLabel": {"inside": True, "verticalAlign": "bottom", "margin": 0}},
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
coverage = {code: int(np.clip(22 + 9 * abs(c - 5) + rng.normal(0, 9), 3, 97)) for code, (c, r) in tiles.items()}

BINS = [0, 20, 40, 60, 80, 100]
RAMP = palette(["#e9eff5", "#1f4e79"], 5)
Chart({
    "title": {"text": "Same-day delivery reaches the coasts, not the middle",
              "subtext": "Share of households in a same-day delivery zone"},
    "tooltip": TOOLTIP | {"formatter": "{b}: {c}%"},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "visualMap": {"type": "piecewise", "orient": "horizontal", "left": 20, "top": 84, "right": "auto",
                  "itemWidth": 28, "itemHeight": 12, "itemGap": 2, "itemSymbol": "rect", "showLabel": True,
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
        {"type": "line", "shape": {"x1": W / 2, "y1": CY - R * 0.55 + 12, "x2": W / 2, "y2": CY - R - 6},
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
- The x axis is a log scale with base 2, so an odds ratio of 0.5 and 2 sit the same distance from 1.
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

Chart({
    "tooltip": TOOLTIP | {"trigger": "item", "formatter": JSCode(
        "p => p.marker + p.name + ': ' + p.value[1].toFixed(2) + ' [' + p.value[2].toFixed(2) + ', ' + p.value[3].toFixed(2) + ']'")},
    "grid": {"left": 190, "right": 190, "top": 64, "bottom": 84, "show": False, "outerBoundsMode": "none"},
    "xAxis": {"type": "log", "logBase": 2, "min": 0.25, "max": 4, "name": "Odds ratio (log scale)",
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
        "renderItem": JSCode("""(params, api) => {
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
        for x, text, align in [(352, "← favours treatment", "right"), (368, "favours control →", "left")]],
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
        "tooltip": {"valueFormatter": JSCode("v => v.toFixed(1)")},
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

**Pattern:** a live signal against its limit, with the events that move it. **Look:** `notecharts-dark`. **Features:** two linked `grid`s, a band from stacked lines, `markLine` deploys and SLO, `markArea` incident, inside zoom plus a slider (720 points), linked `axisPointer`.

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
deploys = {"2025-11-07 14:00": "v2.14", "2025-11-18 10:00": "v2.15", "2025-11-24 16:00": "v2.16"}
TEAL, ORANGE, RED, MUTED = "#76b7b2", "#f28e2b", "#e15759", "#9ca3af"
ms = JSCode("v => v == null ? '–' : v + ' ms'")

Chart({
    "title": {"text": "Checkout API latency", "left": 24, "top": 18},
    "legend": {"top": 22, "right": 24, "left": "auto", "bottom": "auto", "data": ["p50", "p95", "Errors"]},
    "tooltip": TOOLTIP | {"trigger": "axis", "axisPointer": {"type": "cross", "label": {"backgroundColor": "#263042"}}},
    "toolbox": TOOLBOX | {"top": 52, "right": 20},
    "axisPointer": {"link": [{"xAxisIndex": "all"}]},
    "grid": [{"left": 64, "right": 32, "top": 84, "height": 230}, {"left": 64, "right": 32, "top": 348, "height": 70}],
    "xAxis": [{"type": "time", "gridIndex": i, "axisLabel": {"show": i == 1, "hideOverlap": True,
              "formatter": {"day": "{d} {MMM}", "hour": "{HH}:{mm}"}}} for i in (0, 1)],
    "yAxis": [{"type": "value", "gridIndex": 0, "max": 600, "axisLabel": {"formatter": "{value} ms"}},
              {"type": "value", "gridIndex": 1, "name": "errors / h", "nameTextStyle": {"color": MUTED, "align": "left"},
               "splitNumber": 2, "minInterval": 1}],
    "dataZoom": [{"type": "inside", "xAxisIndex": [0, 1], "start": 40, "end": 80},
                 {"type": "slider", "xAxisIndex": [0, 1], "top": 452, "height": 28}],
    "series": [
        {"type": "line", "name": "p50", "data": list(zip(hours, p50)), "stack": "band", "color": TEAL,
         "showSymbol": False, "lineStyle": {"width": 1.5}, "tooltip": {"valueFormatter": ms},
         "markLine": {"silent": True, "symbol": "none", "lineStyle": {"color": MUTED, "type": "dotted"},
                      "label": {"formatter": "{b}", "color": MUTED, "fontSize": 12},
                      "data": [{"xAxis": t, "name": v} for t, v in deploys.items()]},
         "markArea": {"silent": True, "itemStyle": {"color": "rgba(225, 87, 89, 0.12)"},
                      "label": {"color": RED, "fontSize": 12, "position": "insideTopLeft"},
                      "data": [[{"name": "Incident · rolled back", "xAxis": "2025-11-18 10:00"},
                                {"xAxis": "2025-11-19 09:00"}]]}},
        {"type": "line", "name": "p95", "data": list(zip(hours, p95 - p50)), "stack": "band", "color": ORANGE,
         "showSymbol": False, "lineStyle": {"width": 1.5}, "areaStyle": {"color": ORANGE, "opacity": 0.12},
         "tooltip": {"valueFormatter": JSCode("v => v == null ? '–' : '+' + v + ' ms over p50'")},
         "markLine": {"silent": True, "symbol": "none", "lineStyle": {"color": RED, "type": "dashed"},
                      "label": {"formatter": "SLO 400 ms", "position": "insideEndTop", "color": RED, "fontSize": 12},
                      "data": [{"yAxis": 400}]}},
        {"type": "bar", "name": "Errors", "data": list(zip(hours, errors)), "xAxisIndex": 1, "yAxisIndex": 1,
         "color": RED, "barMaxWidth": 3, "large": True},
    ],
}, theme="notecharts-dark", width=760, height=500)
```

## Dependency network · clean web

**Pattern:** who depends on whom, with the load-bearing nodes made big. **Look:** `notecharts`. **Features:** a force-directed `graph`, `categories` as the legend, `emphasis.focus: "adjacency"`, `labelLayout`.

- A descriptive title: the reader explores this one, so the title names the network and nothing more. The legend explains colour; size is obvious once two nodes are hovered.
- Node size is the number of dependents, so the packages everything leans on are found without reading a label. Colour is the package's family, at most four.
- Arrows point from a package to what it needs, edges take their source's colour faintly, and hovering a node greys everything but its neighbours. Drag and zoom are on: a network is read by poking it.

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
    "notecharts": ["ipython", "palettable", "zstandard", "typing-extensions"],
}
families = {"Arrays and frames": ["numpy", "pandas", "xarray", "dask", "narwhals"],
            "Science and ML": ["scipy", "scikit-learn", "statsmodels", "patsy"],
            "Plotting": ["matplotlib", "seaborn", "plotly", "altair", "notecharts", "contourpy"]}
family = {p: i for i, ps in enumerate(families.values()) for p in ps}
names = sorted({p for k, v in needs.items() for p in [k, *v]})
dependents = {p: sum(p in v for v in needs.values()) for p in names}

Chart({
    "title": {"text": "Dependencies of the Python data stack"},
    "tooltip": TOOLTIP | {"formatter": JSCode("p => p.dataType === 'edge' ? p.data.source + ' needs ' + p.data.target"
                                              " : p.name + ': ' + p.value + ' dependents'")},
    "toolbox": TOOLBOX | {"right": 20, "top": 20},
    "legend": {"data": [*families, "Utilities"], "bottom": 16},
    "series": [{
        "type": "graph", "layout": "force", "roam": True, "draggable": True, "top": 100, "bottom": 64,
        "categories": [{"name": n} for n in [*families, "Utilities"]],
        "data": [{"name": p, "value": d, "category": family.get(p, 3), "symbolSize": 10 + 7 * d,
                  "label": {"fontWeight": 600 if d >= 4 else 400, "color": "#333333" if d >= 2 or p in needs else "#888888"}}
                 for p, d in dependents.items()],
        "links": [{"source": k, "target": t} for k, v in needs.items() for t in v],
        "force": {"repulsion": 150, "edgeLength": [30, 80], "gravity": 0.2, "layoutAnimation": False},
        "itemStyle": {"borderColor": "#ffffff", "borderWidth": 1.5},
        "label": {"show": True, "position": "right", "fontSize": 12},
        "labelLayout": {"hideOverlap": True},
        "edgeSymbol": ["none", "arrow"], "edgeSymbolSize": 5,
        "lineStyle": {"color": "source", "opacity": 0.35, "width": 1, "curveness": 0.08},
        "emphasis": {"focus": "adjacency", "lineStyle": {"width": 2, "opacity": 0.9}},
    }],
}, theme="notecharts", width=760, height=600)
```

## Radial clock · studio

**Pattern:** a cycle drawn as a cycle. **Look:** studio. **Features:** `polar` bars with `roundCap`, a hidden `visualMap` on the theme's sequential scale, a glow on the peak bar only.

- A descriptive title for a showpiece: the shape is the hook, and the centre names the peak, so the title can just say what is measured.
- Hours run clockwise from midnight at the top, like a clock, so no reader needs the axis. Only four hours are labelled.
- Colour repeats the value on the studio ramp (navy to amber), so the busy hours are bright and the quiet ones sink into the background. The single peak glows.

```python
hour = np.arange(24)
around = lambda h, w: np.exp(-(np.minimum(abs(hour - h), 24 - abs(hour - h)) / w) ** 2)
streams = (18 + 34 * around(8, 1.5) + 40 * around(18, 2) + 70 * around(23, 1.8)).round(1)
peak = int(streams.argmax())
CLOCK = {0: "midnight", 6: "6 am", 12: "noon", 18: "6 pm"}
W, H = 560, 600
Chart({
    "title": [{"text": "Streams by hour of day"},
              {"text": f"{{n|{(peak - 1) % 12 + 1} {'am' if peak < 12 else 'pm'}}}\n{{c|busiest hour}}", "left": "center", "top": H * 0.56 - 34,
               "textStyle": {"rich": {"n": {"fontSize": 34, "fontWeight": 700, "color": "#ffffff"},
                                      "c": {"fontSize": 13, "color": "#8c92ad", "padding": [6, 0, 0, 0]}}}}],
    "tooltip": TOOLTIP | {"formatter": JSCode("p => p.name + ':00 · ' + p.value + 'k streams'")},
    "polar": {"center": ["50%", "56%"], "radius": ["24%", "72%"]},
    "angleAxis": {"type": "category", "data": [str(h) for h in hour], "startAngle": 90 + 360 / 48, "clockwise": True,
                  "axisLine": {"show": False}, "axisTick": {"show": False}, "splitLine": {"show": False},
                  "axisLabel": {"interval": 0, "color": "#8c92ad", "fontSize": 12, "margin": 10,
                                "formatter": JSCode(f"v => ({CLOCK})[v] || ''".replace("'", '"'))}},
    "radiusAxis": {"show": False, "max": streams.max() * 1.02},
    "visualMap": {"show": False, "dimension": 0, "min": 0, "max": float(streams.max())},
    "series": [{"type": "bar", "coordinateSystem": "polar", "roundCap": True, "barCategoryGap": "28%",
                "data": [{"value": [v, str(h)], "itemStyle": {"shadowBlur": 24, "shadowColor": "#ffc15e"} if h == peak else {}}
                         for h, v in zip(hour, streams)]}],
}, theme="studio", width=W, height=H)
```

## Loss surface in 3D · studio

**Pattern:** a real third dimension, and a path across it. **Look:** studio. **Features:** ECharts-GL `surface` with a wireframe, a `line3D` path and `scatter3D` end points, a hidden `visualMap` on z, a fixed camera (`viewControl`).

- 3D earns its place here: x and y are the two parameters and z is the loss, so the valleys are data, not decoration.
- The surface takes the studio ramp by height, so the low valleys sink into the navy and the ridges catch the light. The optimiser's path is the one amber line, with a dot at each end. Downhill says which end is which, so they need no labels.
- The camera is set, not left to defaults: high enough to see both valleys, turned so the path runs across the view rather than away from it.

```python
loss = lambda x, y: (1 - 0.9 * np.exp(-((x - 1) ** 2 + (y - 0.5) ** 2) / 0.8)
                     - 0.6 * np.exp(-((x + 1.2) ** 2 + (y + 1) ** 2) / 0.5) + 0.05 * (x ** 2 + y ** 2))
axis = np.linspace(-3, 3, 61).round(2)
surface = [[x, y, round(float(loss(x, y)), 4)] for y in axis for x in axis]

point, velocity, path = np.array([-2.4, 2.2]), np.zeros(2), []
for _ in range(80):                                       # gradient descent with momentum
    path.append([*point.round(3), round(float(loss(*point)) + 0.02, 4)])
    grad = np.array([loss(point[0] + 1e-4, point[1]) - loss(point[0] - 1e-4, point[1]),
                     loss(point[0], point[1] + 1e-4) - loss(point[0], point[1] - 1e-4)]) / 2e-4
    velocity = 0.85 * velocity - 0.12 * grad
    point = point + velocity

AMBER, MUTED = "#ffc15e", "#8c92ad"
dim = {"axisLine": {"lineStyle": {"color": "#232842"}}, "axisLabel": {"show": False},
       "axisTick": {"show": False}, "splitLine": {"lineStyle": {"color": "#232842"}},
       "nameTextStyle": {"color": MUTED, "fontSize": 13}}
Chart({
    "title": {"text": "Loss surface and the optimiser's path"},
    "tooltip": {},
    "visualMap": {"show": False, "seriesIndex": 0, "dimension": 2, "min": 0.1, "max": 1.6},
    "grid3D": {"boxHeight": 45, "top": 40, "viewControl": {"alpha": 32, "beta": 35, "distance": 190},
               "light": {"main": {"intensity": 1.1, "alpha": 40}, "ambient": {"intensity": 0.35}},
               "axisPointer": {"show": False}},
    "xAxis3D": dim | {"name": "w₁"}, "yAxis3D": dim | {"name": "w₂"}, "zAxis3D": dim | {"name": "loss"},
    "series": [
        {"type": "surface", "data": surface, "shading": "lambert", "silent": True,
         "wireframe": {"show": True, "lineStyle": {"color": "rgba(255, 255, 255, 0.10)", "width": 1}}},
        {"type": "line3D", "data": path, "lineStyle": {"color": AMBER, "width": 4}},
        {"type": "scatter3D", "data": [path[0], path[-1]], "symbolSize": 12, "itemStyle": {"color": AMBER}},
    ],
}, theme="studio", width=720, height=560)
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
rate = np.where(days.dayofweek < 5, 5, 0.8) * np.where((days.month == 8) & (days.day < 22), 0.05, 1)
commits = rng.poisson(rate * rng.gamma(2, 0.6, len(days)))
Chart({
    "title": {"text": f"{commits.sum():,} commits in 2025"},
    "tooltip": {"formatter": JSCode("p => p.value[0] + '  ' + p.value[1] + ' commits'")},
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
| `sankey` | `data`: `[{"name"}]`, `links`: `[{"source", "target", "value"}]` | `"lineStyle": {"color": "gradient", "curveness": 0.5}`, `"emphasis": {"focus": "adjacency"}`. Nodes must not form a cycle. |
| `treemap`, `sunburst` | nested `[{"name", "value", "children": [...]}]` | `"leafDepth": 1` on a treemap lets readers drill down one level at a time. |
| `heatmap` on a `calendar` | `[["2025-03-14", 7], ...]` | See [the contribution calendar](#contribution-calendar--a-custom-look). |
| `gauge` | `[{"value", "name"}]` | A tick gauge for one share of a whole: [looks.md](looks.md#paper). |
| `custom` | any rows; `renderItem` draws each | Gantt bars, error bars, intervals, the [forest plot](#forest-plot--academic). |
| `map` | `"map": geojson` or a GeoDataFrame | No `registerMap`. Name regions in `data` as the GeoJSON's `properties.name`. |

Code outside a gallery example's `option` (`myChart.on(...)`, `setInterval`) has no equivalent here; keep the declarative part.
