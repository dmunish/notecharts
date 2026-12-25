<p align="center">
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/ammonite-logo.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/logo.svg?raw=true" alt="notecharts" width="100%" /></a>
</p>

<p align="center">
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/pypi/v/notecharts?style=for-the-badge&labelColor=101116&color=1f2bff&label=pypi&logo=pypi&logoColor=ffffff" alt="PyPI" /></a>
  <a href="https://github.com/dmunish/notecharts/actions/workflows/tests.yaml"><img src="https://img.shields.io/github/actions/workflow/status/dmunish/notecharts/tests.yaml?branch=dev&style=for-the-badge&labelColor=101116&color=1f2bff&label=tests&logo=githubactions&logoColor=ffffff" alt="Tests" /></a>
  <a href="https://dmunish.github.io/notecharts/"><img src="https://img.shields.io/badge/read%20the-docs-1f2bff?style=for-the-badge&labelColor=101116&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjZmZmZmZmIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDd2MTQiLz48cGF0aCBkPSJNMyAxOGExIDEgMCAwIDEtMS0xVjRhMSAxIDAgMCAxIDEtMWg1YTQgNCAwIDAgMSA0IDQgNCA0IDAgMCAxIDQtNGg1YTEgMSAwIDAgMSAxIDF2MTNhMSAxIDAgMCAxLTEgMWgtNmEzIDMgMCAwIDAtMyAzIDMgMyAwIDAgMC0zLTN6Ii8+PC9zdmc+" alt="Read the docs" /></a>
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/badge/python-3.10%2B-1f2bff?style=for-the-badge&labelColor=101116&logo=python&logoColor=ffffff" alt="Python 3.10+" /></a>
  <a href="https://colab.research.google.com/drive/16kv-MJ4yuTcnSDQelMJm8QyDiaHJuEFz"><img src="https://img.shields.io/badge/open%20in-colab-1f2bff?style=for-the-badge&labelColor=101116&logo=googlecolab&logoColor=ffffff" alt="Open in Colab" /></a>
</p>

<br>

notecharts draws interactive charts from pandas and polars DataFrames, in Jupyter, VS Code and Colab. One line gives you a chart with its title, legend and spacing already worked out. Every detail after that is a setting you can see and change.

```python
import pandas as pd
from notecharts import bar

data = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data"
temperature = pd.read_csv(f"{data}/global-temp.csv")
bar(temperature, x="year", y="temp", title="Global temperature against the 1951–1980 average, °C")
```

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/readme/temperature.svg?raw=true" alt="Bars of global temperature for each year from 1880 to 2023, below the 1951–1980 average until about 1940 and rising above it since the late 1970s" width="100%" />
</p>

In the notebook, the chart shows values on hover and zooms with the mouse wheel.

## <img src="https://api.iconify.design/lucide/download.svg?color=%233f4cff" width="20" height="20">&nbsp; Install

```bash
pip install notecharts
```

It needs Python 3.10 or later, and works in Jupyter, JupyterLab, VS Code and Colab.

## <img src="https://api.iconify.design/lucide/table.svg?color=%233f4cff" width="20" height="20">&nbsp; Draw a DataFrame

There are eight templates: `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar`. Each takes a DataFrame and column names. `group=` splits the data by a column, and `facet=` draws one small chart per value.

Templates draw your data as it is and never aggregate it. If a year appears twice, `bar` raises an error and shows the `groupby` you need.

If you already use `df.plot`, you can keep using it:

```python
pd.options.plotting.backend = "notecharts"
temperature.plot.line(x="year", y="temp")
```

## <img src="https://api.iconify.design/lucide/palette.svg?color=%233f4cff" width="20" height="20">&nbsp; Choose a look

A look sets the fonts, colours, spacing and axes. There are nine: `light` (the default), `dark`, `editorial`, `academic`, `ink`, `ink-dark`, `studio`, `echarts` and `echarts-dark`. The [looks guide](https://dmunish.github.io/notecharts/docs/looks) shows them all.

```python
from notecharts import line

power = pd.read_csv(f"{data}/iowa-electricity.csv", parse_dates=["year"])
line(power, x="year", y="net_generation", group="source", theme="editorial")
```

`set_defaults(theme="dark")` sets it for every chart in the notebook. `palette=` changes the colours, by name from 185 palettes or as a list of your own.

If you already know ECharts, options from its docs work as written, and `from_js()` converts a JavaScript example into Python.

## <img src="https://api.iconify.design/lucide/save.svg?color=%233f4cff" width="20" height="20">&nbsp; Save it

```python
chart = bar(temperature, x="year", y="temp")
chart.save("temperature.png")    # or .jpeg, .svg, .pdf, .html
chart.save("temperature.gif")    # or .mp4, .webp; needs pip install "notecharts[video]"
```

A saved HTML page works offline. A GIF or video records the chart's animation.

## <img src="https://api.iconify.design/lucide/images.svg?color=%233f4cff" width="20" height="20">&nbsp; Examples

These charts were written as ECharts options, with more care than a template takes. Each one is a notebook in [examples](https://github.com/dmunish/notecharts/tree/dev/examples); click one to see its code.

<p align="center">
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/route-to-chaos.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/route-to-chaos.png?raw=true" alt="A bifurcation diagram of nearly 80,000 points: one blue line that forks, and forks again, into a teal and white cloud" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/force-directed-graph.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/force-directed-graph.svg?raw=true" alt="The characters of Les Misérables as a network, coloured by group from blue through teal to white" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/geo.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/geo.png?raw=true" alt="Hong Kong's districts coloured by population density, darkest where fewest people live and white in Kowloon" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/scatter-3D.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/scatter-3D.png?raw=true" alt="A cube of 69,000 points in 3D, coloured by a smooth noise field from blue to teal" width="49%" /></a>
</p>

## <img src="https://api.iconify.design/lucide/info.svg?color=%233f4cff" width="20" height="20">&nbsp; Good to know

- **Pre-1.0:** the API may still change, so pin the version in code you keep.
- **Internet:** notebook charts load ECharts and fonts from the web, so a chart's first render needs a connection.
- **Images and videos** are rendered by a Chromium-based browser that notecharts finds on its own. Where there is none, as on Colab or a server, run `notecharts.install_browser()` once.
- **Agents:** [`skills/notecharts`](skills/notecharts/SKILL.md) teaches coding agents to make charts with notecharts. Install it with `npx skills add dmunish/notecharts`.
- **The name** is said *note-charts*, or *not-echarts*.

## <img src="https://api.iconify.design/lucide/book-open.svg?color=%233f4cff" width="20" height="20">&nbsp; Documentation

The guides and the full reference are at [dmunish.github.io/notecharts](https://dmunish.github.io/notecharts/). In a notebook, `help(bar)` or Shift-Tab shows the same reference.

## <img src="https://api.iconify.design/lucide/scale.svg?color=%233f4cff" width="20" height="20">&nbsp; License

notecharts is released under the [MIT License](https://github.com/dmunish/notecharts/blob/main/LICENSE). It renders with [Apache ECharts](https://echarts.apache.org), licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). Apache ECharts, ECharts, Apache, the Apache feather and the Apache ECharts logo are trademarks of the Apache Software Foundation.

<p align="center">
  <sub>Made with &nbsp;<sub><img src="https://api.iconify.design/lucide/heart.svg?color=%233f4cff" width="14" height="14"></sub>&nbsp; by dmunish</sub>
</p>
