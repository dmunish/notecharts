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

## notecharts: Interactive charts for Python

notecharts is a Python charting library built on [Apache ECharts](https://echarts.apache.org). Draw a DataFrame with a template, or write any ECharts chart as a Python dict. It works in notebooks, scripts and web pages. Key features are:

- **DataFrames**: pass pandas or polars directly, or use `df.plot`
- **Templates**: bar, line, scatter, histogram, boxplot, heatmap, pie and radar
- **Full ECharts**: maps, networks, sankeys, 3D and every other chart type
- **Interactive**: hover, zoom and animation built in
- **Export**: PNG, JPEG, SVG, PDF, GIF, MP4, WebP and offline HTML

To learn more, read the [docs](https://dmunish.github.io/notecharts/) or install the [skill](https://github.com/dmunish/notecharts/tree/dev/skills/notecharts) in your coding agent.

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/cards/rendering.svg?raw=true" alt="Fast rendering: draw a million points in one interactive chart" width="32%" />
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/cards/compression.svg?raw=true" alt="Automatic compression: data takes 2 to 50 times less space in notebooks" width="32%" />
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/cards/looks.svg?raw=true" alt="Designed looks: built-in templates, palettes and themes" width="32%" />
</p>

## <img src="https://api.iconify.design/lucide/circle-help.svg?color=%233f4cff" width="20" height="20">&nbsp; Why notecharts?

Python has good charting libraries already. notecharts is for when you want an interactive chart that looks good without much setup, and room to change anything later.

| | Better at | What notecharts does differently |
|---|---|---|
| [matplotlib](https://matplotlib.org) | Static figures, with control over every mark | Hover, zoom and animation from the start, with the layout done for you |
| [Plotly](https://plotly.com/python/) | Dashboards with Dash, and scientific charts | Nine looks that set the whole style, and charts that save as video |
| [Altair](https://altair-viz.github.io) | Exploring statistics, with charts that filter each other | Networks, sankeys and 3D, and no 5,000-row limit to raise first |
| [pyecharts](https://github.com/pyecharts/pyecharts) | Building ECharts from Python classes | DataFrames go straight in, and ECharts' own option names are kept |

You don't need to know ECharts to start. If you do know it, everything you know still applies.

## <img src="https://api.iconify.design/lucide/images.svg?color=%233f4cff" width="20" height="20">&nbsp; Examples

<p align="center">
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/hourglass.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/hourglass.jpg?raw=true" alt="About a thousand fine lines drawn through one glowing knot, teal in the middle and blue towards the ends, small on the left and tall on the right" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/force-directed-graph.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/force-directed-graph.jpg?raw=true" alt="The characters of Les Misérables as a network, coloured by group from blue through teal to white" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/geo.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/geo.jpg?raw=true" alt="Hong Kong's districts coloured by population density, darkest where fewest people live and white in Kowloon" width="49%" /></a>
  <a href="https://github.com/dmunish/notecharts/blob/dev/examples/scatter-3D.ipynb"><img src="https://github.com/dmunish/notecharts/blob/dev/assets/gallery/scatter-3D.jpg?raw=true" alt="A cube of 69,000 points in 3D, coloured by a smooth noise field from blue to teal" width="49%" /></a>
</p>

<p align="center">
  <sub>Click a picture to open the notebook that draws it. There are more in <a href="https://github.com/dmunish/notecharts/tree/dev/examples">examples</a>.</sub>
</p>

## <img src="https://api.iconify.design/lucide/rocket.svg?color=%233f4cff" width="20" height="20">&nbsp; Quickstart

### Install

```bash
pip install notecharts
```

### Draw a DataFrame

Give a template your data and the columns to draw. `options=` changes anything else, here the colour of the bars above and below zero:

```python
import pandas as pd
from notecharts import bar

data = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data"
temperature = pd.read_csv(f"{data}/global-temp.csv")

bar(temperature, x="year", y="temp", title="Global temperature against the 1951–1980 average, °C",
    theme="dark", options={
        "visualMap": {
            "show": False,
            "pieces": [
                {"lt": 0, "color": "#3f4cff"},
                {"gte": 0, "color": "#5ef2c2"}
            ]
        }
    }).show()
```

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/readme/temperature.svg?raw=true" alt="Bars of global temperature for each year from 1880 to 2023, at or below the 1951–1980 average until 1939 and above it every year since 1977" width="100%" />
</p>

### Draw anything else

For a chart no template draws, describe it with ECharts options in a Python dict. A DataFrame can go straight in:

```python
from notecharts import Chart

weather = pd.read_csv(f"{data}/seattle-weather.csv", usecols=["date", "temp_max"])

Chart({
    "title": {
        "text": "Daily highs in Seattle, °C"
    },
    "dataset": {
        "source": weather
    },
    "calendar": {
        "range": "2015",
        "top": 90,
        "bottom": 20,
        "left": 60,
        "right": 20,
        "yearLabel": {
            "show": False
        }
    },
    "visualMap": {
        "max": 35,
        "orient": "horizontal",
        "top": 10,
        "right": 20,
        "inRange": {
            "color": ["#1a1b63", "#3f4cff", "#5ef2c2", "#ffffff"]
        }
    },
    "series": {
        "type": "heatmap",
        "coordinateSystem": "calendar"
    }
}, theme="dark", height=260).show()
```

<p align="center">
  <img src="https://github.com/dmunish/notecharts/blob/dev/assets/readme/calendar.svg?raw=true" alt="A calendar of 2015 with a square for each day, coloured by its highest temperature: dark blue in winter, through teal, to white in July and August" width="100%" />
</p>

The [ECharts gallery](https://echarts.apache.org/examples/en/index.html) is a good place to find a starting point. Its examples are in JavaScript, and `from_js()` turns them into Python.

### Show and save

`show()` draws the chart under the cell in a notebook, and opens it in your browser from a script. In a notebook you can leave it out when the chart is the cell's last line. `save()` picks the format from the file's ending:

```python
chart = bar(temperature, x="year", y="temp")
chart.show()
chart.save("temperature.png")    # or .jpeg, .svg, .pdf, .html
chart.save("temperature.gif")    # or .mp4, .webp; needs pip install "notecharts[video]"
```

## <img src="https://api.iconify.design/lucide/info.svg?color=%233f4cff" width="20" height="20">&nbsp; Good to know

- **Version:** notecharts needs Python 3.10 or newer. It is pre-1.0, so pin the version in code you keep.
- **Internet:** charts load ECharts and fonts from the web when drawn. Saved HTML pages work offline.
- **Exports:** images and videos are drawn by Chrome, Edge or a similar browser. On Colab or a server, run `notecharts.install_browser()` once.
- **Help:** to report a bug or ask for something, [open an issue](https://github.com/dmunish/notecharts/issues).
- **Name:** say *note-charts*, or *not-echarts*.

## <img src="https://api.iconify.design/lucide/file-text.svg?color=%233f4cff" width="20" height="20">&nbsp; License

notecharts is released under the [MIT License](https://github.com/dmunish/notecharts/blob/main/LICENSE). [Apache ECharts](https://echarts.apache.org) is licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). Apache ECharts, ECharts, Apache, the Apache feather and the Apache ECharts logo are trademarks of the Apache Software Foundation, which has no part in notecharts.

<p align="center">
  <sub>Made with &nbsp;<sub><img src="https://api.iconify.design/lucide/heart.svg?color=%233f4cff" width="14" height="14"></sub>&nbsp; by dmunish</sub>
</p>
