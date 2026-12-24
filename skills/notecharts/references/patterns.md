# Patterns: show the point

Each pattern pairs the easy chart (shows the data) with the one that shows what it *means*: the gap, the change, the outlier, the hole. Patterns set **structure**: what's drawn, highlighted, labelled. Colours come from the look's roles, so every pattern works in any look, light or dark. The [rules](../SKILL.md#rules) hold in all of them; check the result against [before you show it](../SKILL.md#before-you-show-it).

## Setup

Every snippet assumes this block. To use another look, take its `LOOK` and roles from [looks.md](looks.md#reference-looks). The snippets leave out [the baseline](features.md#the-baseline) (toolbox, zoom, number formats) to keep the structure in view; add it when finishing a chart.

```python
import calendar
import numpy as np
import pandas as pd
from notecharts import Chart, JS, palette, bar, boxplot, line, pie, scatter

LOOK = {"width": 640, "height": 400, "theme": "light"}
ACCENT, ACCENT2 = "#4766e5", "#f0a02b"   # the point; a second highlight when the point is a contrast
GREY, DOWN = "#c5cad3", "#e8506b"        # context: everything that isn't the point; losses, shortfalls
INK, MUTED = "#1c2230", "#687083"        # reference lines; source lines and secondary text
MONTHS = list(calendar.month_abbr)[1:]
```

## Index

| The data, or what you want to say | Pattern |
|---|---|
| Two points in time, many items: who rose, who fell | [Show the movers](#show-the-movers) |
| Before and after, low and high, for a few items | [Show the span](#show-the-span) |
| Values against a target, budget or threshold | [Show the gap to a target](#show-the-gap-to-a-target) |
| Survey answers on a scale (disagree to agree) | [Show the balance](#show-the-balance) |
| Growth of things in different units | [Compare growth on one scale](#compare-growth-on-one-scale) |
| Two lines; the gap between them is the story | [Show the difference](#show-the-difference) |
| Several years of a seasonal series | [Show the seasons](#show-the-seasons) |
| Falls and recoveries (prices, uptime) | [Show the recovery](#show-the-recovery) |
| A series with missing periods | [Show what's missing](#show-whats-missing) |
| Forecasts, estimates, an incomplete latest period | [Show what's uncertain](#show-whats-uncertain) |
| Many lines, one matters | [Highlight one, grey the rest](#highlight-one-grey-the-rest) |
| Many lines, each matters | [Show each one on its own](#show-each-one-on-its-own) |
| A title: a finding for a reader, plain words in a notebook | [Say the point in the title](#say-the-point-in-the-title), [or name the data](#or-name-the-data) |
| Thousands of overlapping points | [Show the density](#show-the-density) |
| Distributions summarised as boxes or means | [Show the points behind the summary](#show-the-points-behind-the-summary) |
| Long category names | [Make labels easy to read](#make-labels-easy-to-read) |
| Values needed without hovering (exports, slides) | [Label what matters](#label-what-matters) |
| Series told apart by shades of one colour | [Don't rely on colour alone](#dont-rely-on-colour-alone) |
| Parts of a whole, more than five | [Rank the parts](#rank-the-parts) |

---

## Comparing

### Show the movers

**Two snapshots are a change, not two groups.** Grouped bars make readers match colours across clusters. A slope chart draws each change as one line: rises, falls, crossings at once.
**When:** same items at two times (or conditions); the change is the story.

```python
sales = {"Apples": (8, 45), "Oranges": (30, 35), "Bananas": (25, 20), "Grapes": (15, 30)}

# Not this: four colours to match across two clusters
bar(x=["2024", "2025"], y={name: list(values) for name, values in sales.items()}, **LOOK)
```

```python
# But this: one line per item, labelled at both ends, coloured by direction
Chart({
    "title": {"text": "Apples jumped from last to first"},
    "tooltip": {},
    "xAxis": {"type": "category", "data": ["2024", "2025"], "position": "top",
              "boundaryGap": False, "splitLine": {"show": True}},
    "yAxis": {"show": False, "scale": True},
    "grid": {"left": 130, "right": 130, "top": 100, "bottom": 30},
    "series": [{
        "type": "line", "name": name, "symbolSize": 10, "lineStyle": {"width": 3},
        "color": ACCENT if end > start else DOWN,
        "label": {"color": "inherit", "fontSize": 14},
        "labelLayout": {"moveOverlap": "shiftY"},
        "data": [{"value": start, "label": {"show": True, "position": "left", "formatter": "{a}  {c}"}},
                 {"value": end, "label": {"show": True, "position": "right", "formatter": "{c}  {a}"}}],
    } for name, (start, end) in sales.items()],
}, **LOOK)
```

- Colour by direction, or grey all but the item the point is about. One colour per item: only for 3–4 items.
- `moveOverlap` stops close ends colliding; `grid.left`/`right` make room for labels.
- Y-axis hidden: every value is written. `scale: True` fine, slopes compare positions.
- More than two times: a line chart, see [highlight one](#highlight-one-grey-the-rest).

### Show the span

**When the distance is the point, draw the distance.** Paired bars make readers estimate a difference of lengths. A dumbbell draws it, both ends labelled.
**When:** two values per item that bound something: before/after, min/max, two groups.

```python
scores = pd.DataFrame({"skill": ["Reading", "Writing", "Maths"],
                       "before": [72, 34, 21], "after": [91, 86, 69]})

# Not this: the gap is the story, but it isn't drawn
bar(scores, x="skill", y=["before", "after"], horizontal=True, **LOOK)
```

```python
# But this: the span as a bar, both ends marked and labelled
scores = scores.sort_values("after")      # category axes run bottom to top
ends = {"symbolSize": 16, "label": {"show": True, "formatter": "{@[0]}", "fontSize": 14}}
Chart({
    "title": {"text": "Writing improved the most, by 52 points"},
    "tooltip": {},
    "legend": {"data": ["Before", "After"]},
    "yAxis": {"type": "category", "data": scores["skill"]},
    "xAxis": {"type": "value", "max": 100, "splitLine": {"show": False}},
    "series": [
        {"type": "bar", "stack": "span", "data": scores["before"], "silent": True,
         "itemStyle": {"color": "transparent"}},
        {"type": "bar", "stack": "span", "data": scores["after"] - scores["before"], "silent": True,
         "barWidth": 14, "itemStyle": {"color": ACCENT, "opacity": 0.25}},
        {**ends, "type": "scatter", "name": "Before", "color": GREY, "label": {**ends["label"], "position": "left"},
         "data": list(zip(scores["before"], scores["skill"]))},
        {**ends, "type": "scatter", "name": "After", "color": ACCENT, "label": {**ends["label"], "position": "right"},
         "data": list(zip(scores["after"], scores["skill"]))},
    ],
}, **LOOK)
```

- Span = two stacked bars: invisible up to the low value, then the visible difference. `silent` keeps both out of hover.
- Sort by the value the point is about. Many items: drop labels, keep the axis.
- Ends that swap order (some items fall): colour the span by direction, as in [movers](#show-the-movers).

### Show the gap to a target

**Don't make readers measure against a line in their heads.** A target line shows whether each bar cleared it, not by how much. Draw shortfall and excess as their own segments, and write the difference.
**When:** values against a target, budget, quota, threshold or plan.

```python
teams = pd.DataFrame({"team": ["North", "South", "East", "West"], "actual": [38, 57, 43, 66]})
target = 50

# Not this: no target, so nobody can tell who made it
bar(teams, x="team", y="actual", **LOOK)
```

```python
# But this: grey up to the target, then the shortfall or excess in colour, labelled
gap = teams["actual"] - target
teams = teams.assign(base=teams["actual"].clip(upper=target), short=(-gap).where(gap < 0), over=gap.where(gap > 0))
segment = {"type": "bar", "stack": "target", "barWidth": "45%"}
difference = {"show": True, "position": "top", "fontSize": 14, "fontWeight": 600, "color": "inherit"}
Chart({
    "title": {"text": "Two of four teams beat the target"},
    "dataset": {"source": teams},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category"},
    "yAxis": {},
    "grid": {"right": 80},
    "series": [
        {**segment, "name": "Up to target", "encode": {"x": "team", "y": "base"}, "color": GREY,
         "markLine": {"symbol": "none", "silent": True, "data": [{"yAxis": target}],
                      "lineStyle": {"type": "dashed", "color": INK, "width": 1.5},
                      "label": {"position": "end", "formatter": "Target\n{c}", "fontSize": 13}}},
        {**segment, "name": "Short of target", "encode": {"x": "team", "y": "short"}, "color": DOWN,
         "itemStyle": {"opacity": 0.75}, "label": {**difference, "formatter": "−{@short}"}},
        {**segment, "name": "Over target", "encode": {"x": "team", "y": "over"}, "color": ACCENT,
         "label": {**difference, "formatter": "+{@over}"}},
    ],
}, **LOOK)
```

- One column per segment, picked by `encode`; `{@short}` in a label is that column's value. `where` leaves NaN where a segment doesn't apply, and NaN draws nothing, so each bar has one coloured segment at most.
- Name segments for what they are: the tooltip says "Up to target 50", never passes a clipped value off as the actual.
- Many items, or a target per item: use the [span](#show-the-span) (target to actual), coloured by direction.

### Show the balance

**Line opinions up around neutral.** In a 100% stacked bar every segment floats, so agreement can't be compared across questions. Diverging bars put negatives left of a centre line, positives right: each question's balance is its position.
**When:** answers on an ordered scale with a neutral middle (Likert, ratings, sentiment), across questions or groups.

```python
levels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
survey = pd.DataFrame({
    "question": ["Pay is fair", "I'd recommend us", "Tools are good", "Workload is fine", "I feel heard"],
    "Strongly disagree": [30, 5, 10, 25, 8], "Disagree": [25, 10, 25, 30, 12], "Neutral": [15, 15, 20, 15, 20],
    "Agree": [20, 40, 30, 20, 35], "Strongly agree": [10, 30, 15, 10, 25],
})

# Not this: every segment floats, so no two are comparable
bar(survey, x="question", y=levels, stack=True, horizontal=True, **LOOK)
```

```python
# But this: disagreement left of zero, agreement right, neutral split across the middle
net = survey["Agree"] + survey["Strongly agree"] - survey["Disagree"] - survey["Strongly disagree"]
survey = survey.assign(net=net).sort_values("net")
half = survey["Neutral"] / 2
colors = dict(zip(levels, palette("RdBu", 5))) | {"Neutral": GREY}
parts = [("Neutral", -half), ("Disagree", -survey["Disagree"]), ("Strongly disagree", -survey["Strongly disagree"]),
         ("Neutral", half), ("Agree", survey["Agree"]), ("Strongly agree", survey["Strongly agree"])]
percent = JS("v => Math.abs(v) + '%'")
Chart({
    "title": {"text": "Pay and workload draw the most disagreement"},
    "tooltip": {"valueFormatter": percent},
    "legend": {"data": levels},
    "yAxis": {"type": "category", "data": survey["question"]},
    "xAxis": {"type": "value", "axisLabel": {"formatter": percent}},
    "series": [{"type": "bar", "stack": "answers", "name": name, "data": values, "color": colors[name],
                "barWidth": "55%"} for name, values in parts]
              + [{"type": "line", "data": [], "markLine": {"symbol": "none", "silent": True, "label": {"show": False},
                  "lineStyle": {"color": INK, "type": "solid"}, "data": [{"xAxis": 0}]}}],
}, **LOOK)
```

- Negatives stack outward in series order: list levels from the middle out on each side.
- Neutral split in half keeps the centre meaningful. Or move neutral to its own bar; never all on one side.
- Sort by net agreement. Percentages unsigned: the side says which way.
- One tested diverging scale (`palette("RdBu", 5)`) plus a grey middle: both ends read equally strong.

### Compare growth on one scale

**Index, don't double the axis.** With two y-axes, slopes and crossings depend on arbitrary scaling. Divide each series by its first value: one honest scale, "users grew faster than revenue".
**When:** series in different units or sizes; the question is which grew faster.

```python
quarters = ["Q1 23", "Q2 23", "Q3 23", "Q4 23", "Q1 24", "Q2 24", "Q3 24", "Q4 24"]
revenue = [2.1, 2.3, 2.4, 2.8, 3.0, 3.1, 3.5, 3.9]     # $m
users = [40, 46, 55, 61, 70, 82, 90, 104]              # thousands

# Not this: revenue and users on two y-axes ("yAxisIndex": 1), so their crossing means nothing.
# But this: both as a share of where they started
def index(values):
    return [round(v / values[0] * 100) for v in values]

grew = {"show": True, "formatter": "{a} {c}", "fontWeight": 600, "color": "inherit"}
Chart({
    "title": {"text": "Users grew faster than revenue"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category", "data": quarters, "boundaryGap": False},
    "yAxis": {"name": "Index, Q1 23 = 100", "scale": True},
    "grid": {"right": 110},
    "series": [
        {"type": "line", "name": "Users", "data": index(users), "color": ACCENT, "endLabel": grew,
         "markLine": {"symbol": "none", "silent": True, "label": {"show": False}, "data": [{"yAxis": 100}],
                      "lineStyle": {"color": MUTED, "type": "solid"}}},
        {"type": "line", "name": "Revenue", "data": index(revenue), "color": ACCENT2, "endLabel": grew},
    ],
}, **LOOK)
```

- Say what 100 is (axis name or subtitle). The line at 100 = no change.
- Index to a period both series cover, typical, not a spike.
- Second axis *is* fine for bars plus a line in different units (volume and price) nobody will compare by height: colour each axis's labels like its series, `"alignTicks": True`.

---

## Change over time

### Show the difference

**If the point is the gap, shade the gap.** Two lines make readers subtract. Fill between them in the colour of whichever leads: size of the gap and the moment it flips, drawn.
**When:** two series on one scale whose difference is the story: income vs spending, exports vs imports.

```python
years = pd.date_range("2013", periods=12, freq="YS")
store = [62, 60, 59, 56, 52, 51, 50, 42, 40, 38, 36, 36]
online = [30, 33, 34, 36, 40, 42, 44, 50, 52, 54, 55, 57]

# Not this: two lines and a legend
line(x=years, y={"In store": store, "Online": online}, **LOOK)
```

```python
# But this: the gap filled in the colour of whichever line is ahead
def crossings(x, a, b):
    """x, a and b with the points where a and b cross added, so a fill can change colour exactly there."""
    rows = []
    for i in range(len(x)):
        rows.append((x[i], a[i], b[i]))
        if i + 1 < len(x) and (d0 := a[i] - b[i]) * (d1 := a[i + 1] - b[i + 1]) < 0:
            f = d0 / (d0 - d1)
            y = a[i] + f * (a[i + 1] - a[i])
            rows.append((x[i] + f * (x[i + 1] - x[i]), y, y))
    return [list(column) for column in zip(*rows)]

x, a, b = crossings(years, store, online)
points = lambda values: list(zip(x, values))
fill = {"type": "line", "stack": "gap", "symbol": "none", "lineStyle": {"width": 0}, "silent": True,
        "tooltip": {"show": False}}
label = {"show": True, "formatter": "{a}", "fontWeight": 600, "color": "inherit"}
Chart({
    "title": {"text": "Online sales passed stores in 2020"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "time"},
    "yAxis": {"name": "Share of sales (%)"},
    "grid": {"right": 90},
    "series": [
        {**fill, "data": points([min(p, q) for p, q in zip(a, b)])},
        {**fill, "data": points([max(p - q, 0) for p, q in zip(a, b)]), "areaStyle": {"color": DOWN, "opacity": 0.18}},
        {**fill, "data": points([max(q - p, 0) for p, q in zip(a, b)]), "areaStyle": {"color": ACCENT, "opacity": 0.18}},
        {"type": "line", "name": "In store", "data": points(a), "color": DOWN, "symbol": "none", "endLabel": label},
        {"type": "line", "name": "Online", "data": points(b), "color": ACCENT, "symbol": "none", "endLabel": label},
    ],
}, **LOOK)
```

- Fill = three stacked series: invisible base at the lower line, gap where A leads, gap where B leads. One gap is zero at any x.
- Without crossing points the colour switches at the nearest data point, not the real crossing. Needs numeric or date x (time or value axis).
- Only the gap matters: plot the difference as one series around a zero line.

### Show the seasons

**Fold the calendar.** A long seasonal series repeats one wave; the change between years hides in the repetition. Put every year on one Jan–Dec axis: shifts in timing or size jump out.
**When:** several years of a yearly cycle (sales, energy, pollen); the question is how this year differs.

```python
months = pd.date_range("2021-01", "2025-12", freq="MS")
peak = 7.5 - 0.6 * (months.year - 2021)                 # the peak arrives earlier each year
pollen = pd.Series(20 + 80 * np.exp(-((months.month - peak) ** 2) / 3), index=months).round()

# Not this: five waves in a row
line(x=pollen.index, y=pollen.values, **LOOK)
```

```python
# But this: one line per year on a shared calendar, first and latest in colour, named at their peaks
by_year = pd.DataFrame({year: values.to_numpy() for year, values in pollen.groupby(pollen.index.year)})
highlight = {by_year.columns[0]: ACCENT, by_year.columns[-1]: ACCENT2}
peak_label = {"symbol": "circle", "symbolSize": 0, "data": [{"type": "max"}],
              "label": {"formatter": "{a}", "position": "top", "fontSize": 14, "fontWeight": 600, "color": "inherit"}}
Chart({
    "title": {"text": "The pollen peak moved from July to May"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category", "data": MONTHS, "boundaryGap": False},
    "yAxis": {"name": "Pollen index"},
    "series": [{
        "type": "line", "name": str(year), "data": by_year[year], "symbol": "none",
        "color": highlight.get(year, GREY), "z": 3 if year in highlight else 2,
        "lineStyle": {"width": 3 if year in highlight else 1.5},
        "emphasis": {"focus": "series"},
        **({"markPoint": peak_label} if year in highlight else {}),
    } for year in by_year.columns],
}, **LOOK)
```

- Grey years = normal range; colour only the years the point is about. Hover still lights any line (`emphasis.focus`).
- Label highlighted lines where they say something (peak: `markPoint` `"type": "max"`). Line ends work unless all lines end together.
- Weekly or daily data: week or day of year on a value axis.

### Show the recovery

**Measure the falls.** A line shows dips, not how deep or long. Shade each fall below the previous high, label its length: the cost of each dip, not only that it happened.
**When:** prices, portfolio values, uptime; drops from a previous high matter.

```python
days = pd.date_range("2025-01-01", periods=120, freq="D")
shape = np.interp(np.arange(120), [0, 30, 42, 52, 80, 88, 96, 119], [100, 122, 108, 123, 140, 131, 141, 152])
price = pd.Series(shape + np.random.default_rng(1).normal(0, 1, 120), index=days).round(1)

# Not this: the dips are visible, their cost isn't
line(x=price.index, y=price.values, **LOOK)
```

```python
# But this: each fall shaded up to the previous high, labelled with its length
def drawdowns(series, min_depth=0.05):
    """(start, end, high) of every fall of at least min_depth below a previous high that later recovered."""
    found, high = [], 0
    for i in range(1, len(series)):
        if series.iloc[i] >= series.iloc[high]:
            if 1 - series.iloc[high:i].min() / series.iloc[high] >= min_depth:
                found.append((series.index[high], series.index[i], series.iloc[high]))
            high = i
    return found

falls = drawdowns(price)
below = pd.Series(0.0, index=price.index)
for start, end, high in falls:
    below[start:end] = (high - price[start:end]).clip(lower=0)      # date slices include the end

Chart({
    "title": {"text": "Both dips were won back within a month"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "time", "axisLabel": {"hideOverlap": True}},
    "yAxis": {"min": price.min() // 10 * 10},           # stacked series make ECharts reach for zero
    "series": [
        {"type": "line", "name": "Price", "stack": "fall", "data": list(zip(days, price)),
         "symbol": "none", "color": ACCENT, "lineStyle": {"width": 2.5}},
        {"type": "line", "name": "Below previous high", "stack": "fall", "data": list(zip(days, below)),
         "symbol": "none", "lineStyle": {"width": 0}, "areaStyle": {"color": DOWN, "opacity": 0.3},
         "markLine": {"symbol": "none", "silent": True, "lineStyle": {"type": "dashed", "color": DOWN},
                      "label": {"formatter": "{b}", "position": "insideMiddleTop", "color": DOWN,
                                "fontSize": 14, "fontWeight": 600},
                      "data": [[{"name": f"{(end - start).days} days", "coord": [start, high]},
                                {"coord": [end, high]}] for start, end, high in falls]}},
    ],
}, **LOOK)
```

- Shading = distance below the high, stacked on the price: fills exactly between line and old high.
- `min_depth` skips noise. Unrecovered falls aren't returned; label one "ongoing" if it matters.

### Show what's missing

**A gap is information.** Drawing through missing years invents values; dropping them puts 2016 next to 2021. Keep every period on the axis so the hole shows.
**When:** surveys not run, sensors offline, data not collected.

```python
sales = pd.Series([34, 21, 42, 58, 37, 66], index=[2014, 2015, 2016, 2021, 2022, 2023])

# Not this: missing years vanish; the line runs on as if 2021 followed 2016
line(x=sales.index.astype(str), y=sales.values, **LOOK)
```

```python
# But this: every year on the axis, the gap left open, a faint dashed bridge, missing years in italics
years = range(2014, 2024)
full = sales.reindex(years)                                      # missing years become NaN, drawn as gaps
near_gap = full.isna() | full.shift(1).isna() | full.shift(-1).isna()
bridge = full.interpolate(limit_area="inside").where(near_gap)   # only spans the gaps
Chart({
    "title": {"text": "Sales by year, 2014–2023"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category", "boundaryGap": False,
              "data": [{"value": str(y), "textStyle": {"color": MUTED, "fontStyle": "italic"}} if pd.isna(full[y])
                       else str(y) for y in years]},
    "yAxis": {},
    "series": [
        {"type": "line", "name": "Sales", "data": full, "color": ACCENT, "showSymbol": True, "symbolSize": 9},
        {"type": "line", "data": bridge, "color": ACCENT, "symbol": "none", "silent": True,
         "tooltip": {"show": False}, "lineStyle": {"type": "dashed", "opacity": 0.45}},
    ],
}, **LOOK)
```

- NaN = gap by default (`connectNulls` off): the honest minimum. Drop `bridge` for a plain break.
- Bridge only with the missing years' labels marked; alone it suggests data that doesn't exist.
- A lone value between gaps shows only as a point: keep `showSymbol` on for sparse series.

### Show what's uncertain

**Draw estimates as estimates.** A forecast in the same solid line reads as fact. Dash it, shade its range, mark where data ends.
**When:** forecasts, projections, model fits, intervals; an incomplete latest period.

```python
months = pd.date_range("2024-01", periods=30, freq="MS")
actual = pd.Series(100 + 3 * np.arange(24) + 6 * np.sin(np.arange(24) / 2), index=months[:24]).round(1)
ahead = months[23:]                                  # starts at the last actual, so the lines join
steps = np.arange(len(ahead))
forecast = actual.iloc[-1] + 3 * steps
spread = 4 * np.sqrt(steps)                          # the 80% interval widens with distance

# Not this: one solid line, half of it guessed
line(x=months, y=list(actual) + list(forecast[1:]), **LOOK)
```

```python
# But this: actuals solid, forecast dashed, its interval shaded, the forecast period marked
points = lambda x, y: list(zip(x, y))
band = {"type": "line", "stack": "interval", "symbol": "none", "lineStyle": {"width": 0}, "silent": True,
        "tooltip": {"show": False}}
Chart({
    "title": {"text": "Monthly sales and forecast"},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "time"},
    "yAxis": {"scale": True},
    "series": [
        {"type": "line", "name": "Actual", "data": points(actual.index, actual), "symbol": "none", "color": ACCENT,
         "markArea": {"silent": True, "itemStyle": {"color": GREY, "opacity": 0.15},
                      "label": {"formatter": "Forecast", "position": "insideTop"},
                      "data": [[{"xAxis": ahead[0]}, {"xAxis": ahead[-1]}]]}},
        {"type": "line", "name": "Forecast", "data": points(ahead, forecast), "symbol": "none", "color": ACCENT,
         "lineStyle": {"type": "dashed"}},
        {**band, "data": points(ahead, forecast - spread)},
        {**band, "data": points(ahead, 2 * spread), "areaStyle": {"color": ACCENT, "opacity": 0.15}},
    ],
}, **LOOK)
```

- Band = two stacked series: invisible lower bound, then interval width. Hide both from the tooltip, or it shows the width as a value.
- Say what the band is (80% interval, ±1 SE) in subtitle or label. Error bars too: SD, SE or CI?
- **Incomplete latest period** (month to date): never let it pull the line down. Drop it, or a separate hollow point (`"symbol": "emptyCircle"`) labelled "to date".

---

## Focus

### Highlight one, grey the rest

**Contrast works only when rare.** Eight coloured lines and a legend = a matching game. Others grey for context; the one that matters gets colour, weight, and a label at its end.
**When:** many series, the point is about one or two; also one bar, point or slice among many.

```python
rng = np.random.default_rng(3)
epochs = np.arange(41)
loss = pd.DataFrame(index=epochs)                       # validation loss, one column per run
for rate in ["1e-5", "3e-5", "1e-4", "3e-4", "1e-3", "3e-3", "1e-2", "3e-2"]:
    size = np.log10(float(rate))
    floor, speed = 0.35 + 0.12 * (size + 3) ** 2, 0.02 * 10 ** (0.4 * (size + 5))
    loss[rate] = floor + (2.3 - floor) * np.exp(-speed * epochs) + rng.normal(0, 0.008 * (size + 6), 41)
loss = loss.round(3)

# Not this: eight colours and a legend to decode
line(x=epochs, y={name: loss[name] for name in loss}, **LOOK)
```

```python
# But this: the best run in colour and labelled; the rest grey, still there for comparison
best = loss.iloc[-1].idxmin()
Chart({
    "title": {"text": "Validation loss by learning rate"},
    "tooltip": {"trigger": "axis", "order": "valueAsc"},
    "xAxis": {"type": "category", "data": epochs, "boundaryGap": False, "axisLabel": {"interval": 9},
              "name": "Epoch", "nameLocation": "middle", "nameGap": 32},
    "yAxis": {"min": 0},
    "grid": {"right": 80},
    "series": [{
        "type": "line", "name": name, "data": loss[name], "symbol": "none",
        "color": ACCENT if name == best else GREY, "z": 3 if name == best else 2,
        "lineStyle": {"width": 3 if name == best else 1.5},
        "endLabel": {"show": name == best, "formatter": "{a}", "fontWeight": 600, "color": "inherit"},
        "emphasis": {"focus": "series"},
    } for name in loss],
}, **LOOK)
```

- Focus on top (`z`), thicker, the one saturated colour. The code picks it, so a rerun highlights the new best run and the plain title stays true. For a reader, name it in the [title](#say-the-point-in-the-title).
- `emphasis.focus: "series"`: hover brings any grey line forward, nothing lost.
- **Up to ~5 series that all matter:** colour them all and still [name them on the chart](../SKILL.md#rules): `"endLabel": {"show": True, "formatter": "{a}"}` on each, `"labelLayout": {"moveOverlap": "shiftY"}`, room in `grid.right`.
- Bars: series colour `GREY`, focus item `{"value": v, "itemStyle": {"color": ACCENT}}`.

### Show each one on its own

**Every line matters → each gets a panel.** Small multiples trade one tangle for several clean charts on one scale. The others drawn faintly in each panel keep the comparison.
**When:** roughly 5–20 series whose shapes all matter. For plain panels without the faint others, `facet=` on `line`, `bar` or `scatter` draws one per value of a column, on shared axes: `line(df, x="date", y="sales", facet="region")`.

```python
# Not this: the same eight lines, all in colour (see above). But this:
order = loss.iloc[-1].sort_values().index                        # panels sorted by final loss, best first
cells = {name: [i % 4, i // 4] for i, name in enumerate(order)}  # [column, row] of each panel
Chart({
    "matrix": {"x": {"show": False, "data": [0, 1, 2, 3]}, "y": {"show": False, "data": [0, 1]},
               "body": {"itemStyle": {"borderWidth": 0}}, "backgroundStyle": {"borderWidth": 0},
               "left": 30, "right": 20, "top": 10, "bottom": 20},
    "title": [{"text": f"lr = {name}", "coordinateSystem": "matrix", "coord": cell, "left": 16, "top": 8,
               "textStyle": {"fontSize": 14}} for name, cell in cells.items()],
    "grid": [{"coordinateSystem": "matrix", "coord": cell, "top": 44, "bottom": 30, "left": 16, "right": 16,
              "outerBoundsMode": "none"} for cell in cells.values()],      # identical plots, labels outside
    "xAxis": [{"gridIndex": i, "type": "category", "data": epochs, "boundaryGap": False,
               "axisLabel": {"show": row == 1, "interval": 19}} for i, (col, row) in enumerate(cells.values())],
    "yAxis": [{"gridIndex": i, "min": 0, "max": 2.4, "interval": 0.8, "axisLabel": {"show": col == 0}}
              for i, (col, row) in enumerate(cells.values())],
    "series": [{"type": "line", "xAxisIndex": i, "yAxisIndex": i, "data": loss[other], "symbol": "none",
                "silent": other != name, "z": 3 if other == name else 2, "color": ACCENT if other == name else GREY,
                "lineStyle": {"width": 2.5 if other == name else 1, "opacity": 1 if other == name else 0.5}}
               for i, name in enumerate(order) for other in order],
    "tooltip": {}, "axisPointer": {"link": [{"xAxisIndex": "all"}]},   # one crosshair across the panels
}, **(LOOK | {"width": 900, "height": 460}))
```

- `matrix` (ECharts 6) lays out the panels: a grid and a title per cell, placed by `"coordinateSystem": "matrix"` and a `coord`. A `grid` list with percentage positions still works for irregular layouts.
- **Same scale in every panel**, or heights don't compare. Scales must differ: say so in the subtitle.
- Order deliberately (latest value, change, size) and say how. Alphabetical = fallback.
- Axis labels on the outer edge only.
- Values at the same date compared across series: one chart beats many panels.

### Say the point in the title

**Title = first thing read, so make it the takeaway.** "Subscribers by plan" names the data; "Annual plans overtook monthly plans in July" says what to see, and key words coloured like their lines say where.
**When:** a finished chart that makes one point for someone else: a story, a report, a slide. **Not while working:** a notebook chart gets a [plain title](#or-name-the-data).

```python
monthly = [52, 51, 50, 48, 47, 45, 43, 42, 40, 39, 37, 36]
annual = [20, 24, 28, 33, 37, 41, 46, 50, 53, 57, 60, 64]

# Not this, for a reader: a title that leaves the point to them, and a legend to decode
line(x=MONTHS, y={"Monthly": monthly, "Annual": annual}, title="Subscribers by plan", **LOOK)
```

```python
# But this: the takeaway as the title, key words in the series colours, the measure and source below
ends = {"show": True, "formatter": "{a}", "fontWeight": 600, "color": "inherit"}
Chart({
    "title": [
        {"text": "{a|Annual} plans overtook {m|monthly} plans in July",
         "subtext": "Active subscribers, thousands",
         "textStyle": {"rich": {"a": {"color": ACCENT}, "m": {"color": ACCENT2}}}},
        {"text": "Source: billing records", "top": "bottom",      # the look's left edge, at the bottom
         "textStyle": {"fontSize": 12, "fontWeight": "normal", "color": MUTED}},
    ],
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category", "data": MONTHS, "boundaryGap": False},
    "yAxis": {},
    "grid": {"right": 90, "top": 100},
    "series": [
        {"type": "line", "name": "Annual", "data": annual, "color": ACCENT, "symbol": "none", "endLabel": ends},
        {"type": "line", "name": "Monthly", "data": monthly, "color": ACCENT2, "symbol": "none", "endLabel": ends},
    ],
}, **LOOK)
```

- Title: short statement, sentence case, one line. Never a question.
- Check the claim against the chart: it must describe what's literally drawn ("91% never used it" over bars of 9% = rewrite).
- **Subtitle: usually none.** Add one only when it says something important the chart can't: the measure behind a finding title, what 100 means on an index, what a band is, a scale that differs. One short line. Never the axis names again, the legend in words, or instructions ("hover for details").
- Source and caveats: small, grey, bottom.

#### Or name the data

**A plain title says what is plotted, in a few exact words:** "Validation loss by learning rate", "Confusion matrix, test set", "Residuals against fitted values", "Checkout API latency", "Commits in 2025".
**When:** the point isn't fixed or isn't the title's to make:

- **Notebook work:** loss curves, metrics, distributions, correlations, model checks. The cell gets rerun on new data, and a finding typed into its title is then wrong without anyone noticing.
- **Dashboards and live data:** the trend changes tomorrow.
- **Charts the reader explores,** and figures whose caption carries the point.

Add what tells this run from the last one (model, split, dates) when there will be several. Plain, not vague: "Data overview" and "Chart 1" are not titles. The chart still highlights and labels its point; only the title stays neutral. The patterns on this page use both kinds.

---

## Distributions

### Show the density

**When points pile up, count them.** Past a few thousand, a scatter is a blob where 10 and 1,000 points look alike. Bin into hexagons, colour by count: the dense cores appear.
**When:** thousands of points in two numeric dimensions.

```python
rng = np.random.default_rng(7)
x = np.concatenate([rng.normal(3, 1.1, 2500), rng.normal(7, 1, 2000), rng.uniform(0, 10, 300)])
y = np.concatenate([rng.normal(4, 1, 2500), rng.normal(6, 0.9, 2000), rng.uniform(1, 9, 300)])

# Not this: 4,800 overlapping dots
scatter(x=x, y=y, **LOOK)
```

```python
# But this: hexagonal bins, coloured by how many points fall in each
def hexbin(x, y, size):
    """[x, y, count] for each pointy-top hexagon of radius `size` (data units) that holds points."""
    w, h = np.sqrt(3) * size, 3 * size                      # a hex grid is two offset rectangular grids
    a = np.column_stack([np.round(x / w) * w, np.round(y / h) * h])
    b = np.column_stack([(np.floor(x / w) + 0.5) * w, (np.floor(y / h) + 0.5) * h])
    nearer_b = np.hypot(x - b[:, 0], y - b[:, 1]) < np.hypot(x - a[:, 0], y - a[:, 1])
    centres, counts = np.unique(np.where(nearer_b[:, None], b, a).round(6), axis=0, return_counts=True)
    return np.column_stack([centres, counts]).tolist()

size = 0.35
cells = hexbin(x, y, size)
hexagon = JS(f"""(params, api) => {{
    const [x, y] = [api.value(0), api.value(1)];
    const points = [30, 90, 150, 210, 270, 330].map(d => api.coord(
        [x + {size} * Math.cos(d * Math.PI / 180), y + {size} * Math.sin(d * Math.PI / 180)]));
    return {{type: 'polygon', shape: {{points}}, style: {{fill: api.visual('color')}}}};
}}""")
Chart({
    "title": {"text": "Density of 4,800 points"},
    "tooltip": {"formatter": JS("p => p.value[2] + ' points'")},
    "xAxis": {"type": "value", "min": 0, "max": 10},
    "yAxis": {"type": "value", "min": 0, "max": 10},
    "grid": {"left": 70, "right": 50, "top": 84, "bottom": 90},          # a square plot area
    "visualMap": {"dimension": 2, "min": 1, "max": max(c[2] for c in cells), "inRange": {"color": palette("Plasma", 7)}},
    "series": [{"type": "custom", "renderItem": hexagon, "data": cells, "encode": {"x": 0, "y": 1}, "clip": True}],
}, **(LOOK | {"width": 560, "height": 614}))
```

- Hexagons in data units tile exactly; they look regular when both axes span similar ranges on a square plot. Otherwise rescale one variable.
- `size` for ~20–40 hexagons across. Try two sizes: bins create or hide structure.
- Hundreds to a few thousand points: small transparent dots may do (`"symbolSize": 4, "itemStyle": {"opacity": 0.3}`).

### Show the points behind the summary

**A box hides n and shape.** Two clusters or twelve points can draw the same box as two hundred normal ones. Points on top, n under each label.
**When:** box plots or bar-of-means (never a bar with an error whisker alone), especially small or uneven groups.

```python
rng = np.random.default_rng(2)
waits = pd.DataFrame({
    "clinic": ["North"] * 200 + ["South"] * 200 + ["East"] * 12,
    "minutes": np.concatenate([rng.normal(30, 5, 200), rng.normal(22, 3, 100), rng.normal(38, 3, 100),
                               rng.normal(31, 6, 12)]).round(1),
})

# Not this: three similar boxes; one hides two groups, another hides that it has 12 points
boxplot(waits, x="clinic", y="minutes", **LOOK)
```

```python
# But this: the same boxes, every point jittered on top, and n in each label
size = waits.groupby("clinic")["clinic"].transform("size")
waits["clinic"] = waits["clinic"] + "\nn = " + size.astype(str)
options = boxplot(waits, x="clinic", y="minutes", title="Waiting time by clinic, minutes").options
options["xAxis"]["jitter"] = 50
options["series"][0] |= {"colorBy": "series", "color": INK}          # one colour: the groups are labelled
options["series"].append({"type": "scatter", "data": waits[["clinic", "minutes"]].values.tolist(),
                          "symbolSize": 5, "color": ACCENT, "itemStyle": {"opacity": 0.35}, "z": 1})
Chart(options, **LOOK)
```

- Template computes quartiles; extend its `.options` with the points as one more series.
- `jitter` on a category axis (ECharts 6) spreads points sideways in pixels, never along the value axis.
- Thousands per group: points become noise; a histogram per group, still with n.

---

## Reading

### Make labels easy to read

**Nobody reads at 45°.** Rotated labels get skipped; a sideways axis title is read last. Names along the bottom wrap by themselves; when they still slant, flip the chart or shorten them. Put the axis title where reading starts, keep all text horizontal.
**When:** category labels longer than a word or two; any vertical axis title.

```python
revenue = pd.DataFrame({"region": ["Northern region", "Southern region", "Eastern region", "Western region",
                                   "Central region"], "revenue": [62, 50, 45, 37, 30]})

# Not this: "axisLabel": {"rotate": 45}, and the y-axis name turned sideways ("nameLocation": "middle").
# But this: labels wrapped onto two lines, the axis title horizontal above the axis
Chart({
    "title": {"text": "The north earns twice as much as the centre"},
    "dataset": {"source": revenue},
    "xAxis": {"type": "category"},
    "yAxis": {"name": "Revenue ($M)", "nameTextStyle": {"align": "left", "padding": [0, 0, 6, -30]}},
    "series": [{"type": "bar", "encode": {"x": "region", "y": "revenue"}, "color": ACCENT, "barCategoryGap": "40%"}],
}, **LOOK)
```

- `"axisLabel": {"width": 80, "overflow": "truncate"}` adds an ellipsis, for long *and* unimportant labels.
- **> ~6 categories or labels > 3 words:** horizontal bars, `bar(..., horizontal=True)` (raw: `"yAxis": {"type": "category", "inverse": True}`, first item on top). Keep time and ordinal categories on x.
- Shorten before wrapping: "North", not "Northern region", when context says "region".

### Label what matters

**Hover doesn't survive export.** Tooltips vanish in PNGs, slides, print, and nobody hovers every point. Write key values on the chart, compactly; tooltip for detail.
**When:** charts exported, presented or skimmed; up to ~a dozen values worth reading exactly.

```python
orders = pd.DataFrame({"month": MONTHS[:6], "orders": [38200, 45100, 43400, 54000, 58300, 66100]})

# Not this: the values exist only on hover
line(orders, x="month", y="orders", **LOOK)
```

```python
# But this: every value written on its point as 38.2k; the tooltip adds the exact figure
compact = "new Intl.NumberFormat('en', {notation: 'compact', maximumFractionDigits: 1}).format"
Chart({
    "title": {"text": "Orders by month"},
    "tooltip": {"trigger": "axis", "valueFormatter": JS("v => v.toLocaleString('en') + ' orders'")},
    "xAxis": {"type": "category", "data": orders["month"]},
    "yAxis": {"axisLabel": {"formatter": JS(f"v => {compact}(v).toLowerCase()")}},
    "series": [{"type": "line", "name": "Orders", "data": orders["orders"], "color": ACCENT, "symbolSize": 9,
                "label": {"show": True, "position": "top", "fontSize": 13, "fontWeight": 600,
                          "formatter": JS(f"p => {compact}(p.value).toLowerCase()")}}],
}, **LOOK)
```

- Numbers for people: `38.2k`, `1.4m`, `27%`; unit where the eye lands (axis name, tooltip, label).
- Many points: label only the point's subject (last value, peak, outlier) via per-item `{"value": v, "label": {"show": True}}`.
- Every value labelled → value axis redundant: `"yAxis": {"show": False}`.

### Don't rely on colour alone

**~1 in 12 men confuse some colours; every printer can go grey.** Two shades of one hue go first. Add a second cue: pattern, shape, or direct label.
**When:** series told apart only by similar colours; charts that may be printed, projected, or read with colour-vision deficiency.

```python
visitors = pd.DataFrame({"site": ["A", "B", "C", "D"], "new": [35, 40, 78, 52]})
visitors["returning"] = 100 - visitors["new"]

# Not this: two blues that merge in greyscale and for many readers
bar(visitors, x="site", y=["new", "returning"], stack=True, horizontal=True, palette=["#1f4e8c", "#3a78c9"], **LOOK)
```

```python
# But this: the second series hatched over a pale fill: differs in pattern and lightness, not just hue
Chart({
    "title": {"text": "New and returning visitors by site"},
    "tooltip": {"trigger": "axis", "valueFormatter": JS("v => v + '%'")},
    "legend": {"data": ["New", "Returning"]},
    "yAxis": {"type": "category", "data": visitors["site"], "inverse": True},
    "xAxis": {"type": "value", "max": 100, "axisLabel": {"formatter": "{value}%"}},
    "series": [
        {"type": "bar", "name": "New", "stack": "visitors", "data": visitors["new"], "color": ACCENT, "barWidth": "55%"},
        {"type": "bar", "name": "Returning", "stack": "visitors", "data": visitors["returning"],
         "itemStyle": {"color": palette(ACCENT, 1, lighten=0.8, saturate=-0.5)[0],
                       "decal": {"symbol": "rect", "symbolSize": 1, "color": ACCENT,
                                 "dashArrayX": [1, 0], "dashArrayY": [2, 5], "rotation": -0.785}}},
    ],
}, **LOOK)
```

- `itemStyle.decal` draws the pattern; the legend shows it too.
- **One switch for all series:** `"aria": {"enabled": True, "decal": {"show": True}}`: automatic patterns plus a screen-reader description.
- Lines: vary `symbol` or label ends. Scatter: a symbol per group.
- `palette("Safe", n)` is built for colour-vision deficiency.

### Rank the parts

**Lengths beat angles.** Past ~5 parts, a pie is colour-matching with slices too alike to rank. Sorted bars rank at a glance; the tail folds into "Other".
**When:** part-to-whole with more than five parts, or parts of similar size.

```python
sources = pd.Series({"Search": 412, "Direct": 188, "Social": 96, "Email": 64, "Partners": 41,
                     "Ads": 22, "Podcasts": 15, "Print": 9, "Events": 6})

# Not this: nine slices to compare by angle
pie(values=sources.to_dict(), **LOOK)
```

```python
# But this: the top five as sorted bars with their shares, the rest folded into a grey "Other"
top = sources.sort_values(ascending=False)
top = pd.concat([top[:5], pd.Series({"Other": top[5:].sum()})])
share = (top / top.sum() * 100).round(1)
Chart({
    "title": {"text": "Visits by source"},
    "tooltip": {"valueFormatter": JS("v => v + '% of visits'")},
    "yAxis": {"type": "category", "data": share.index, "inverse": True, "axisLabel": {"fontSize": 13}},
    "xAxis": {"type": "value", "show": False},
    "grid": {"left": 90, "right": 70},
    "series": [{"type": "bar", "color": ACCENT, "barCategoryGap": "35%",
                "label": {"show": True, "position": "right", "formatter": "{c}%", "fontSize": 13},
                "data": [{"value": v, "itemStyle": {"color": GREY}} if k == "Other" else v for k, v in share.items()]}],
}, **LOOK)
```

- "Other" last whatever its size, in grey: a remainder, not a competitor.
- **Pie OK for 2–5 parts** when the point is a simple fraction (~half, ~quarter): `pie()` labels each slice with its name and share, with no legend; for a pie built with `Chart`, set `"label": {"formatter": "{b} {d}%"}`.
- Several wholes (each year, region): one 100% stacked bar per whole, never several pies.
