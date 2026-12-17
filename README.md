<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/logo.svg?raw=true" alt="notecharts" width="100%" />
</p>

<p align="center">
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/pypi/v/notecharts?style=for-the-badge&labelColor=101210&color=d4d9d3&label=pypi&logo=pypi&logoColor=ef6b39" alt="PyPI" /></a>
  <a href="https://github.com/dmunish/notecharts/actions/workflows/tests.yaml"><img src="https://img.shields.io/github/actions/workflow/status/dmunish/notecharts/tests.yaml?branch=main&style=for-the-badge&labelColor=101210&color=d4d9d3&label=tests&logo=githubactions&logoColor=ef6b39" alt="Tests" /></a>
  <a href="https://dmunish.github.io/notecharts/"><img src="https://img.shields.io/badge/read%20the-docs-d4d9d3?style=for-the-badge&labelColor=101210&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjZWY2YjM5IiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDd2MTQiLz48cGF0aCBkPSJNMyAxOGExIDEgMCAwIDEtMS0xVjRhMSAxIDAgMCAxIDEtMWg1YTQgNCAwIDAgMSA0IDQgNCA0IDAgMCAxIDQtNGg1YTEgMSAwIDAgMSAxIDF2MTNhMSAxIDAgMCAxLTEgMWgtNmEzIDMgMCAwIDAtMyAzIDMgMyAwIDAgMC0zLTN6Ii8+PC9zdmc+" alt="Read the docs" /></a>
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/badge/python-3.10%2B-d4d9d3?style=for-the-badge&labelColor=101210&logo=python&logoColor=ef6b39" alt="Python 3.10+" /></a>
  <a href="https://colab.research.google.com/drive/16kv-MJ4yuTcnSDQelMJm8QyDiaHJuEFz"><img src="https://img.shields.io/badge/open%20in-colab-d4d9d3?style=for-the-badge&labelColor=101210&logo=googlecolab&logoColor=ef6b39" alt="Open in Colab" /></a>
</p>

<br>

notecharts draws interactive charts from pandas and polars DataFrames, in Jupyter, VS Code and Colab. One line gives you a chart with its title, legend and spacing already worked out. Every detail after that is a setting you can see and change.

```python
import pandas as pd
from notecharts import bar

sales = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "online": [42, 48, 55, 61, 70, 82],
    "in store": [58, 54, 57, 52, 50, 49],
})
bar(sales, x="month", y=["online", "in store"], stack=True, title="Sales by channel")
```

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/readme/sales.svg?raw=true" alt="A stacked bar chart of online and in-store sales from January to June" width="80%" />
</p>

In the notebook, the chart shows values on hover and zooms with the mouse wheel.

## <img src="https://api.iconify.design/lucide/download.svg?color=%23ef6b39" width="20" height="20">&nbsp; Install

```bash
pip install notecharts
```

It needs Python 3.10 or later, and works in Jupyter, JupyterLab, VS Code and Colab.

## <img src="https://api.iconify.design/lucide/table.svg?color=%23ef6b39" width="20" height="20">&nbsp; Draw a DataFrame

There are eight templates: `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar`. Each takes a DataFrame and column names. `group=` splits the data by a column, and `facet=` draws one small chart per value.

Templates draw your data as it is and never aggregate it. If a month appears twice, `bar` raises an error and shows the `groupby` you need.

If you already use `df.plot`, you can keep using it:

```python
pd.options.plotting.backend = "notecharts"
sales.plot.line(x="month")
```

## <img src="https://api.iconify.design/lucide/palette.svg?color=%23ef6b39" width="20" height="20">&nbsp; Choose a look

A look sets the fonts, colours, spacing and axes. There are nine: `light` (the default), `dark`, `editorial`, `academic`, `ink`, `ink-dark`, `studio`, `echarts` and `echarts-dark`.

```python
from notecharts import line

line(sales, x="month", y=["online", "in store"], theme="editorial")
```

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/readme/look-light.svg?raw=true" alt="The sales lines in the light look" width="49%" />
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/readme/look-dark.svg?raw=true" alt="The sales lines in the dark look" width="49%" />
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/readme/look-editorial.svg?raw=true" alt="The sales lines in the editorial look, with a serif title" width="49%" />
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/readme/look-ink.svg?raw=true" alt="The sales lines in the ink look, in greys" width="49%" />
</p>

`set_defaults(theme="dark")` sets it for every chart in the notebook. `palette=` changes the colours, by name from 185 palettes or as a list of your own.

