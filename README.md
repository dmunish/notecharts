<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/main/assets/logo.svg?raw=true" alt="notecharts" width="100%" />
</p>

<p align="center">
  <b>Interactive charts for Python notebooks, designed before you touch them.</b>
</p>

<p align="center">
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/pypi/v/notecharts?style=for-the-badge&labelColor=042632&color=026582&label=pypi&logo=pypi&logoColor=71c5a2" alt="PyPI" /></a>
  <a href="https://pypi.org/project/notecharts"><img src="https://img.shields.io/badge/python-3.10%2B-026582?style=for-the-badge&labelColor=042632&logo=python&logoColor=71c5a2" alt="Python 3.10+" /></a>
  <a href="https://echarts.apache.org"><img src="https://img.shields.io/badge/echarts-6-026582?style=for-the-badge&labelColor=042632&logo=apacheecharts&logoColor=71c5a2" alt="Apache ECharts 6" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-026582?style=for-the-badge&labelColor=042632" alt="MIT License" /></a>
  <a href="https://colab.research.google.com/drive/16kv-MJ4yuTcnSDQelMJm8QyDiaHJuEFz"><img src="https://img.shields.io/badge/open%20in-colab-d1f0a9?style=for-the-badge&labelColor=042632&logo=googlecolab&logoColor=d1f0a9" alt="Open in Colab" /></a>
</p>

<br>

