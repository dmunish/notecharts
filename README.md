<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/logo.svg?raw=true" alt="notecharts" width="100%" />
</p>

<p align="center">
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/pypi/v/notecharts?style=for-the-badge&labelColor=042632&color=026582&label=pypi&logo=pypi&logoColor=71c5a2" alt="PyPI" /></a>
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/badge/python-3.10%2B-026582?style=for-the-badge&labelColor=042632&logo=python&logoColor=71c5a2" alt="Python 3.10+" /></a>
  <a href="https://echarts.apache.org"><img src="https://img.shields.io/badge/echarts-6-026582?style=for-the-badge&labelColor=042632&logo=apacheecharts&logoColor=71c5a2" alt="Apache ECharts 6" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-026582?style=for-the-badge&labelColor=042632" alt="MIT License" /></a>
  <a href="https://colab.research.google.com/drive/16kv-MJ4yuTcnSDQelMJm8QyDiaHJuEFz"><img src="https://img.shields.io/badge/open%20in-colab-d1f0a9?style=for-the-badge&labelColor=042632&logo=googlecolab&logoColor=d1f0a9" alt="Open in Colab" /></a>
</p>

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
- **Themes:** polished `"light"` and `"dark"` looks and five more, `theme()` to change a look's font or colours, ECharts' stock `"echarts"` and `"echarts-dark"`, or any theme from the ECharts Theme Builder.
- **Templates:** `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar` turn a DataFrame into readable ECharts options in one line.
- **Agent skill:** [`skills/notecharts`](skills/notecharts/SKILL.md) teaches AI agents to make charts with notecharts.
- **JavaScript:** `JS` for formatters, tooltips and custom logic. `from_js()` turns an ECharts example in JavaScript into Python, and `chart.to_js()` a chart into JavaScript for a web page.
- **Fonts:** any `fontFamily` in your options is fetched from Google Fonts.
- **Live charts:** `chart.widget()` updates in place from Python, animating to the new options, and reports clicks back.
- **Editor help:** in VS Code and PyCharm, option keys autocomplete, with the ECharts reference on hover. Annotate a variable as `Option` to also check its values. Everywhere, a misspelt key (`"itemstyle"`) raises an `OptionWarning` naming the right one, where ECharts would ignore it.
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

Chart(options, height=400)
```

A chart shows itself as the last line of a cell. `Chart` takes `width` and `height` (numbers are pixels; 700 × 500 by default), `theme`, `renderer` (`"canvas"` or `"svg"`) and `pixel_ratio`. `set_defaults(theme="academic", width=600)` sets them for every chart in the notebook, and `chart.with_options({...}, theme="dark")` returns a copy with more options or other settings.

### Templates
One line from data to chart. With a DataFrame, pandas or polars (or a dict of columns), pass column names; without one, pass the values themselves. A list of `y` columns makes one series each, and a dict names them; `group="column"` makes one series per value of a column instead.

```python
from notecharts import bar, line, scatter, histogram, boxplot, heatmap, pie, radar, theme

line(runs, x="epoch", y="val_loss", group="run")                # numeric x axis; dates get a time axis
line(runs, x="epoch", y="val_loss", facet="run")                # small multiples: a panel per run, same axes
line(runs, x="epoch", y="val_loss", facet=("model", "seed"))    # a grid: a row per model, a column per seed
scatter(df, x="height", y="weight", group="species")            # add z= for 3D
bar(importances, x="feature", y="importance", horizontal=True)
bar(survey, x="question", y=["agree", "neutral", "disagree"], stack=True, palette="Set2")
histogram(df, x="returns", bins=40)
histogram(df, x="returns", group="sector", normalize=True)     # overlapping shares on shared bins
boxplot(tips, x="day", y="tip")                                 # whiskers at 1.5 IQR, outliers as points
histogram(df, x="returns", facet="sector")                      # a histogram per sector, same bins and axis
heatmap(df.corr())                                              # also heatmap(df, x=..., y=..., value=...)
pie(values={"Apples": 40, "Pears": 25, "Plums": 35})
radar(df, names="team", max=50_000, theme=theme("dark", font="Poppins"))
```

`heatmap` picks a diverging colour scale centred on zero when values cross it, as in correlation matrices, fading to the theme's background at zero, and a sequential one otherwise.

Every template accepts `title`, `palette`, `options`, `theme`, `width` and `height`. `options` is deep-merged over the defaults, and a `"series"` dict in it applies to every series: `options={"series": {"label": {"show": True}}}`; `chart.with_options(...)` does the same later. Templates produce plain ECharts options, so `chart.to_python()` prints the `Chart(...)` code that was built, ready to copy and adapt.

pandas' own `.plot` can use the templates too:

```python
import pandas as pd
pd.options.plotting.backend = "notecharts"

df.plot(x="month", y=["sales", "costs"])                       # line, bar, barh, area, scatter, pie, hist, box
df.plot.barh(stacked=True, title="Spend", theme="dark")
```

pandas keywords with a clear meaning here (`title`, `stacked`, `color`, `legend`, `xlabel`, `ylabel`, `bins`, `by`) are translated, template keywords pass through, and anything else (`figsize`, `logy`, …) raises a `TypeError` instead of being ignored.

### Palettes and gradients
```python
from notecharts import palette, gradient, browse_palettes

browse_palettes()                                      # every palette; click to copy
palette("Viridis", 5)                                  # ['#482475', ...]
palette("Set2")                                        # qualitative palettes keep their own colours
palette(["#003566", "#ffc300"], 5)                     # blend your own
palette("Magma_r", 4, lighten=0.2, saturate=-0.1, alpha=0.8)   # _r reverses any name
gradient("Plasma")                                     # an ECharts linear gradient, e.g. for areaStyle.color
```

Templates take a name or a list of colours: `palette="Viridis"`, `palette="Viridis_r"`.

### Themes
`theme` is `"light"` (the default) or `"dark"` for this library's look, another built-in look (`"editorial"`, `"academic"`, `"ink"`, `"ink-dark"`, `"studio"`), `"echarts"` or `"echarts-dark"` for stock ECharts, or any ECharts theme object, such as one exported from the [Theme Builder](https://echarts.apache.org/en/theme-builder.html). `theme()` adjusts a look and returns its dict:

```python
from notecharts import set_defaults

bar(df, x="day", y="sales", theme=theme("editorial", font="Inter", colors="Set2"))
set_defaults(theme=theme("dark", {"title": {"textStyle": {"fontSize": 22}}}))   # every chart from here on
```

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
w.on_click(print)             # called on every click, the same item twice too
```

### Images and files
```python
chart.to_image("png")          # PNG bytes; as a cell's last line, shows the image
chart.save("chart.svg")        # html, png, jpeg or svg, from the file extension
chart.save("chart.html")       # a whole page with ECharts and the fonts inside: opens offline
chart.to_html()                # an embeddable HTML fragment; to_html(page=True) a whole page
```

### Code
```python
from notecharts import from_js

chart.to_python()              # the Chart(...) call a template built, to copy and edit
chart.to_js()                  # the same chart for ECharts alone, for a web page
from_js(gallery_example)       # an ECharts example in JavaScript, as Python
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