## <img src="https://api.iconify.design/lucide/sliders-horizontal.svg?color=%23ef6b39" width="20" height="20">&nbsp; Change anything

notecharts draws with [Apache ECharts](https://echarts.apache.org), and a chart is a dict of ECharts options. `to_python()` prints that dict, so you can see what the template made:

```python
chart = bar(sales, x="month", y="online")
chart.to_python()
```

To change part of it, pass `options=` with the keys you want. They are merged into the chart's own, and a `"series"` dict applies to every series:

```python
bar(sales, x="month", y="online", options={
    "yAxis": {"name": "orders"},
    "series": {"label": {"show": True}},
})
```

Option names come from the [ECharts option reference](https://echarts.apache.org/en/option.html), which lists everything you can set. Your editor completes them, and notecharts warns about misspelt ones.

For a chart no template draws, such as a gauge, a sankey or a map, write the options yourself with `Chart`. DataFrames, arrays and dates can go wherever ECharts expects data.

```python
from notecharts import Chart

Chart({
    "series": [{
        "type": "gauge",
        "progress": {"show": True},
        "detail": {"formatter": "{value}%"},
        "data": [{"value": 72, "name": "Uptime"}],
    }],
})
```

If you already know ECharts, options from its docs work as written, and `from_js()` converts a JavaScript example into Python.

## <img src="https://api.iconify.design/lucide/save.svg?color=%23ef6b39" width="20" height="20">&nbsp; Save it

```python
chart.save("sales.png")    # or .jpeg, .svg, .html
chart.save("sales.gif")    # or .mp4, .webp; needs pip install "notecharts[video]"
```

A saved HTML page works offline. A GIF or video records the chart's animation.

## <img src="https://api.iconify.design/lucide/images.svg?color=%23ef6b39" width="20" height="20">&nbsp; Examples

These charts were written as ECharts options, with more care than a template takes. Each one is a notebook in [examples](https://github.com/dmunish/notecharts/tree/main/examples); click one to see its code.

<p align="center">
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/seattle-day-by-day.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/seattle-day-by-day.svg?raw=true" alt="A year of Seattle weather as a ring of daily temperature bars" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/seats-in-parliament.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/seats-in-parliament.svg?raw=true" alt="A parliament chart, one dot per seat" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/fuel-economy-ridges.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/fuel-economy-ridges.svg?raw=true" alt="A ridgeline of fuel economy by model year" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/neon-donut.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/neon-donut.svg?raw=true" alt="A glowing donut of a conservation fund, split five ways" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/traffic-in-layers.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/traffic-in-layers.svg?raw=true" alt="Stacked areas of server traffic with annotated peaks" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/where-the-money-goes.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/where-the-money-goes.svg?raw=true" alt="A sankey of where $100 of revenue goes" width="49%" /></a>
</p>

## <img src="https://api.iconify.design/lucide/info.svg?color=%23ef6b39" width="20" height="20">&nbsp; Good to know

- **Pre-1.0:** the API may still change, so pin the version in code you keep.
- **Internet:** notebook charts load ECharts and fonts from the web, so a chart's first render needs a connection.
- **Images and videos** are rendered by a Chromium-based browser that notecharts finds on its own. Where there is none, as on Colab or a server, run `notecharts.install_browser()` once.
- **Agents:** [`skills/notecharts`](skills/notecharts/SKILL.md) teaches coding agents to make charts with notecharts. Install it with `npx skills add dmunish/notecharts`.
- **The name** is said *note-charts*, or *not-echarts*.

## <img src="https://api.iconify.design/lucide/book-open.svg?color=%23ef6b39" width="20" height="20">&nbsp; Documentation

The guides and the full reference are at [dmunish.github.io/notecharts](https://dmunish.github.io/notecharts/). In a notebook, `help(bar)` or Shift-Tab shows the same reference.

## <img src="https://api.iconify.design/lucide/scale.svg?color=%23ef6b39" width="20" height="20">&nbsp; License

notecharts is released under the [MIT License](https://github.com/dmunish/notecharts/blob/main/LICENSE). It renders with [Apache ECharts](https://echarts.apache.org), licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). Apache ECharts, ECharts, Apache, the Apache feather and the Apache ECharts logo are trademarks of the Apache Software Foundation.

<p align="center">
  <sub>Made with &nbsp;<sub><img src="https://api.iconify.design/lucide/heart.svg?color=%23ef6b39" width="14" height="14"></sub>&nbsp; by dmunish</sub>
</p>
