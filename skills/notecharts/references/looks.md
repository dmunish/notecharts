# Looks: how the chart sounds

A pattern ([patterns.md](patterns.md)) decides what a chart says. A look decides how it says it: type, colour, finish and frame. A look is an ECharts theme, so it is applied with one argument (`theme="paper"`) and every pattern works in every look. The [rules](../SKILL.md#rules) hold in all of them: style never licenses a truncated bar or a rotated label.

notecharts ships five looks. Use them when they fit. When nothing fits (a brand, a reference image, a style none of them has), [design one](#design-a-look): the built-in looks are worked examples of that method, and their [reasons](#reference-looks) are written down so you can reuse them.

**Contents:** [choose a look](#choose-a-look) · [compose the chart](#compose-the-chart) · [what a look is made of](#what-a-look-is-made-of) · [design a look](#design-a-look) · [dark variants](#dark-variants) · [check it by looking](#check-it-by-looking) · [reference looks](#reference-looks) · [fonts](#fonts)

## Choose a look

Pick by where the chart ends up and how long its reader has. Use one look per deliverable: a report, deck or dashboard that switches looks reads as copy-paste.

| Look | `theme=` | Font | For | The reader |
|---|---|---|---|---|
| [Clean web](#clean-web) | `"notecharts"`, `"notecharts-dark"` | Google Sans | notebooks, apps, internal dashboards | explores, hovers, compares |
| [Editorial](#editorial) | `"editorial"` | Source Serif 4 / Libre Franklin | articles, reports, briefings | gets one takeaway in five seconds |
| [Academic](#academic) | `"academic"` | STIX Two Text | papers, theses, posters, print | reads closely, maybe in greyscale |
| [Paper](#paper) | `"paper"`, `"paper-dark"` | Oswald | slides, one-pagers, KPI cards | glances; one number or shape |
| [Studio](#studio) | `"studio"` | Bricolage Grotesque | social posts, landing pages, showpieces | is caught first, informed second |

No destination given? `"notecharts"` for exploring; for a chart to be shown, the look that suits the subject. Asked for "clean", "minimal" or "like a slide"? Use `"paper"`. "For the paper" or "publication-ready"? Use `"academic"`. "Make it pop" or "for Twitter"? Use `"studio"`. A dark notebook or app? Use the `-dark` variant. A brand, a reference image, or a style not in this table: design one.

## Compose the chart

A look changes how a chart is dressed, not what it is. Templates draw thin marks on a labelled grid with even margins, because that form is best for looking values up, and it reads as a dashboard in every theme. For a chart made to explain or to show, make these decisions before styling anything:

1. **Edit the data.** Draw it at the scale of the point: medians per half minute, not every ten-second sample; weeks, not days. Fold what is too small to see into a neighbour or "other", and say so in its name. Keep totals whole.
2. **Pick one thing to dominate.** Either a number three or four times larger than any other text, or one shape that fills half the frame. Everything else gets quieter, not just smaller.
3. **Write the values, then drop the axis.** Tag the one to three values the title is about. If nobody needs to read the others, hide the value axis and its gridlines; hover still has them. If someone does, keep the axis.
4. **Give the marks weight.** Filled layers instead of thin lines, one dot per unit instead of a pie, dozens of hairline bars instead of six slabs, ridges instead of a row of histograms.
5. **Use the whole frame.** Run areas to the edges (`"grid": {"left": 0, "right": 0, "outerBoundsMode": "none"}`), put the headline in the space the data leaves empty, and the name of a layer on the layer.
6. **Then finish**, with one colour idea: a ramp, a single accent, or a few hues on a surface that belongs with them. A gradient or a glow on a chart that skipped steps 1 to 5 is a dashboard with a glow.

| Instead of | Try | Recipe |
|---|---|---|
| several thin lines that add up | filled layers, two tagged values | [traffic in layers](recipes.md#traffic-in-layers) |
| a histogram per group | overlapping ridges | [fuel economy ridges](recipes.md#fuel-economy-ridges) |
| a year of daily values on a line | a circle, or a shape over the year | [Seattle](recipes.md#seattle-day-by-day), [daylight](recipes.md#hours-of-daylight) |
| a pie or a stacked bar of counts | one dot per unit | [seats](recipes.md#seats-in-parliament) |
| a waterfall or a table of costs | flows, with one path in colour | [where the money goes](recipes.md#where-the-money-goes) |
| a few plain shares | a donut around its total | [neon donut](recipes.md#neon-donut) |

Composing has a cost: exact values get harder to read. Keep the plain form for exploring, for monitoring, and for papers and reports whose readers look values up. The [rules marked always](../SKILL.md#always) hold either way.

## What a look is made of

Seven decisions make a look. Name them to describe a reference image, to design a look, or to see why one fails: glow on a journal figure fails on finish and frame, not on colour.

| Decision | Range |
|---|---|
| **Surface** | white · paper · tinted · dark card |
| **Colour logic** | categories (distinct hues) · ramp (one hue, lightness = value) · mono + one accent (grey context, colour = the point) |
| **Type** | one sans · serif headline over sans · one serif · monospace · display face |
| **Finish** | flat · rounded · outlined · translucent · gradient · glow · hatched |
| **Furniture** | full axes, legend, grid → baseline and direct labels only |
| **Frame** | none (caption outside) · title only · headline + short subtitle + source · big number |
| **Density** | glance (one point, few marks, big type) · close reading (many marks, thin strokes, small multiples) |

The theme carries surface, type, finish, furniture, the default palette and the sequential scale (`gradientColor`). Options carry the rest: frame text, direct labels, which mark is the point, glow and hatching. A theme can't tell one series from another, so emphasis is always an option.

## Setup

Every snippet assumes this block. Each look's own block then sets `LOOK` and six colour roles: `ACCENT` (the point), `ACCENT2` (a contrast), `GREY` (context), `DOWN` (losses), `INK` (reference lines, strong text) and `MUTED` (sources, secondary text). [patterns.md](patterns.md) uses the same names, so its examples take any look.

```python
import pandas as pd
from notecharts import Chart, JS, gradient, palette, bar, line, pie, scatter
from notecharts.themes import THEMES

months = pd.date_range("2025-01-01", periods=12, freq="MS")
sales = pd.DataFrame({
    "month": months,
    "North": [12, 14, 13, 17, 19, 22, 24, 23, 27, 29, 31, 34],
    "South": [10, 11, 12, 12, 13, 13, 15, 14, 15, 16, 16, 17],
    "West": [8, 7, 9, 10, 9, 11, 10, 12, 11, 13, 12, 14],
})
plans = pd.DataFrame({"plan": ["Free", "Starter", "Pro", "Team", "Scale", "Enterprise"],
                      "revenue": [38, 27, 22, 16, 11, 7]})


def contrast(a, b):
    """WCAG contrast ratio of two #rrggbb colours: text needs 4.5, data marks 3."""
    def luminance(color):
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)
```

## Design a look

Decide in this order. Each step constrains the next, and each has a check.

1. **Surface and ink.** The ink is the text and most important mark. On light surfaces, warm or cool off-whites (`#f3f1ec`, `#f5f7fa`) read as designed, and pure white reads as default. On dark surfaces, use near-black with a hue (`#0e1120`, `#1c1b18`); pure black makes colours vibrate. *Check:* ink on surface ≥ 7:1.
2. **Greys from the ink.** Blend ink into surface for 4–6 steps (`palette([surface, ink], 6)`). Each grey has a job: secondary text, axis labels, the baseline, gridlines, context marks. *Check:* text greys ≥ 4.5:1. Context marks are faint but never invisible, ≥ 1.5:1. Gridlines are the faintest thing on the chart.
3. **Colour logic, then colours.** Choose by what colour encodes:

   | Colour encodes | Logic | Colours |
   |---|---|---|
   | nothing beyond "this one" | mono + accent | greys, plus one hue for the point |
   | an order (low → high) | ramp | one hue from near-surface to ink: `palette([pale, hue], n)` |
   | unordered categories | categories | 4–6 hues of equal weight, the first the strongest |

   Brand colours: one becomes a ramp; two become the point and the context, not two equal categories. A diverging scale gets two hues meeting at a neutral midpoint. Coloured lines need 2–3 px; a 1 px pastel line vanishes. *Check:* data marks ≥ 3:1 against the surface; the categories still differ in greyscale.
4. **Type.** One family, or two with distinct jobs (a serif or display headline over a sans). Fix four roles and keep them: title (18–26 px, 600–800), secondary and axis text (12–13 px, 400–500), numbers on marks (bold), source line (12 px, muted). Nothing below 12 px. For data text, prefer a large x-height and figures of equal width, so a column of numbers lines up; canvas text can't switch font features, so check an axis of numbers in the render. Monospace reads technical; geometric sans reads product; serif reads print.
5. **Finish and furniture, from the destination.** Print and close reading: thin strokes, a frame or baseline, no animation. Screens and glances: fewer gridlines, direct labels, rounded or flat marks. Pick one finish and apply it to every mark type: a look with rounded bars and square heatmap cells looks unfinished.
6. **Frame.** Decide what sits around the plot (title only, kicker and source, a big number) and where the legend goes, if anywhere. Place the legend where the frame leaves room: under a left-aligned title, or at the bottom under a centred one. A subtitle is the exception, not part of the frame: add it only for something important the title can't carry ([patterns.md](patterns.md#say-the-point-in-the-title)).
7. **Write it as a theme.** Start from the built-in look whose layout is closest, and replace its tokens. Dict union replaces whole top-level keys, so restate every key you change.

### Worked example: hatched monochrome

The reference: dark charcoal cards, off-white ink, a monospace face, flat outlined bars, series told apart by fill pattern (solid, hatched, hollow) instead of hue. Its decisions: a dark card surface; mono colour logic; monospace type; flat, outlined and hatched finish; light furniture; title and subtitle as the frame; close reading.

```python
BG, INK = "#23221e", "#efece4"                            # 1. surface and ink
MUTED, RULE = "#9a968c", "#3a3833"                        # 2. greys from the ink
[round(contrast(INK, BG), 1), round(contrast(MUTED, BG), 1)]  # ≥ 7 and ≥ 4.5
```

```python
mono = THEMES["paper-dark"] | {                           # 7. nearest layout: paper-dark
    "color": [INK],                                       # 3. mono: patterns, not hues
    "backgroundColor": BG,
    "textStyle": {"fontFamily": "IBM Plex Mono, monospace", "color": INK},   # 4. type
    "title": {"left": 28, "top": 24, "itemGap": 6,
              "textStyle": {"fontSize": 18, "fontWeight": 600, "color": INK},
              "subtextStyle": {"fontSize": 12, "color": MUTED}},
    "legend": {"top": 72, "left": 22, "itemWidth": 14, "itemHeight": 10, "itemGap": 20,   # 6. frame
               "textStyle": {"fontSize": 12, "color": MUTED}},
    "categoryAxis": {"axisLine": {"lineStyle": {"color": MUTED}}, "axisTick": {"show": False},   # timeAxis for dates
                     "axisLabel": {"fontSize": 12, "color": MUTED, "margin": 12}},
    "valueAxis": {"axisLine": {"show": False}, "splitLine": {"lineStyle": {"color": RULE}},
                  "axisLabel": {"fontSize": 12, "color": MUTED, "margin": 12}},
    "bar": {"barGap": "15%", "itemStyle": {"borderColor": INK, "borderWidth": 1.2, "borderRadius": 0}},  # 5. finish
}
hatch = {"symbol": "rect", "dashArrayX": [1, 0], "dashArrayY": [2, 4], "rotation": -0.785, "color": INK}
Chart({
    "title": {"text": "TV rises with age, social media falls", "subtext": "Hours per week, by generation"},
    "legend": {},
    "xAxis": {"type": "category", "data": ["Gen Z", "Millennials", "Gen X", "Boomers"]},
    "yAxis": {"type": "value"},
    "series": [
        {"type": "bar", "name": "Social", "data": [12.5, 8, 3.5, 1], "itemStyle": {"color": BG}},
        {"type": "bar", "name": "Games", "data": [2.8, 5.4, 4.4, 2.8], "itemStyle": {"color": BG, "decal": hatch}},
        {"type": "bar", "name": "TV", "data": [7, 9.8, 11.5, 14.3], "itemStyle": {"color": INK}},
    ],
}, theme=mono, width=640, height=400)
```

Patterns (`itemStyle.decal`) and outlines are options, not theme keys: like glow, they differ per series. The first render of this chart had the axis name `hrs` sitting on the legend; looking at it caught that, and the unit moved to the subtitle. An earlier title, "Boomers stream the most hours", failed the check against what's drawn: by total hours Boomers come last.

## Dark variants

A dark variant is designed, not inverted. The built-in `-dark` looks and studio follow these rules:

- **Surface and ink again:** a near-black with a hue, and an off-white ink rather than pure white. Derive the greys again from the new pair; the text hierarchy compresses toward mid-greys.
- **Same hues, lighter steps:** keep each category's hue so it still means the same thing, and raise its lightness until it passes 3:1 on the dark surface. Blues and browns are the first to fail; `palette(colors, lighten=0.08)` lifts a whole set at once, as `"notecharts-dark"` does.
- **Ramps run dark to bright,** so "more" stands out from the background (the built-in dark looks set `gradientColor` this way).
- **Separation by light, not shadow:** shadows vanish on dark surfaces; a lighter border or a glow separates instead.

## Check it by looking

A look is finished when its rendered image passes, not when its code looks right. Export and look at the image: `chart.save("check.png")`, then open it.

- **Collisions:** do the title, legend, colour key, axis labels and data overlap anywhere? Try the longest title and the most categories the chart will get.
- **The point:** where does the eye land first? It should be the darkest, brightest or only coloured mark, and that mark should be the point.
- **Type:** is it the intended font? A wrong font means the fallback: check the spelling, and quote a name containing a digit (`"'Source Serif 4', serif"`). Is anything under 12 px?
- **Colour:** is one thing the same colour everywhere, across panels and charts? Does any colour vanish against the surface?
- **One finish:** do bars, cells, pies and tooltips all share the same corners, borders and weight?
- **Both modes:** a look with a dark variant gets checked in both, against [the dark rules](#dark-variants).

## Reference looks

The five built-in looks, each with the reasons behind its values. Reuse the reasons when designing your own.

### Clean web

**For** anything a person explores: notebooks, apps, internal dashboards. It looks like a well-made product, never like a document.

**Why it looks this way:**
- **Google Sans:** open, friendly and very legible at 12 px; titles at medium weight and labels at medium weight read as product, not print.
- **Its own ten colours:** blue, amber, teal and rose first, chosen so the first six stay apart under every common colour-vision deficiency, on white and (lifted a little) on the dark surface.
- **Quiet furniture:** faint solid gridlines, axes at the plot edges, a baseline only on category and time axes, and a bottom legend of square chips, because an explorer reads values off the axes and hovers for the rest. Title, plot and legend share one 24 px margin.
- **From Material 3:** an inverse tooltip (dark on light, light on dark), small radii on bars, gapped and rounded heatmap cells and pie slices: the finish of an app.

```python
LOOK = {"width": 640, "height": 400, "theme": "notecharts"}
ACCENT, ACCENT2, GREY, DOWN = "#4766e5", "#f0a02b", "#c5cad3", "#e8506b"
INK, MUTED = "#1c2230", "#687083"
# notecharts-dark: ACCENT, ACCENT2, DOWN = "#4d6ff9", "#ffaa2e", "#fc5774"; GREY, INK, MUTED = "#4b5263", "#e4e7ec", "#8d95a5"
```

**Build:** a gradient fill under a single line (`areaStyle` with a top-to-bottom fade); smoothing only when the points are dense, and then [monotone](../SKILL.md#rules); `itemStyle.borderRadius` only on the top segment of stacked bars. **Avoid:** more than six colours (switch to [focus](patterns.md#highlight-one-grey-the-rest)).

```python
fade = gradient([ACCENT, ACCENT + "00"], alpha=0.35)
chart = line(sales, x="month", y="North", title="North sales, 2025", **LOOK)
chart.options["series"][0] |= {"areaStyle": {"color": fade}}
chart
```

### Editorial

**For** articles, reports and briefings, where the reader gets one takeaway in five seconds.

**Why it looks this way:**
- **Serif headline over a sans:** the newspaper convention. The headline voice states a finding, and the plain sans carries the data.
- **Left-aligned title:** text reads from the left, so the eye goes headline, then chart.
- **Dark baseline, faint horizontal rules, no vertical ones:** values are read against the rules, and the baseline anchors the bars.
- **Off-white surface:** separates the graphic from the page.
- **Navy first, then muted hues:** the story gets the strongest colour, and the rest of the palette steps back.

```python
LOOK = {"width": 640, "height": 420, "theme": "editorial"}
ACCENT, ACCENT2, GREY, DOWN = "#1f4e79", "#e0a458", "#bdbab3", "#c8553d"
INK, MUTED = "#121212", "#666666"
```

**Build:**
- **Frame:** the headline states the finding; a short subtext names the measure only when the headline needs it; a `graphic` text at the bottom left gives the source. Write kickers as uppercase text (`"SALES · 2025"`).
- **Labels on the rules:** `yAxis.axisLabel: {"inside": True, "verticalAlign": "bottom", "margin": 0}` puts numbers on their gridlines, so the plot runs full width.
- **Direct labels:** `"endLabel": {"show": True, "formatter": "{a}"}` replaces the legend; leave room with `grid.right`.

**Avoid:** gradients, glow, rounded bars and 3D, which read as marketing. Avoid a third colour; the third series is grey.

```python
chart = line(sales, x="month", y=["North", "South", "West"], **LOOK)
chart.options |= {
    "title": {"text": "North pulled ahead in the second half",
              "subtext": "Monthly sales, $ thousands"},
    "legend": {"show": False},
    "grid": {"top": 96, "right": 64, "bottom": 56},
    "yAxis": {"axisLabel": {"inside": True, "verticalAlign": "bottom", "margin": 0}},
    "graphic": [{"type": "text", "left": 24, "bottom": 16, "style": {
        "text": "SOURCE: COMPANY LEDGER", "fill": MUTED, "fontSize": 12,
        "fontFamily": "Libre Franklin"}}],
}
for s in chart.options["series"]:
    s |= {"showSymbol": False,
          "endLabel": {"show": True, "formatter": "{a}", "color": ACCENT if s["name"] == "North" else MUTED},
          "color": ACCENT if s["name"] == "North" else GREY,
          "lineStyle": {"width": 3 if s["name"] == "North" else 2}}
chart
```

### Academic

**For** papers, theses, posters and print, where the reader reads closely, maybe in greyscale.

**Why it looks this way:**
- **STIX Two Text:** made for scientific publishing; it matches a Times-style paper body, so figure and text read as one document.
- **Closed frame, ticks inside, minor ticks, no gridlines:** the journal convention. Ticks let readers estimate values without gridlines competing with the data.
- **Okabe-Ito colours, starting with black:** the standard palette that survives colour blindness; a single series prints black.
- **No animation, no title in the chart:** the figure is static, and the caption lives in the paper.

```python
LOOK = {"width": 640, "height": 420, "theme": "academic", "renderer": "svg"}
ACCENT, ACCENT2, GREY, DOWN = "#0072b2", "#009e73", "#9e9e9e", "#d55e00"
INK, MUTED = "#000000", "#555555"
```

**Build:**
- **Print:** export SVG (`chart.save("fig.svg")`) for vector output. For greyscale, `"aria": {"enabled": True, "decal": {"show": True}}` hatches every series.
- **Axes:** name every axis with its unit (`"name": "Dose (mg)"`). Panel letters are titles (`"title": [{"text": "(a)", ...}]`).
- **Panels:** one chart with a `grid` list and an axis per grid (`gridIndex`) keeps type, scales and colours consistent.
- **Math:** ECharts has no LaTeX. Use Unicode (`"σ²"`, `"μ ± 1.96 SE"`) and put equations in the caption.

**Avoid:** a title that repeats the caption; colour as the only cue; type smaller than the paper's caption.

```python
doses = [0, 1, 2, 4, 8]
groups = {"Placebo": [2.1, 2.3, 2.2, 2.4, 2.3], "Drug A": [2.0, 3.1, 4.2, 5.0, 5.3],
          "Drug B": [2.2, 2.6, 3.3, 4.4, 5.9]}
colors = [GREY, ACCENT, DOWN]  # one colour per group in both panels
Chart({
    "title": [{"text": "(a)", "left": 64, "top": 12}, {"text": "(b)", "left": 384, "top": 12}],
    "aria": {"enabled": True, "decal": {"show": True}},
    "legend": {},
    "grid": [{"left": 64, "right": 352, "top": 48, "bottom": 96},
             {"left": 384, "right": 24, "top": 48, "bottom": 96}],
    "xAxis": [{"type": "category", "data": list(groups), "name": "Treatment"},
              {"type": "value", "gridIndex": 1, "name": "Dose (mg)", "min": 0, "max": 8}],
    "yAxis": [{"type": "value", "name": "Response at 8 mg (a.u.)"},
              {"type": "value", "gridIndex": 1, "name": "Response (a.u.)"}],
    "series": [
        {"type": "bar", "data": [{"value": v[-1], "itemStyle": {"color": c}}
                                 for v, c in zip(groups.values(), colors)],
         "barWidth": "50%"},
        *[{"type": "line", "name": name, "xAxisIndex": 1, "yAxisIndex": 1, "symbol": symbol, "color": c,
           "data": list(zip(doses, values))}
          for (name, values), c, symbol in zip(groups.items(), colors, ["emptyCircle", "rect", "triangle"])],
    ],
}, theme="academic", width=640, height=360, renderer="svg")
```

### Paper

**For** slides, one-pagers and KPI cards, where a chart is glanced at between sentences.

**Why it looks this way:**
- **Ink on warm paper, three steps of grey:** lightness ranks importance, so the darkest mark is the point without any colour. Three evenly spaced steps stay apart even as thin lines and small points; there is no room between ink and paper for a fourth.
- **Oswald in fixed roles:** a condensed face reads as a slide or a poster: a bold title and heavy numbers over regular-weight labels, since its medium weight looks heavy at 12 px. Condensed, it keeps a long legend on one row.
- **Legend under the title, at the left:** the frame reads as one block of text, title to encoding.
- **Flat finish, a dark tooltip:** nothing competes with the ink, and the tooltip inverts the page so it reads as a layer above it.

```python
LOOK = {"width": 640, "height": 400, "theme": "paper"}
ACCENT, ACCENT2, GREY, DOWN = "#22201c", "#e4572e", "#c4c1b8", "#e4572e"
INK, MUTED = "#22201c", "#6f6c64"
# paper-dark: ACCENT, GREY, INK, MUTED = "#ece9e2", "#46443f", "#ece9e2", "#8f8c84"
```

**Build:**
- **One colour:** `ACCENT2` marks at most one thing per chart. A second coloured mark means neither is the point. A brand colour replaces the ink.
- **Few keys:** name series on the marks (end labels, a word beside the bar) and hide the legend; otherwise use the theme's small legend under the title.
- **Units for sparse data:** with a handful of values, draw them as units. Bars become rungs (`pictorialBar`, `"symbolRepeat": True`), a share becomes 100 gauge ticks, a day becomes one hairline bar. Bare marks on a baseline look unfinished at this size.
- **Big numbers:** a rich-text title, the number at 48–64 px weight 700 (Oswald's heaviest) with a small unit beside it, over a one-line caption.
- **Landmarks only:** label the maximum, the latest value and the target, never every point.

**Avoid:** shadows, glow, gradients, borders, more than one dark card on a page, and more than three series: past three, [highlight one and grey the rest](patterns.md#highlight-one-grey-the-rest).

```python
Chart({
    "title": {"text": "{num|$121}{unit|k}\n{cap|monthly recurring revenue, six plans}",
              "left": 28, "top": 20, "textStyle": {"rich": {
                  "num": {"fontSize": 56, "fontWeight": 700, "color": ACCENT},
                  "unit": {"fontSize": 24, "fontWeight": 700, "color": ACCENT, "padding": [18, 0, 0, 2]},
                  "cap": {"fontSize": 13, "color": MUTED, "padding": [6, 0, 0, 0]}}}},
    "grid": {"top": 130, "bottom": 36},
    "xAxis": {"type": "category", "data": list(plans["plan"]), "axisLine": {"show": False}},
    "yAxis": {"show": False},
    "tooltip": {},
    "series": [{
        "type": "pictorialBar", "symbol": "rect", "symbolRepeat": True, "symbolSize": ["70%", 3],
        "symbolMargin": 2, "data": [{"value": v, "itemStyle": {"color": ACCENT if v == 38 else GREY}}
                                    for v in plans["revenue"]],
        "label": {"show": True, "position": "top", "fontWeight": 700, "fontSize": 13},
    }],
}, **LOOK)
```

The tick gauge, for one share of a whole:

```python
Chart({"series": [{
    "type": "gauge", "startAngle": 210, "endAngle": -30, "min": 0, "max": 100, "splitNumber": 4,
    "progress": {"show": False}, "pointer": {"show": False}, "anchor": {"show": False},
    "axisLine": {"lineStyle": {"width": 18, "color": [[0.73, ACCENT], [1, GREY]]}},
    "axisTick": {"show": True, "splitNumber": 25, "distance": -18, "length": 18,       # ticks cut in the surface
                 "lineStyle": {"color": THEMES["paper"]["backgroundColor"], "width": 2}},
    "splitLine": {"show": False}, "axisLabel": {"show": False},
    "detail": {"offsetCenter": [0, 0], "formatter": "{value}%", "fontSize": 48, "fontWeight": 700,
               "color": ACCENT},
    "title": {"offsetCenter": [0, "32%"], "fontSize": 13, "color": MUTED},
    "data": [{"value": 73, "name": "of the $1M quarterly goal"}],
}]}, theme="paper", width=360, height=320)
```

### Studio

**For** social posts, landing pages and a talk's opening slide: anywhere a chart competes for attention and has one simple point.

**Why it looks this way:**
- **Deep navy surface:** saturated colour glows against it, and the blue tint keeps it from the flatness of black.
- **Saturated hues of similar lightness:** they share equal weight, so whichever one is made bigger or glowing becomes the point.
- **Bricolage Grotesque, large titles:** a display face with character, sized to be read from a feed, whose figures stay plain at 12 px.
- **Padded, rounded pies and bars; a white tooltip:** the finish of a polished app, with the tooltip as the brightest layer.

```python
LOOK = {"width": 640, "height": 400, "theme": "studio"}
ACCENT, ACCENT2, GREY, DOWN = "#7b8cff", "#ffc15e", "#3a4060", "#ff6b8b"
INK, MUTED = "#e8eaf6", "#8c92ad"
```

**Build:**
- **Glow is per series:** a theme can't give a shadow its series' colour, so set `lineStyle: {"shadowBlur": 16, "shadowColor": <the series colour>}` on the hero series.
- **Gradients:** a fade from the series colour to transparent under the hero line.
- **Donuts with a centre:** `"radius": ["45%", "72%"]`, with the headline number as a centred rich-text title and every slice named at its edge.
- **Social posts:** size them as [SKILL.md](../SKILL.md#export-and-live-charts) says, then raise the title to about 28 px and labels to 14–16 px, since it is read on a phone.

**Avoid:** glow on more than one or two series, five or more saturated hues, and 3D unless the third dimension is data (ECharts-GL `bar3D` and `surface` for real x, y, z). Glow and gradients are style, and fine. A 3D bar that hides its value is not.

```python
chart = line(sales, x="month", y=["North", "South"], title="North is breaking away", **LOOK)
chart.options |= {"legend": {"show": False}, "grid": {"top": 88, "right": 72}}
for s, c in zip(chart.options["series"], [ACCENT, GREY]):
    s |= {"color": c, "showSymbol": False, "smooth": 0.3, "smoothMonotone": "x",
          "endLabel": {"show": True, "formatter": "{a}", "color": ACCENT if c == ACCENT else MUTED},
          "lineStyle": {"width": 4 if c == ACCENT else 2, "shadowBlur": 16 if c == ACCENT else 0, "shadowColor": c}}
chart.options["series"][0]["areaStyle"] = {"color": gradient([ACCENT, ACCENT + "00"], alpha=0.35)}
chart
```

```python
Chart({
    "title": {"text": "{n|37%}\n{c|organic}", "left": "center", "top": "middle",
              "textStyle": {"rich": {"n": {"fontSize": 44, "fontWeight": 700, "color": INK},
                                     "c": {"fontSize": 14, "color": MUTED}}}},
    "series": [{"type": "pie", "radius": ["44%", "64%"], "center": ["50%", "50%"],
                "label": {"formatter": "{b}\n{d}%", "color": MUTED, "fontSize": 13, "lineHeight": 18},
                "data": [{"name": "Organic", "value": 37}, {"name": "Paid", "value": 28},
                         {"name": "Referral", "value": 21}, {"name": "Social", "value": 14}]}],
}, theme="studio", width=560, height=420)
```

## Fonts

Each look loads its font from Google Fonts, and any `fontFamily` in options or a theme loads the same way, in weights 300–800.

- **Change only the title's font:** `"title": {"textStyle": {"fontFamily": "Fraunces"}}`; the whole chart's: `font=` on a template or `textStyle.fontFamily`.
- **Pairings that work:** Fraunces or Source Serif 4 over Inter (editorial); IBM Plex Sans with IBM Plex Mono (technical); DM Sans or Outfit (product); Bebas Neue titles over Inter (posters, titles only).

A custom look reused across a project is defined once, in a module, and imported everywhere.
