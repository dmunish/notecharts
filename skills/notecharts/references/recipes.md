# Recipes

Fourteen finished charts, no two with the same form. Each combines a pattern ([patterns.md](patterns.md)), a look ([looks.md](looks.md)) and features ([features.md](features.md)), says why it is built that way, and runs as written. Pick by what the data has to show, then swap in your data and check that the reasons still hold. To restyle one, change its theme and colour constants, then look at the render again.

| Recipe | Shows | Form | Look |
|---|---|---|---|
| [Traffic in layers](#traffic-in-layers) | a total and its parts over time | stacked areas, edge to edge | notecharts-dark, own background |
| [Annotated line](#annotated-line) | what changed, and why | line with events and levels | editorial |
| [Neon donut](#neon-donut) | parts of a whole, few of them | donut with gradients and glow | notecharts-dark |
| [Fuel economy ridges](#fuel-economy-ridges) | a distribution shifting over years | ridgeline | notecharts, warm surface |
| [Seattle, day by day](#seattle-day-by-day) | a yearly cycle, two measures | radial bars and bubbles | studio |
| [Simpson's paradox](#simpsons-paradox) | a trend that reverses by group | scatter, fits and bands, two panels | academic |
| [Where the money goes](#where-the-money-goes) | a whole split in stages | sankey | notecharts |
| [Hours of daylight](#hours-of-daylight) | a span changing over the year | areas from night to day | paper |
| [Seats in parliament](#seats-in-parliament) | parts against a threshold | one dot per seat | editorial |
| [Route to chaos](#route-to-chaos) | structure in 90,000 points | point cloud over a linked panel | academic |
| [Tile map](#tile-map) | where, with equal regions | map from GeoJSON | editorial |
| [Dependency network](#dependency-network) | who depends on whom | force-directed graph | notecharts-dark |
| [Income race](#income-race) | an overtaking, in order | two-line race, recorded as MP4 | notecharts-dark |
| [Noise cloud in 3D](#noise-cloud-in-3d) | a field in three dimensions | scatter3D, sliced | studio |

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


def source(text, color="#666666", font="Libre Franklin"):
    """A source line at the bottom left, as a graphic: charts that are read need their source."""
    return {"type": "text", "left": 24, "bottom": 16,
            "style": {"text": text, "fill": color, "fontSize": 12, "fontFamily": font}}
```

## Traffic in layers

**Pattern:** a total and what it is made of, from noisy monitoring data. **Look:** `notecharts-dark` with its own night background, in Space Grotesk. **Features:** stacked areas, horizontal gradients, `markLine` and `markPoint` as value tags, a rich-text headline.

- The same data as six thin lines over a grid is a monitoring panel. What changes it is the form, before any colour: filled shapes that run edge to edge, one number many times larger than the rest, and two tagged values in place of a y axis. The tags are the two numbers the headline divides, so the claim can be checked.
- The data is edited before it is styled. Half-minute medians remove the sensor jitter, and three operations too small to see join the bottom layer, whose name says so. The total stays whole.
- The layers may stack because operations add up. Names sit on the layers beside the peak, so there is no legend.
- The gradients run along time and encode nothing; they lead the eye to the busy end. Exact values are in the tooltip. Someone on call needs the axis and the thin lines instead.

```python
clock = pd.date_range("2026-01-05 16:08", "2026-01-05 16:38", freq="10s")
minute = np.arange(len(clock)) / 6


def level(starts, values, noise):
    """A service's rate: it holds a value until the next start, with sensor noise on top."""
    return np.array(values)[np.searchsorted(starts, minute, "right") - 1] + rng.normal(0, noise, len(clock))


ops = pd.DataFrame({
    "command": level([0, 3, 8, 17, 19, 22, 24, 27], [15.2, 21, 15.5, 21.3, 24.4, 19, 16, 24.5], 0.2),
    "query": level([0, 3, 8, 17, 19, 20.5, 22, 24, 27], [1.3, 4.2, 1.2, 4.6, 9.5, 14.2, 10.8, 3, 9], 0.15),
    "update": np.interp(minute, [0, 5, 10, 14, 20, 23, 26, 30], [3.4, 1.3, 3, 1.7, 5.8, 5.6, 2, 5.6]),
    "insert": level([0], [0.3], 0.03), "delete": level([0], [0.1], 0.02), "getmore": level([0], [0.05], 0.01),
}, index=clock)

# Edit the data first: half-minute medians drop the jitter, and what is too small to see joins a layer
layers = ops.resample("30s").median()
layers = pd.DataFrame({"updates, other": layers[["update", "insert", "delete", "getmore"]].sum(axis=1),
                       "queries": layers["query"], "commands": layers["command"]})
total = layers.sum(axis=1)
peak, calm = total.idxmax(), total.between_time("16:17", "16:24").idxmin()
middle = layers.cumsum(axis=1) - layers / 2                           # where each layer's name sits

RAMPS = {"updates, other": ["#0b5f6b", "#3dffb0"], "queries": ["#1f3fa8", "#4a86ff"], "commands": ["#2b1a66", "#7a3fe0"]}
NIGHT, PILL, SOFT = "#05060d", "#161c38", "#93a3cc"
hidden = {"show": False}
across = lambda stops: {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0,
                        "colorStops": [{"offset": i, "color": c} for i, c in enumerate(stops)]}
Chart({
    "backgroundColor": {"type": "radial", "x": 0.7, "y": 0.5, "r": 0.7,
                        "colorStops": [{"offset": 0, "color": "#0c2a5e"}, {"offset": 1, "color": NIGHT}]},
    "textStyle": {"fontFamily": "Space Grotesk"},
    "title": {"text": f"{{n|{total[peak] / total[calm]:.1f}×}}\n{{c|the calm rate, at the {peak:%H:%M} peak}}",
              "left": 32, "top": 28, "textStyle": {"rich": {
                  "n": {"fontSize": 72, "fontWeight": 700, "color": "#ffffff"},
                  "c": {"fontSize": 16, "color": SOFT, "padding": [8, 0, 0, 0]}}}},
    "tooltip": TOOLTIP | {"trigger": "axis"},
    "grid": {"left": 0, "right": 0, "top": 84, "bottom": 40, "outerBoundsMode": "none"},    # edge to edge
    "xAxis": {"type": "time", "axisLine": hidden, "splitNumber": 4,
              "axisLabel": {"color": SOFT, "showMinLabel": False, "showMaxLabel": False}},
    "yAxis": {"show": False, "max": 52},
    "series": [
        *[{"type": "line", "stack": "ops", "name": name, "data": list(zip(layers.index, layers[name].round(2))),
           "symbol": "none", "lineStyle": {"width": 0}, "smooth": 0.35, "smoothMonotone": "x",
           "areaStyle": {"opacity": 1, "color": across(stops)}, "color": stops[1],
           "markPoint": {"silent": True, "symbolSize": 0.1, "label": {
               "formatter": name, "position": "right", "distance": 8, "fontSize": 13,
               "color": NIGHT if name == "updates, other" else "#ffffff"}, "data": [{"coord": [peak, middle.loc[peak, name]]}]}}
          for name, stops in RAMPS.items()],
        {"type": "line", "data": [], "silent": True, "z": 9,
         "markLine": {"symbol": "none", "label": hidden, "lineStyle": {"type": "solid", "width": 2, "color": PILL},
                      "data": [[{"coord": [t, 0]}, {"coord": [t, total[t] + 5]}] for t in (calm, peak)]},
         "markPoint": {"symbol": "roundRect", "symbolSize": [84, 34], "itemStyle": {"color": PILL},
                       "label": {"formatter": "{b}", "fontSize": 15, "fontWeight": 600, "color": "#ffffff"},
                       "data": [{"name": f"{total[t]:.0f} ops/s", "coord": [t, total[t] + 5]} for t in (calm, peak)]}},
    ],
}, theme="notecharts-dark", width=760, height=460)
```

## Annotated line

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

## Neon donut

**Pattern:** parts of a whole, with few parts. **Look:** `notecharts-dark`. **Features:** a gradient and a glow per slice from one palette, rich-text labels, the total in the centre.

- Three colours per slice, one palette call each: a lightened top left, a darkened bottom right and a translucent glow. The shift is small (±0.15), so each slice keeps its own hue and the ring reads as lit from one side.
- Each fact appears once: shares on the labels, amounts in the tooltip, the total in the centre. The centre text is a `graphic` at the ring's own centre point, so it is centred exactly.
- The gaps and round corners come from the theme. `padAngle` is an angle, so in a full pie the gaps visibly widen towards the rim; on a ring they look even.
- Largest first from twelve o'clock, so the slices read clockwise as a ranking.

```python
funds = {"Wildlife": 480, "Forest": 350, "Ocean": 220, "Disaster tech": 115, "Community": 60}
n, total = len(funds), sum(funds.values())
light = palette("Plasma", n, lighten=0.15)
deep = palette("Plasma", n, lighten=-0.15, saturate=-0.05)
glow = palette("Plasma", n, lighten=-0.2, alpha=0.8)
CENTER = [350, 280]
Chart({
    "title": {"text": "Conservation fund allocation"},
    "tooltip": {"formatter": "{b}: ${c}k"},
    "toolbox": {"feature": {"restore": {}, "saveAsImage": {"pixelRatio": 3}}},
    "series": [{
        "type": "pie", "radius": [100, 162], "center": CENTER,
        "label": {"formatter": JS("p => `{b|${p.name}}\\n{d|${Math.round(p.percent)}%}`"), "rich": {
            "b": {"color": "#9ca3af", "fontSize": 13, "lineHeight": 20},
            "d": {"color": "#d1d5db", "fontSize": 15, "fontWeight": 700}}},
        "data": [{"name": k, "value": v, "labelLine": {"lineStyle": {"width": 2, "color": a}},
                  "itemStyle": {"shadowBlur": 25, "shadowColor": g, "color": {
                      "type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 1,
                      "colorStops": [{"offset": 0, "color": a}, {"offset": 1, "color": b}]}}}
                 for (k, v), a, b, g in zip(funds.items(), light, deep, glow)],
    }],
    "graphic": [{"type": "text", "silent": True, "x": CENTER[0], "y": CENTER[1], "style": {
        "text": f"{{n|${total / 1000:.1f}M}}\n{{c|in {n} funds}}", "align": "center", "verticalAlign": "middle", "rich": {
            "n": {"fontSize": 42, "fontWeight": 700, "fill": "#e4e7ec", "fontFamily": "Google Sans", "align": "center"},
            "c": {"fontSize": 14, "fill": "#9ca3af", "fontFamily": "Google Sans", "align": "center", "padding": [4, 0, 0, 0]}}}}],
}, theme="notecharts-dark", width=700, height=500)
```

## Fuel economy ridges

**Pattern:** a distribution that shifts over time. **Look:** clean web on a warm surface, in Outfit. **Features:** one line series per row with its own `areaStyle.origin`, a gradient shared by every row, a scatter of medians.

- Twelve histograms would need twelve panels. Overlapping ridges put every year on one x axis, so the drift to the right is one movement, and the two humps of the early years stay visible where a line of averages would hide them.
- Each curve has the same area, so a tall ridge means similar cars, not more cars. The dot marks the median, which is what the title claims.
- Every row spans the same x range, so the one gradient gives each mpg the same colour in all of them: position and colour say the same thing.
- A rim in the surface colour separates the rows, as a border would, without adding a line. Heights have no axis, because only the shapes are compared.

```python
from vega_datasets import data

cars = data.cars().dropna(subset=["Miles_per_Gallon"])
by_year = cars.groupby(cars["Year"].dt.year)["Miles_per_Gallon"]
mpg = np.linspace(5, 50, 120)


def density(values, bandwidth=2):
    """A smoothed histogram: one small bell per car, summed and scaled so that the area is 1."""
    return np.exp(-((mpg[:, None] - values.to_numpy()) / bandwidth) ** 2 / 2).mean(axis=1) / bandwidth / 2.507


years, medians = [*map(str, by_year.groups)][:-1] + ["1981–82"], by_year.median()    # the file dates both years 1982
curves = np.array([density(v) for _, v in by_year]) * 22              # tall enough to overlap the row above
rows = np.arange(len(years))[::-1]                                    # the first year on top
RAMP = palette("agSunset", 5, reverse=True)
heat = {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0,
        "colorStops": [{"offset": i / 4, "color": c} for i, c in enumerate(RAMP)]}
PAPER, INK, MUTED = "#fffaf3", "#2a1a3a", "#7d6f80"
hidden = {"show": False}
Chart({
    "backgroundColor": PAPER,
    "textStyle": {"fontFamily": "Outfit"},
    "title": {"text": f"The typical car went from {medians.iloc[0]:.0f} to {medians.iloc[-1]:.0f} miles per gallon",
              "subtext": f"{len(cars)} models by fuel economy, one row per model year; the dot is the median",
              "textStyle": {"fontSize": 24, "fontWeight": 600, "color": INK}, "subtextStyle": {"fontSize": 14, "color": MUTED}},
    "grid": {"left": 80, "right": 24, "top": 96, "bottom": 40, "outerBoundsMode": "none"},
    "xAxis": {"min": 5, "max": 50, "splitLine": hidden,
              "axisLabel": {"color": MUTED, "formatter": JS("v => v % 10 ? '' : v === 50 ? '' : v === 10 ? '10 mpg' : v")}},
    "yAxis": {"min": 0, "max": len(years) + 1.6, "interval": 1, "splitLine": hidden, "axisLabel": {
        "color": INK, "fontSize": 13, "verticalAlign": "bottom", "margin": 16,
        "formatter": JS(f"v => {json.dumps(years[::-1])}[v] ?? ''")}},
    "series": [
        *[{"type": "line", "name": year, "data": np.column_stack([mpg, row + curve]).round(3), "symbol": "none",
           "silent": True, "z": 3 + i, "lineStyle": {"color": PAPER, "width": 2},
           "areaStyle": {"color": heat, "opacity": 0.95, "origin": int(row)}}
          for i, (year, row, curve) in enumerate(zip(years, rows, curves))],
        {"type": "scatter", "z": 30, "symbolSize": 9, "data": np.column_stack([medians, rows + 0.12]),
         "itemStyle": {"color": PAPER, "borderColor": INK, "borderWidth": 2, "opacity": 1},
         "tooltip": {"formatter": JS("p => 'median ' + p.value[0] + ' mpg'")}},
    ],
    "tooltip": TOOLTIP,
}, width=720, height=640)
```

## Seattle, day by day

**Pattern:** a year as a cycle, with two measures. **Look:** studio. **Features:** a `custom` series on a `polar` axis, `visualMap` read in `renderItem` through `api.visual`, rain as a second polar series, the finding in the centre.

- A circle suits a year because December touches January. It is for the shape of the year; to compare two dates, use a straight axis.
- Each bar runs from a day's low to its high, with rings at 0 and 20 °C to read them against, and takes its colour from the day's mean.
- Rain goes outside on its own ring, so it never covers a bar. Area follows the amount, and the dry stretch is the empty arc that the headline names.
- The centre of a circle is empty and the eye starts there, so the headline goes there. The radius axis starts well below zero to make the room.

```python
from vega_datasets import data

weather = data.seattle_weather()
weather = weather[weather["date"].dt.year == 2015].reset_index(drop=True)
dry = weather["date"].dt.month.isin([5, 6, 7])
share = weather.loc[dry, "precipitation"].sum() / weather["precipitation"].sum()
days = [[i, low, high, round((low + high) / 2, 1)] for i, (low, high) in
        enumerate(zip(weather["temp_min"], weather["temp_max"]))]
rain = [[42, i, mm] for i, mm in enumerate(weather["precipitation"]) if mm > 0]        # beyond the last ring
months = [{"value": [-9, d.day_of_year + 13], "label": {"formatter": f"{d:%b}"}}
          for d in pd.date_range("2015-01-01", periods=12, freq="MS")]
INK, MUTED, RAIN = "#e8eaf6", "#8c92ad", "#5fb8ff"
hidden = {"show": False}
Chart({
    "title": {"text": f"{{n|{share:.0%}}}\n{{c|of Seattle's rain in 2015\nfell from May to July}}", "left": "center", "top": 302,
              "textStyle": {"rich": {"n": {"fontSize": 52, "fontWeight": 700, "color": INK, "align": "center"},
                                     "c": {"fontSize": 14, "color": MUTED, "lineHeight": 20, "align": "center"}}}},
    "tooltip": {},
    "polar": {"center": ["50%", "48%"], "radius": [0, "90%"]},
    "angleAxis": {"type": "category", "data": [f"{d:%d %b}" for d in weather["date"]], "startAngle": 90,
                  "axisLine": hidden, "axisTick": hidden, "axisLabel": hidden},
    "radiusAxis": {"min": -40, "max": 45, "interval": 20, "axisLine": hidden, "axisTick": hidden, "z": 10,
                   "splitLine": {"lineStyle": {"color": ["transparent", "transparent", "#2c3252", "#2c3252", "transparent"]}},
                   "axisLabel": {"color": INK, "textBorderColor": "#0e1120", "textBorderWidth": 4,
                                 "formatter": JS("v => v === 0 || v === 20 ? v + '°C' : ''")}},
    "visualMap": {"show": False, "seriesIndex": 0, "dimension": 3, "min": 2, "max": 27,
                  "inRange": {"color": ["#5b6cff", "#3dd9d6", "#ffd166", "#ff7b54", "#ff3d6e"]}},
    "series": [
        {"type": "custom", "name": "Temperature", "coordinateSystem": "polar", "data": days, "z": 3,
         "encode": {"angle": 0, "radius": [1, 2], "tooltip": [1, 2]}, "dimensions": ["day", "low °C", "high °C", "mean"],
         "renderItem": JS("""(params, api) => {
             const [x1, y1] = api.coord([api.value(1), api.value(0)]), [x2, y2] = api.coord([api.value(2), api.value(0)]);
             return {type: 'line', shape: {x1, y1, x2, y2},
                     style: {stroke: api.visual('color'), lineWidth: 2.6, lineCap: 'round'}};
         }""")},
        {"type": "scatter", "name": "Rain, mm", "coordinateSystem": "polar", "data": rain, "color": RAIN,
         "symbolSize": JS("v => 3.4 * Math.sqrt(v[2])"), "itemStyle": {"opacity": 0.45, "borderWidth": 0}},
        {"type": "scatter", "coordinateSystem": "polar", "data": months, "symbolSize": 0.1, "silent": True,
         "label": {"show": True, "position": "inside", "color": MUTED, "fontSize": 12}},
    ],
    "graphic": [{"type": "text", "left": 28, "bottom": 24, "style": {
        "text": "Bars run from each day's low to its high.\nDots are rain: the larger, the more fell.",
        "fill": MUTED, "fontSize": 13, "lineHeight": 19, "fontFamily": "Bricolage Grotesque"}}],
}, theme="studio", width=720, height=740)
```

## Simpson's paradox

**Pattern:** a trend that reverses once the groups are separated. **Look:** academic, as SVG. **Features:** two panels on one scale, least-squares fits with confidence bands from stacked lines, groups told apart by colour, marker and a label in place.

- The same 150 flowers appear in both panels. Panel (a) uses one grey, so nothing hints at the groups before panel (b) shows them, and the slope goes from falling to rising.
- The panels share their axes, so the points can be matched by position, and the length axis is labelled once.
- Species differ in colour (Okabe-Ito) and in marker, so the figure survives greyscale. Names and correlations sit in empty corners, so there is no legend.
- Each line stops where its points stop: a fit says nothing beyond its data.

```python
from vega_datasets import data

iris = data.iris()
MARKS = {"setosa": ("Setosa", "#0072b2", "circle"), "versicolor": ("Versicolor", "#d55e00", "triangle"),
         "virginica": ("Virginica", "#009e73", "diamond")}
GREY, INK = "#8a8a8a", "#000000"


def fit(x, y, color, panel):
    """A least-squares line with its 95% confidence band, drawn over the x range of its own points."""
    slope, intercept = np.polyfit(x, y, 1)
    at = np.linspace(x.min(), x.max(), 40)
    error = np.sqrt(((y - intercept - slope * x) ** 2).sum() / (len(x) - 2)
                    * (1 / len(x) + (at - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum()))
    line = {"type": "line", "xAxisIndex": panel, "yAxisIndex": panel, "symbol": "none", "silent": True, "color": color}
    edge = line | {"stack": f"band {panel} {color}", "stackStrategy": "all", "lineStyle": {"width": 0}}
    middle = intercept + slope * at
    return [edge | {"data": np.column_stack([at, middle - 1.98 * error])},
            edge | {"data": np.column_stack([at, 3.96 * error]), "areaStyle": {"color": color, "opacity": 0.15}},
            line | {"data": np.column_stack([at, middle]), "lineStyle": {"width": 2}}]


def points(rows, panel, color, symbol):
    return {"type": "scatter", "xAxisIndex": panel, "yAxisIndex": panel, "color": color, "symbol": symbol,
            "symbolSize": 7, "itemStyle": {"opacity": 0.55}, "data": rows[["sepalWidth", "sepalLength"]].to_numpy()}


r = lambda rows: f"{rows['sepalWidth'].corr(rows['sepalLength']):+.2f}".replace("-", "−")
series = [points(iris, 0, GREY, "circle"), *fit(iris["sepalWidth"], iris["sepalLength"], INK, 0)]
notes = [{"text": f"r = {r(iris)}", "x": 344, "y": 304, "fill": INK}]
for (species, (name, color, symbol)), (x, y) in zip(MARKS.items(), [(684, 296), (474, 62), (684, 62)]):
    rows = iris[iris["species"] == species]
    series += [points(rows, 1, color, symbol), *fit(rows["sepalWidth"], rows["sepalLength"], color, 1)]
    notes.append({"text": f"{name}\nr = {r(rows)}", "x": x, "y": y, "fill": color})
Chart({
    "title": [{"text": "(a)  All flowers", "left": 64, "top": 14}, {"text": "(b)  By species", "left": 400, "top": 14}],
    "grid": [{"left": left, "width": 296, "top": 48, "height": 300, "outerBoundsMode": "none"} for left in (64, 400)],
    "xAxis": [{"type": "value", "gridIndex": i, "min": 1.8, "max": 4.6, "interval": 0.4, "name": "Sepal width (cm)"} for i in (0, 1)],
    "yAxis": [{"type": "value", "gridIndex": i, "min": 4, "max": 8, "interval": 1, "name": "Sepal length (cm)" if i == 0 else "",
               "axisLabel": {"show": i == 0}} for i in (0, 1)],
    "series": series,
    "graphic": [{"type": "text", "z": 9, "style": note | {
        "align": "right", "fontSize": 14, "lineHeight": 18, "fontFamily": "STIX Two Text", "fontWeight": 600}} for note in notes],
}, theme="academic", renderer="svg", width=720, height=410)
```

*Figure 1. Sepal length against sepal width for 150 iris flowers (Fisher, 1936), with least-squares fits and 95% confidence bands. (a) Pooled, the correlation is weakly negative. (b) Within each species it is positive.* The caption is Markdown under the chart, as in the paper; the chart carries no headline.

## Where the money goes

**Pattern:** a whole split in stages. **Look:** clean web. **Features:** `sankey` with `layoutIterations: 0`, gradient links, value-first labels.

- Set to $100 of revenue, every amount is also a percentage.
- One path is blue, revenue to profit, and it runs straight along the top; costs fall away from it in grey. `layoutIterations: 0` keeps the nodes in the order given, so the flows don't cross. The automatic order crossed four of them.
- Labels lead with the amount, and only the one in the title is large.

```python
flows = [("Subscriptions", "Revenue", 71), ("Services", "Revenue", 18), ("Marketplace", "Revenue", 11),
         ("Revenue", "Gross profit", 68), ("Revenue", "Hosting and support", 32),
         ("Gross profit", "Operating profit", 27), ("Gross profit", "Engineering", 19),
         ("Gross profit", "Sales and marketing", 15), ("Gross profit", "Admin", 7),
         ("Operating profit", "Net profit", 21), ("Operating profit", "Tax", 6)]
kept = {"Gross profit", "Operating profit", "Net profit"}              # the path the headline follows
nodes = ["Subscriptions", "Services", "Marketplace", "Revenue", "Gross profit", "Operating profit", "Net profit", "Tax",
         "Engineering", "Sales and marketing", "Admin", "Hosting and support"]     # top to bottom in each column
size = {n: max(sum(v for a, _, v in flows if a == n), sum(v for _, b, v in flows if b == n)) for n in nodes}
first, last = {"Subscriptions", "Services", "Marketplace"}, {a for a, _, _ in flows}
BLUE, GREY, INK, MUTED = "#4766e5", "#c5cad3", "#1c2230", "#687083"
shade = lambda n: BLUE if n in kept else "#8fa3f0" if n in first or n == "Revenue" else GREY
Chart({
    "title": {"text": f"${size['Net profit']} of every $100 is left as profit", "textStyle": {"fontSize": 24, "fontWeight": 600}},
    "tooltip": TOOLTIP | {"valueFormatter": JS("v => '$' + v")},
    "series": [{
        "type": "sankey", "left": 130, "right": 150, "top": 122, "bottom": 36,
        "nodeWidth": 6, "nodeGap": 24, "draggable": False, "layoutIterations": 0,
        "emphasis": {"focus": "adjacency"}, "lineStyle": {"color": "gradient", "opacity": 0.45, "curveness": 0.55},
        "data": [{"name": n, "itemStyle": {"color": shade(n), "borderWidth": 0}, "label": {
            "position": "left" if n in first else "right" if n not in last else "top",
            "align": None if n in first or n not in last else "center",
            "formatter": f"{{v|${size[n]}}}\n{{b}}", "color": BLUE if n == "Net profit" else MUTED, "fontSize": 13, "lineHeight": 17,
            "rich": {"v": {"fontSize": 26 if n == "Net profit" else 17, "fontWeight": 700, "lineHeight": 28 if n == "Net profit" else 20,
                           "color": BLUE if n == "Net profit" else INK}}}} for n in nodes],
        "links": [{"source": a, "target": b, "value": v} for a, b, v in flows],
    }],
}, width=800, height=500)
```

## Hours of daylight

**Pattern:** a span that changes through the year. **Look:** paper. **Features:** areas painted from dark to light over an ink plot, paper's grey ramp as an ordered scale, two measured days, a rich-text headline.

- The shape is the chart: a lens of paper cut out of the night. Ink, three greys and paper run in order from night through the three twilights to day, which is what a monochrome ramp is for. In June the ink disappears, because the sky never gets fully dark.
- The accent marks only the two days that the headline divides. Their lengths are written on them, so the ratio can be checked.
- Each light is painted over the darker one behind it, so neighbouring areas can't leave a seam.
- The data is computed from the sun's position, within a few minutes of an almanac. Change the latitude and the chart redraws itself, headline included.

```python
days = pd.date_range("2026-01-01", "2027-01-02")                   # past the last day drawn, so the edge is full
LATITUDE, LONGITUDE = np.radians(55.95), -3.19                         # Edinburgh
angle = 2 * np.pi * (days.day_of_year.to_numpy() - 81) / 365.25
tilt = np.arcsin(0.3978 * np.sin(angle + 0.0334 * np.sin(angle + 1.366)))             # the sun's declination
noon = 12 - LONGITUDE / 15 - (9.87 * np.sin(2 * angle) - 7.53 * np.cos(angle) - 1.5 * np.sin(angle)) / 60


def above(degrees):
    """The hours, GMT, between which the sun stands higher than *degrees*; all day when it never sinks below."""
    cosine = (np.sin(np.radians(degrees)) - np.sin(LATITUDE) * np.sin(tilt)) / (np.cos(LATITUDE) * np.cos(tilt))
    half = np.degrees(np.arccos(cosine.clip(-1, 1))) / 15
    return np.where(half > 11.99, 0, noon - half).clip(0, 24), np.where(half > 11.99, 24, noon + half).clip(0, 24)


PAPER, INK, MUTED, ACCENT = "#f3f1ec", "#22201c", "#6f6c64", "#e4572e"
lights = [above(degrees) for degrees in (-18, -12, -6, -0.833)]        # three twilights, then the sun itself
sunrise, sunset = lights[-1]
length = sunset - sunrise
longest, shortest = int(length.argmax()), int(length.argmin())
clock = lambda h: f"{int(h)}h {int(h % 1 * 60):02d}m"
hidden = {"show": False}
Chart({
    "title": {"text": f"{{n|{length[longest] / length[shortest]:.1f}×}}\n{{c|as much daylight at midsummer as at midwinter in Edinburgh}}",
              "left": 32, "top": 24, "textStyle": {"rich": {
                  "n": {"fontSize": 64, "fontWeight": 700, "color": INK},
                  "c": {"fontSize": 18, "color": MUTED, "padding": [4, 0, 0, 0]}}}},
    "grid": {"left": 64, "right": 0, "top": 148, "bottom": 72, "outerBoundsMode": "none",
             "show": True, "backgroundColor": INK, "borderWidth": 0},
    "xAxis": {"type": "time", "max": "2026-12-31", "axisLine": hidden, "axisLabel": {"formatter": "{MMM}", "align": "left", "fontSize": 13, "showMaxLabel": False}},
    "yAxis": {"min": 0, "max": 24, "interval": 6, "splitLine": hidden,
              "axisLabel": {"formatter": JS("v => ({0: 'midnight', 6: '6 am', 12: 'noon', 18: '6 pm', 24: ''})[v]")}},
    "series": [
        *[{"type": "line", "stack": shade, "symbol": "none", "silent": True, "lineStyle": {"width": 0},
           "areaStyle": {"color": fill, "opacity": 1}, "data": list(zip(days, hours.round(3)))}
          for shade, (low, high) in zip(palette([INK, PAPER], 5)[1:], lights)
          for fill, hours in (("transparent", low), (shade, high - low))],      # each light painted over the darker one
        {"type": "line", "data": [], "silent": True, "z": 9, "markLine": {
            "symbol": ["circle", "circle"], "symbolSize": 7, "lineStyle": {"color": ACCENT, "type": "solid", "width": 2},
            "label": hidden, "data": [[{"coord": [days[i], sunrise[i]]}, {"coord": [days[i], sunset[i]]}] for i in (longest, shortest)]},
         "markPoint": {"symbolSize": 0.1, "label": {"formatter": "{b}", "color": ACCENT, "fontSize": 22, "fontWeight": 700},
                       "data": [{"name": clock(length[i]), "coord": [days[i], 12], "label": {"position": side}}
                                for i, side in ((longest, "right"), (shortest, "left"))]}},
    ],
    "graphic": [source("SUNRISE TO SUNSET, GMT ALL YEAR · THE GREYS ARE CIVIL, NAUTICAL AND ASTRONOMICAL TWILIGHT", MUTED, "Oswald") | {"left": 32}],
}, theme="paper", width=760, height=640)
```

## Seats in parliament

**Pattern:** parts of a whole against a threshold. **Look:** editorial. **Features:** a scatter with one dot per seat, positions computed in Python, the threshold in the hollow.

- One dot per seat is countable and reads as a chamber; a pie slice of the same size is only an angle.
- Parties sit in their political order, so coalitions are neighbours. Seats are handed out by angle, which makes each party a wedge across all the rings.
- The two units must be the same length in pixels or the arc squashes: the grid's height is its width times the ratio of the two axis ranges.
- The number to beat sits in the hollow. Each label leads with its seats, in ink: the paler party colours can't carry text.

```python
seats = {"Green": 21, "Labour": 98, "Liberal": 42, "Centre": 18, "Conservative": 91, "Reform": 30}
colors = dict(zip(seats, ["#5b8c6e", "#c8553d", "#e0a458", "#9a9a9a", "#1f4e79", "#6c9bc4"]))
TOTAL = sum(seats.values())

# Seats in half rings, as many per ring as its length allows, then handed out from left to right
radii = np.linspace(0.46, 1, 9)
per_ring = np.floor(radii / radii.sum() * TOTAL).astype(int)
per_ring[-(TOTAL - per_ring.sum()):] += 1
chamber = sorted(((angle, r) for r, n in zip(radii, per_ring) for angle in np.linspace(np.pi, 0, n)),
                 key=lambda seat: -seat[0])
at = lambda angle, r: [round(r * np.cos(angle), 4), round(r * np.sin(angle), 4)]
ends = np.cumsum(list(seats.values()))
hidden, W = {"show": False}, 720
Chart({
    "title": {"text": "No party won a majority", "subtext": "One dot per seat, 300 in all"},
    "tooltip": {"formatter": "{a}"},
    "grid": {"left": 60, "right": 60, "top": 112, "height": (W - 120) * 1.2 / 2.4, "outerBoundsMode": "none"},   # square units
    "xAxis": {"show": False, "min": -1.2, "max": 1.2}, "yAxis": {"show": False, "min": 0, "max": 1.2},
    "series": [
        *[{"type": "scatter", "name": party, "color": colors[party], "symbolSize": 15, "itemStyle": {"opacity": 1},
           "data": [at(*seat) for seat in chamber[end - n:end]], "emphasis": {"focus": "series"}, "cursor": "default"}
          for (party, n), end in zip(seats.items(), ends)],
        {"type": "scatter", "silent": True, "symbolSize": 0.1, "itemStyle": {"opacity": 1}, "data": [
            {"value": at(angle, 1.08), "label": {
                "show": True, "formatter": f"{{n|{n}}}\n{party}", "color": "#555555", "fontSize": 13, "lineHeight": 17,
                "position": "top" if abs(np.cos(angle)) < 0.35 else "left" if angle > np.pi / 2 else "right",
                "rich": {"n": {"fontSize": 24, "fontWeight": 700, "color": "#121212", "lineHeight": 26}}}}
            for (party, n), end in zip(seats.items(), ends) for angle in [chamber[end - n // 2 - 1][0]]]},
    ],
    "graphic": [{"type": "text", "left": "center", "top": 350, "style": {
        "text": "{n|151}\n{c|seats to govern}", "align": "center", "rich": {
            "n": {"fontSize": 44, "fontWeight": 700, "fill": "#121212", "fontFamily": "'Source Serif 4'", "align": "center"},
            "c": {"fontSize": 13, "fill": "#666666", "fontFamily": "Libre Franklin", "align": "center", "padding": [4, 0, 0, 0]}}}},
        source("SOURCE: ILLUSTRATIVE DATA")],
}, theme="editorial", width=W, height=480)
```

## Route to chaos

**Pattern:** a structure made of very many points, with the measure that explains it. **Look:** academic. **Features:** 90,000 one-pixel points, two stacked panels on one x axis, an area filled only above zero.

- Every column holds a hundred late values of xₙ₊₁ = r·xₙ(1 − xₙ) for one growth rate. One line means the population settles, two that it alternates, and a smear that it never repeats.
- Points are one pixel at 30% opacity, so density becomes tone. Bigger or opaque points would fill the right half in solid black.
- Panel (b) is the test for what panel (a) suggests: a positive Lyapunov exponent is chaos. Only that part is filled, in the figure's one colour, and each dip below zero lines up with a white window above it.
- The plots share their left and right edges exactly (`outerBoundsMode: "none"`); otherwise label widths would shift one against the other.
- Use PNG here: 90,000 points make a huge SVG. Export with `pixel_ratio=4` for print.

```python
growth = np.linspace(2.8, 4, 900)
x, slopes = np.full(growth.size, 0.5), np.zeros(growth.size)
orbit = []
for step in range(700):
    x = growth * x * (1 - x)
    if step >= 600:                                                    # by now each orbit has settled
        orbit.append(np.column_stack([growth, x]).round(4))
    if step >= 100:
        slopes += np.log(np.abs(growth * (1 - 2 * x)) + 1e-12)
exponent = (slopes / 600).round(3)
INK, RED = "#000000", "#d55e00"
hidden = {"show": False}
axis = {"type": "value", "min": 2.8, "max": 4, "interval": 0.2}
Chart({
    "title": [{"text": "(a)", "left": 8, "top": 14}, {"text": "(b)", "left": 8, "top": 366}],
    "grid": [{"left": 72, "right": 24, "top": 24, "height": 330, "outerBoundsMode": "none"},
             {"left": 72, "right": 24, "top": 370, "height": 110, "outerBoundsMode": "none"}],
    "xAxis": [axis | {"axisLabel": hidden}, axis | {"gridIndex": 1, "name": "Growth rate r"}],
    "yAxis": [{"type": "value", "min": 0, "max": 1, "interval": 0.2, "name": "Population x"},
              {"type": "value", "gridIndex": 1, "min": -2, "max": 1, "interval": 1, "name": "Lyapunov λ"}],
    "series": [
        {"type": "scatter", "data": np.concatenate(orbit), "symbol": "rect", "symbolSize": 1, "silent": True,
         "itemStyle": {"color": INK, "opacity": 0.3},
         "markLine": {"symbol": "none", "silent": True, "lineStyle": {"color": RED, "type": "dashed", "width": 1},
                      "label": {"position": "insideStartTop", "rotate": 0, "color": RED, "fontSize": 13, "formatter": "{b}"},
                      "data": [{"xAxis": 3.5699, "name": "chaos begins"}]}},
        {"type": "line", "xAxisIndex": 1, "yAxisIndex": 1, "data": np.column_stack([growth, exponent]), "symbol": "none",
         "silent": True, "color": INK, "lineStyle": {"width": 1},
         "markLine": {"symbol": "none", "silent": True, "label": hidden, "data": [{"yAxis": 0}],
                      "lineStyle": {"color": INK, "type": "solid", "width": 0.8}}},
        {"type": "line", "xAxisIndex": 1, "yAxisIndex": 1, "data": np.column_stack([growth, exponent.clip(0)]),
         "symbol": "none", "silent": True, "lineStyle": {"width": 0}, "areaStyle": {"color": RED, "opacity": 0.8, "origin": 0}},
    ],
}, theme="academic", width=720, height=540)
```

*Figure 2. The logistic map. (a) Values visited after 600 steps, for each growth rate r. (b) Lyapunov exponent λ; orange marks λ > 0, where nearby starting points separate.*

## Tile map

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

## Dependency network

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
        "type": "graph", "layout": "force", "roam": True, "draggable": True, "zoom": 0.82, "top": 96, "bottom": 90, "left": 60, "right": 110,
        "categories": [{"name": g, "itemStyle": {"color": f, "borderColor": r, "borderWidth": 3}}
                       for g, f, r in zip(groups, fill, rim)],
        "data": [{"name": p, "value": d, "category": family.get(p, 3), "symbolSize": round(10 * np.sqrt(d + 1), 1),
                  "label": {"color": "#e5e7eb", "fontWeight": 600} if d >= 2 else {}} for p, d in sorted(dependents.items(), key=lambda pd_: -pd_[1])],
        "links": [{"source": k, "target": t} for k, v in needs.items() for t in v],
        "force": {"initLayout": "circular", "repulsion": 620, "gravity": 0.3, "edgeLength": [40, 110], "layoutAnimation": False},
        "label": {"show": True, "position": "right", "fontSize": 12, "color": "#8b93a3",
                  "textBorderColor": "#0e1117", "textBorderWidth": 3},
        "labelLayout": {"hideOverlap": True},
        "edgeSymbol": ["none", "arrow"], "edgeSymbolSize": 6,
        "lineStyle": {"color": "source", "opacity": 0.5, "curveness": 0.1},
        "emphasis": {"focus": "adjacency", "label": {"show": True}, "lineStyle": {"width": 2.5, "opacity": 1}},
    }],
}, theme="notecharts-dark", width=760, height=700)
```

## Income race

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

## Noise cloud in 3D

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
