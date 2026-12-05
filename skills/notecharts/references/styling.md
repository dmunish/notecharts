# Styling: palettes, themes, fonts

## palette()

```python
from notecharts import palette

palette(palette, n, *, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> list[str]
```

Returns `n` CSS colours (`#rrggbb`, or `rgba(...)` when `alpha < 1`), ready for ECharts' `color` option, `visualMap.inRange.color`, or any colour key.

- `palette`: a palette name (case-insensitive), one colour, or a list of colours to blend between.
- **Qualitative** palettes (Set2, Tableau, Dark2, Bold, Safe, …) hand out their own colours in order, repeating if `n` is larger.
- **Sequential and diverging** palettes (Viridis, Blues, RdBu, …) are sampled evenly, skipping 10% at each end (the extremes are often near white or black).
- `reverse` flips the order; `lighten` and `saturate` shift in [-1, 1] (negative darkens or desaturates); `alpha` sets opacity in [0, 1].

```python
palette("Viridis", 5)                     # sequential, sampled
palette("Set2", 3)                        # qualitative, first 3 colours
palette(["#003566", "#ffc300"], 5)        # blend your own
palette("#4e79a7", 4)                     # one colour, repeated
palette("Magma", 4, reverse=True, lighten=0.2, saturate=-0.1, alpha=0.8)
```

Usage in options:

```python
Chart({"color": palette("Dark2", 4), ...})                                       # series colours
Chart({"visualMap": {"inRange": {"color": palette("YlGnBu", 7)}}, ...})          # continuous scale
Chart({"series": [{"type": "pie", "color": palette("Pastel", 6), ...}]})          # one series
```

## gradient()

```python
from notecharts import gradient

gradient(palette, *, horizontal=False, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> dict
```

An ECharts linear gradient (5 stops), top to bottom by default or left to right with `horizontal=True`, for any single-colour option: `itemStyle.color`, `areaStyle.color`, `lineStyle.color`, `backgroundColor`.

```python
"series": [{"type": "line", "data": y, "areaStyle": {"color": gradient("Teal", alpha=0.5)}}]
"series": [{"type": "bar", "data": y, "itemStyle": {"color": gradient(["#4e79a7", "#76b7b2"])}}]
```

It's the same dict as `new echarts.graphic.LinearGradient(0, 0, 0, 1, [...])` in JavaScript examples:

```python
{"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1,
 "colorStops": [{"offset": 0, "color": "#83bff6"}, {"offset": 1, "color": "#188df0"}]}
```

Radial gradients are dicts too: `{"type": "radial", "x": 0.5, "y": 0.5, "r": 0.5, "colorStops": [...]}`.

## browse_palettes()

```python
from notecharts import browse_palettes

browse_palettes()                                    # all 185, as swatches
browse_palettes(["Viridis", "Magma", "Teal"], n=8)    # some
browse_palettes(mode="gradient")                     # continuous strips
browse_palettes(["#003566", "#ffc300"])              # preview a custom blend
```

Clicking a swatch or a name copies it. Keywords: `palettes`, `n=6`, `mode="discrete" | "gradient"`, `height=50`, `width=250`.

## Choosing a palette

| Data | Kind | Good choices |
|---|---|---|
| unordered categories | qualitative | `Tableau`, `Set2`, `Dark2`, `Bold`, `Safe` (colour-blind safe), `Vivid`, `Pastel` |
| ordered values, low → high | sequential | `Viridis`, `Plasma`, `Magma`, `Inferno`, `Teal`, `Blues`, `YlGnBu`, `YlOrRd`, `Batlow` |
| values around a midpoint (0, average) | diverging | `RdBu`, `PuOr`, `BrBG`, `Spectral`, `Balance`, `Vik`, `Roma`, `Berlin` |

Names come from Palettable's ColorBrewer, CARTOColors, cmocean, Scientific (Crameri), Light & Bartlein, Tableau and Wes Anderson collections. `PaletteName` lists them all, so editors complete them.

Keep series count low (≤ 8) for qualitative palettes; past that, group or facet.

## Themes

`theme=` on `Chart` or any template:

| Theme | Look |
|---|---|
| `"light"` | stock ECharts (the `Chart` default) |
| `"dark"` | stock ECharts dark |
| `"notecharts"`, `"notecharts-dark"` | the templates' default: Josefin Sans, Tableau 10, centred title, bottom legend with round icons, dashed value grid lines, soft tooltips |
| `"editorial"`, `"academic"`, `"paper"`, `"paper-dark"`, `"studio"` | the other looks; when to use each, and how: [looks.md](looks.md) |
| a dict | any ECharts theme object, e.g. JSON exported from the [Theme Builder](https://echarts.apache.org/en/theme-builder.html) |

```python
import json
Chart(options, theme=json.load(open("my-theme.json")))
```

A theme sets defaults; options override them. A theme's top-level keys apply to the component or series type of that name (`"bar": {...}`, `"categoryAxis": {...}`, `"valueAxis": {...}`, `"title": {...}`). To start from the notecharts look and change a little:

```python
from notecharts.themes import THEMES

base = THEMES["notecharts"]
theme = {**base, "color": palette("Bold", 8), "title": {**base["title"], "left": "left"}}
Chart(options, theme=theme)
```

For a one-off, set the option itself instead (`"backgroundColor": "transparent"`, `"color": [...]`).

## Fonts

Every `fontFamily` value in the options or theme is loaded from Google Fonts automatically, in weights 300–800. Names Google doesn't serve fall back quietly to locally installed fonts. Quote names containing digits: `"'Source Serif 4', serif"`.

```python
Chart({"textStyle": {"fontFamily": "Inter"}, "title": {"text": "Sales", "textStyle": {"fontFamily": "Playfair Display"}}, ...})
bar(df, x="day", y="sales", font="Poppins")
```

Good choices: `Inter`, `Poppins`, `Roboto`, `IBM Plex Sans`, `Source Sans 3`, `Josefin Sans`, `JetBrains Mono` (numbers), `Playfair Display` (titles).

## Polished defaults worth knowing

- Templates use `theme="notecharts"` and `width=700`; `Chart` uses stock `"light"` and `width="100%"`. Pass `theme="notecharts"` to `Chart` for the same look.
- For dark notebooks, `theme="notecharts-dark"`. Each theme sets its own sequential scale (`gradientColor`), which heatmaps and `visualMap` use; dark themes run it dark to bright.
- The themes' `grid` (`outerBoundsMode: "same"`) keeps long axis labels inside the chart.
- Transparent background for slides: `"backgroundColor": "transparent"`, then export PNG.
