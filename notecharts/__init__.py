"""Apache ECharts in Jupyter, VS Code and Colab, written as in the ECharts docs.

```python
import notecharts as nc
nc.bar(df, x="day", y="sales")
```

There are two ways to make a chart:

- A template draws a DataFrame in one call: bar, line, scatter,
  histogram, boxplot, heatmap, pie and radar.
- Chart(options) draws ECharts options written as a Python dict,
  exactly as the ECharts docs write them in JavaScript. DataFrames,
  arrays, dates and GeoJSON go straight into them.

Both give a Chart, which shows itself as a cell's last expression. Its
options are plain ECharts: edit them in place, or see a template's as
code with chart.to_python().

- Looks: theme= picks one of nine; theme() adjusts one, and
  set_defaults() sets the look and size of every chart after it.
- Colour: palette() and gradient() return colours for any colour
  option, and browse_palettes() shows all 185 palettes.
- Files: chart.save("chart.png") writes an image, a video (".mp4",
  ".gif", ".webp") or an offline page (".html"). install_browser() gets
  a browser for exports where there is none, such as on Colab.
- Code: chart.to_js() writes a chart as JavaScript for ECharts itself,
  and from_js() turns an ECharts example into Python. JS("...") puts a
  JavaScript function, such as a formatter, into options.
- Interaction: chart.widget() is a live chart that Python can redraw
  and read clicks from.

Guides and the full reference: https://dmunish.github.io/notecharts/docs

Examples:
    >>> import notecharts as nc
    >>> nc.bar(x=["Mon", "Tue", "Wed"], y=[150, 230, 224], title="Visits")
    >>> nc.Chart({
    ...     "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]},
    ...     "yAxis": {},
    ...     "series": [{"type": "line", "data": [150, 230, 224]}],
    ... })
"""

from importlib.metadata import version as _version

from ._code import from_js
from ._browser import install_browser
from ._typos import OptionWarning
from .chart import Chart, set_defaults
from .js import JS
from .option import Option
from .palette import browse_palettes, gradient, palette
from .templates import bar, boxplot, heatmap, histogram, line, pie, radar, scatter
from .themes import theme

__version__ = _version(__name__)
__all__ = [
    "Chart", "JS", "Option", "OptionWarning",
    "theme", "set_defaults", "from_js", "palette", "gradient", "browse_palettes", "install_browser",
    "bar", "line", "scatter", "histogram", "boxplot", "heatmap", "pie", "radar",
]