notecharts brings [Apache ECharts](https://echarts.apache.org) to Jupyter, VS Code and Colab. Turn a DataFrame into a finished chart in one line, or write any ECharts option exactly as the ECharts docs do, and notecharts handles the data, the fonts, the looks and the exports.

<p align="center">
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/seattle-day-by-day.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/seattle-day-by-day.svg?raw=true" alt="A year of Seattle weather as a ring of daily temperature bars" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/seats-in-parliament.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/seats-in-parliament.svg?raw=true" alt="A parliament chart, one dot per seat" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/fuel-economy-ridges.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/fuel-economy-ridges.svg?raw=true" alt="A ridgeline of fuel economy by model year" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/dependency-network.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/dependency-network.svg?raw=true" alt="A network of the Python data stack's dependencies" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/traffic-in-layers.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/traffic-in-layers.svg?raw=true" alt="Stacked areas of server traffic with annotated peaks" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/main/examples/hours-of-daylight.ipynb"><img src="https://github.com/dmunish/notecharts/blob/main/assets/gallery/hours-of-daylight.svg?raw=true" alt="Hours of daylight in Edinburgh across a year" width="49%" /></a>
</p>

<p align="center"><sub>Every chart above is a notebook in <a href="https://github.com/dmunish/notecharts/tree/main/examples">examples</a>; click one for its code.</sub></p>

## <img src="https://api.iconify.design/lucide/sparkles.svg?color=%2314969a" width="20" height="20">&nbsp; Why notecharts

plotly express, Altair and Bokeh already make good charts quickly. notecharts is for when you want what Apache ECharts does best, without leaving Python.

<table width="100%">
  <tr>
    <td width="33%" valign="top">
      <h3><img src="https://api.iconify.design/lucide/palette.svg?color=%2314969a" width="18" height="18">&nbsp; Designed, not defaulted</h3>
      <p>Nine looks, from clean light and dark to editorial, academic and ink, each with its own type, spacing, axes and colour. Titles and legends are fitted to every chart, and 185 palettes are one name away.</p>
    </td>
    <td width="33%" valign="top">
      <h3><img src="https://api.iconify.design/lucide/blocks.svg?color=%2314969a" width="18" height="18">&nbsp; All of ECharts</h3>
      <p>Sankeys, networks, calendars, maps, polar bars and 3D, with animation throughout. Options are ECharts' own, so every example in its gallery runs here unchanged, and <code>from_js()</code> converts one for you.</p>
    </td>
    <td width="33%" valign="top">
      <h3><img src="https://api.iconify.design/lucide/feather.svg?color=%2314969a" width="18" height="18">&nbsp; Light in the notebook</h3>
      <p>Data travels compressed and ECharts loads once per page, so a simple chart adds about 12 KB to a notebook. Exports to PNG, SVG, GIF and MP4 use a browser you already have.</p>
    </td>
  </tr>
</table>

## <img src="https://api.iconify.design/lucide/code-xml.svg?color=%2314969a" width="20" height="20">&nbsp; Quickstart

```bash
pip install notecharts
```

**From a DataFrame.** Templates turn tidy data into a chart in one line: `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar`, with `group=`, `stack=` and `facet=` for small multiples.

```python
import pandas as pd
from notecharts import bar

sales = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "online": [42, 48, 55, 61, 70, 82],
    "in store": [58, 54, 57, 52, 50, 49],
})
bar(sales, x="month", y=["online", "in store"], stack=True, theme="editorial")
```

**From pandas.** Make notecharts pandas' plotting backend, and `df.plot` draws with it.

```python
pd.options.plotting.backend = "notecharts"
sales.plot.area(x="month", title="Sales")
```

**From the ECharts docs.** Any option from the [ECharts reference](https://echarts.apache.org/en/option.html) or [gallery](https://echarts.apache.org/examples/en/index.html) works as a dict, with DataFrames, arrays and dates wherever ECharts expects data.

```python
from notecharts import Chart

Chart({
    "series": [{
        "type": "gauge",
        "progress": {"show": True},
        "detail": {"formatter": "{value}%"},
        "data": [{"value": 72, "name": "Uptime"}],
    }],
}, theme="dark")
```

**Out of the notebook.** Save any chart as an image, a video of its animation, or a page that works offline.

```python
chart = bar(sales, x="month", y="online")
chart.save("sales.svg")    # or .png, .jpeg, .html
chart.save("sales.gif")    # or .mp4, .webp; pip install "notecharts[video]"
```

## <img src="https://api.iconify.design/lucide/box.svg?color=%2314969a" width="20" height="20">&nbsp; Features

**Charts**
- Every ECharts series, component and option, ECharts-GL's 3D included
- Eight templates that turn DataFrames into plain, readable options
- `facet=` for small multiples on shared axes
- GeoJSON and GeoDataFrames as maps, with no registration step

**Looks**
- Nine looks: `light`, `dark`, `editorial`, `academic`, `ink`, `ink-dark`, `studio`, `echarts`, `echarts-dark`
- `theme()` to change a look's font or colours, and any theme from the ECharts Theme Builder
- 185 palettes as colour lists or gradients, with `browse_palettes()` to pick one
- Any Google Font, loaded on demand

**Workflow**
- pandas and polars DataFrames, numpy arrays and dates straight into options
- A pandas plotting backend for `df.plot`
- `to_python()` and `to_js()` to print a chart as code; `from_js()` to bring JavaScript examples in
- Autocomplete and hover docs for every option key, and warnings for misspelt ones
- A live widget that animates to new options and reports clicks (`notecharts[widget]`)

**Output**
- Jupyter, JupyterLab, VS Code and Colab
- PNG, JPEG and SVG with embedded fonts; GIF, MP4 and WebP of a chart's animation
- Standalone HTML pages that work offline

## <img src="https://api.iconify.design/lucide/bot.svg?color=%2314969a" width="20" height="20">&nbsp; Agent skill

[`skills/notecharts`](skills/notecharts/SKILL.md) teaches AI coding agents such as Claude Code to use notecharts well: which chart fits the question, how to label it, which look suits it, and what to check before showing it. Copy the folder into your agent's skills directory (for Claude Code, `.claude/skills/`).

## <img src="https://api.iconify.design/lucide/book-open.svg?color=%2314969a" width="20" height="20">&nbsp; Documentation

A documentation site is on its way. Until then, every function documents itself in the notebook (`help(bar)`, or Shift-Tab in Jupyter), and the [examples](https://github.com/dmunish/notecharts/tree/main/examples) show complete charts end to end.

## <img src="https://api.iconify.design/lucide/info.svg?color=%2314969a" width="20" height="20">&nbsp; Good to know

- **Connectivity:** notebook charts load ECharts from jsDelivr and fonts from Google Fonts, so the first render needs internet. Exports and saved pages cache them and work offline after that. Set `NOTECHARTS_OFFLINE=1` to embed them in every chart instead (about 2 MB each).
- **Exports** render in a headless Chromium-based browser that notecharts finds by itself. Where there's none, as on Colab or a server, run `notecharts.install_browser()` once.
- **`JS`** puts raw JavaScript into a chart, for formatters and custom logic. Only pass code you trust.
- **The name** is said *note-charts*, or *not-echarts*.

## <img src="https://api.iconify.design/lucide/scale.svg?color=%2314969a" width="20" height="20">&nbsp; License

notecharts is released under the [MIT License](https://github.com/dmunish/notecharts/blob/main/LICENSE). It renders with [Apache ECharts](https://echarts.apache.org), licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). Apache ECharts, ECharts, Apache, the Apache feather and the Apache ECharts logo are trademarks of the Apache Software Foundation.

Featured on [Awesome README](https://github.com/matiassingers/awesome-readme).

<p align="center">
  <sub>Made with &nbsp;<sub><img src="https://api.iconify.design/lucide/heart.svg?color=%2314969a" width="14" height="14"></sub>&nbsp; by dmunish</sub>
</p>
