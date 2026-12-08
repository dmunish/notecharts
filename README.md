<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/notecharts-banner.png?raw=true" height=100% width=auto />
</p>

[![PyPI](https://img.shields.io/pypi/v/notecharts.svg?style=for-the-badge)](https://pypi.org/project/notecharts)
[![MIT License](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)
[![Try on Colab](https://img.shields.io/badge/Try%20on-Colab-F9AB00?style=for-the-badge&labelColor=555555)](https://colab.research.google.com/drive/16kv-MJ4yuTcnSDQelMJm8QyDiaHJuEFz)

**notecharts** brings modern, interactive charts to Jupyter notebooks. Apache ECharts has some of the best charting APIs out there. notecharts just makes it work in Jupyter.

## Why notecharts?

If you've done data visualization in Python before, you've likely encountered these standard tools:
- **matplotlib:** Excellent for publication-quality static charts, but lacks out-of-the-box interactivity.
- **plotly.py:** Great for interactive charts, but can require extensive configuration to achieve a polished, modern aesthetic or smooth animations.

Apache ECharts is an incredibly powerful web plotting library. While there have been previous attempts to bring it to Jupyter, they often come with trade-offs:
- **pyecharts:** Powerful, but introduces a deep "Pythonic" abstraction. This deviates from the official ECharts API, making it difficult to translate JavaScript examples from the docs into Python.
- **ipecharts:** Provides widget integration, but can have inconsistent interactivity and currently lacks support for environments like Google Colab.

**notecharts** provides a thin layer that allows you to write ECharts options exactly as they appear in the official docs, while handling the heavy lifting of library loading, font injection, dynamic palettes, and serialization.

| Stacked Bar | Force Directed Graph |
|:---:|:---:|
| [![Stacked Bar](https://github.com/dmunish/notecharts/blob/main/assets/bar.png?raw=true)](https://github.com/dmunish/notecharts/blob/main/examples/line-bar.ipynb) | [![Force Directed Graph](https://github.com/dmunish/notecharts/blob/main/assets/force-directed-graph.png?raw=true)](https://github.com/dmunish/notecharts/blob/main/examples/force-directed-graph.ipynb) |
| **Geo/Map** | **3D Scatter** |
| [![Map](https://github.com/dmunish/notecharts/blob/main/assets/geo.png?raw=true)](https://github.com/dmunish/notecharts/blob/main/examples/geo.ipynb) | [![Scatter 3D](https://github.com/dmunish/notecharts/blob/main/assets/scatter-3d.png?raw=true)](https://github.com/dmunish/notecharts/blob/main/examples/scatter-3D.ipynb) |

Click the images above to view how to make them.

## Key Features

- **ECharts, unchanged:** Options are the ECharts option dict as in the [docs](https://echarts.apache.org/en/option.html), so examples from the gallery and elsewhere run as is.
- **Python data in place:** wherever ECharts expects JSON, use pandas or polars DataFrames (`"dataset": {"source": df}`), numpy arrays, Series, dates, and GeoJSON or GeoDataFrames (`"map": gdf`).
- **Palettes:** 185 palettes from [Palettable](https://jiffyclub.github.io/palettable/), as plain colour lists (`palette()`) or gradients (`gradient()`) for any colour option.
- **Themes:** the polished `"notecharts"` and `"notecharts-dark"` looks, stock ECharts `"light"` and `"dark"`, or any theme from the ECharts Theme Builder.
- **Templates:** `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar` turn a DataFrame into readable ECharts options in one line.
- **Agent skill:** [`skills/notecharts`](skills/notecharts/SKILL.md) teaches AI agents to make charts with notecharts.
- **JavaScript:** `JS` for formatters, tooltips and custom logic.
- **Fonts:** any `fontFamily` in your options is fetched from Google Fonts.
- **Live charts:** `chart.widget()` updates in place from Python, animating to the new options, and reports clicks back.
- **Editor help:** in VS Code and PyCharm, option keys autocomplete, with the ECharts reference on hover. Annotate a variable as `Option` to also check its values.
- **Images:** export PNG, JPEG or SVG locally, using a browser you already have.
- **Works everywhere, stays small:** Jupyter, VS Code and Colab; data is compressed so notebooks don't balloon.

## Installation

```bash
pip install notecharts
pip install "notecharts[widget]"   # for chart.widget()
```

## Usage

### Charts
If you can find an example in the [ECharts Gallery](https://echarts.apache.org/examples/en/index.html), you can run it here: write its options as a dict.

```python
from notecharts import Chart, JS, Option, palette

options: Option = {
    "title": {"text": "Weekly Sales"},
    "textStyle": {"fontFamily": "Josefin Sans"},          # loaded from Google Fonts
    "tooltip": {"trigger": "axis"},
    "legend": {},
    "dataset": {"source": df},                            # a DataFrame with day, sales, costs columns
    "xAxis": {"type": "category"},
    "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v.toLocaleString()")}},
    "series": [{"type": "bar"}, {"type": "bar"}],
    "color": palette("Bamako", 2),                        # plain colours from any palette
}

Chart(options, width=700, height=400, theme="notecharts")
```

A chart shows itself as the last line of a cell. `Chart` takes `width` and `height` (numbers are pixels), `theme`, `renderer` (`"canvas"` or `"svg"`) and `pixel_ratio`.

### Templates
One line from data to chart. With a DataFrame, pandas or polars (or a dict of columns), pass column names; without one, pass the values themselves. A list of `y` columns makes one series each, and a dict names them; `group="column"` makes one series per value of a column instead.

```python
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar

line(runs, x="epoch", y="val_loss", group="run")                # numeric x axis; dates get a time axis
scatter(df, x="height", y="weight", group="species")            # add z= for 3D
bar(importances, x="feature", y="importance", horizontal=True)
bar(survey, x="question", y=["agree", "neutral", "disagree"], stack=True, palette="Set2")
histogram(df, x="returns", bins=40)
boxplot(tips, x="day", y="tip")                                 # whiskers at 1.5 IQR, outliers as points
heatmap(df.corr())                                              # also heatmap(df, x=..., y=..., value=...)
pie(values={"Apples": 40, "Pears": 25, "Plums": 35})
radar(df, names="team", max=50_000, theme="notecharts-dark", font="Poppins")
```

`heatmap` picks a diverging colour scale centred on zero when values cross it, as in correlation matrices, fading to the theme's background at zero, and a sequential one otherwise.

Every template accepts `title`, `palette`, `font`, `options` and any `Chart` keyword. `options` is deep-merged over the defaults, and a `"series"` dict in it applies to every series: `options={"series": {"label": {"show": True}}}`. Templates produce plain ECharts options, so `chart.options` shows what was built, ready to copy and adapt.

pandas' own `.plot` can use the templates too:

```python
import pandas as pd
pd.options.plotting.backend = "notecharts"

df.plot(x="month", y=["sales", "costs"])                       # line, bar, barh, area, scatter, pie, hist, box
df.plot.barh(stacked=True, title="Spend", theme="notecharts-dark")
```

pandas keywords with a clear meaning here (`title`, `stacked`, `color`, `legend`, `xlabel`, `ylabel`, `bins`, `by`) are translated, template keywords pass through, and anything else (`figsize`, `logy`, …) raises a `TypeError` instead of being ignored.

### Palettes and gradients
```python
from notecharts import palette, gradient, browse_palettes

browse_palettes()                                      # every palette; click to copy
palette("Viridis", 5)                                  # ['#482475', ...]
palette("Set2", 3)                                     # qualitative palettes keep their own colours
palette(["#003566", "#ffc300"], 5)                     # blend your own
palette("Magma", 4, reverse=True, lighten=0.2, saturate=-0.1, alpha=0.8)
gradient("Plasma")                                     # an ECharts linear gradient, e.g. for areaStyle.color
```

Templates take the same thing: `palette="Viridis"`, a list of colours, or `palette={"palette": "Viridis", "reverse": True}`.

### Themes
`theme` is `"notecharts"` (the default) or `"notecharts-dark"` for this library's look, another built-in look (`"editorial"`, `"academic"`, `"paper"`, `"paper-dark"`, `"studio"`), `"light"` or `"dark"` for stock ECharts, or any ECharts theme object, such as one exported from the [Theme Builder](https://echarts.apache.org/en/theme-builder.html).

### Maps
Put the GeoJSON, or a GeoPandas GeoDataFrame, where ECharts expects a map name. There's no `registerMap` step:

```python
Chart({"series": [{"type": "map", "map": hk_geojson}]})
Chart({"geo": {"map": countries_gdf}, "series": [...]})
```

### Live charts
```python
w = Chart(options).widget()   # needs notecharts[widget]; show w as a cell's last expression
w.update(new_options)         # ECharts animates to the new options
w.clicked                     # the last clicked item, e.g. {'name': 'Tue', 'value': 200, ...}
```

### Images and files
```python
chart.to_image("png")          # PNG bytes; as a cell's last line, shows the image
chart.save("chart.svg")        # html, png, jpeg or svg, from the file extension
chart.save("chart.html")       # a whole page with ECharts and the fonts inside: opens offline
chart.to_html()                # an embeddable HTML fragment
```

Images are scaled by `pixel_ratio` and rendered locally in a headless Chromium-based browser that notecharts finds by itself: Chrome, Edge, Brave, Chromium, Vivaldi, Opera and others, including their beta channels, Snap and Flatpak installs, and copies from Playwright or Puppeteer. Browsers that can't run headless, such as Edge 158 on Windows, are skipped. The browser stays open between exports, so only the first one is slow. To use a specific one, set the `NOTECHARTS_BROWSER` environment variable to its path. On a machine without one (Colab, Docker, a server), run `notecharts.install_browser()` once: it downloads Google's Chrome headless shell (about 120 MB) into notecharts' cache. On Linux it may need system libraries too: `notecharts.install_browser(with_deps=True)` installs the missing ones with `apt-get` (as root or with password-free `sudo`, as on Colab and in Docker), and when it can't, its error prints the command to run yourself.

## Notes
- **Name:** Pronounced ***note-charts*** or ***not-echarts***.
- **Security:** Use of `JS` allows for arbitrary JavaScript execution in the browser/notebook context. Always ensure you are passing trusted code and data to your charts.
- **Connectivity:** This library is lightweight because charts in a notebook load ECharts (and ECharts-GL for 3D) from `cdn.jsdelivr.net` and fonts from Google Fonts, so the first render needs an internet connection. Image exports and saved HTML pages download them once into a local cache and work offline afterwards. To make notebook charts work offline too, set `NOTECHARTS_OFFLINE=1` (for example `%env NOTECHARTS_OFFLINE=1`): each chart then embeds ECharts and its fonts, about 1.5–2.5 MB per chart.

## License & Attribution

- **notecharts** is licensed under the [MIT License](LICENSE).
- **Apache ECharts**: This library is a wrapper for [Apache ECharts](https://echarts.apache.org/en/index.html) which is licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). 
- Apache ECharts, ECharts, Apache, the Apache feather, and the Apache ECharts project logo are either registered trademarks or trademarks of the Apache Software Foundation.
- Part of the [![Featured on Awesome README](https://awesome.re/badge-flat.svg)](https://github.com/matiassingers/awesome-readme) project.

## Links
- [Official Docs](https://echarts.apache.org/en/option.html)
- [ECharts Official Gallery](https://echarts.apache.org/examples/en/index.html)
- [Community Gallery (CN)](https://www.isqqw.com/)