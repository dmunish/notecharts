"""Apache ECharts in Jupyter, VS Code and Colab, with options written exactly as in the ECharts docs.

Two ways to make a chart:

- Chart(options) draws ECharts options written as a Python dict, as the option reference
  (https://echarts.apache.org/en/option.html) and the examples gallery write them in
  JavaScript. DataFrames, arrays, dates and GeoJSON can go straight into them.
- bar, line, scatter, histogram, boxplot, heatmap, pie and radar draw a DataFrame in one call,
  and build ordinary options that chart.options shows, to read and adapt.

Colour: palette() and gradient() return colours for any colour option; browse_palettes() shows
the 185 palettes. theme() adjusts a look, its font, colours or any key, for theme=.
chart.with_options() returns a copy of a chart with options merged in or settings changed, and
set_defaults() sets the size and look of every chart after it.

Code: chart.to_python() shows the options a template built as a Chart() call to edit,
chart.to_js() the chart as JavaScript for ECharts itself, and from_js() turns an ECharts example
in JavaScript into Python. JS("...") puts a JavaScript function, such as a formatter, into options.

A chart shows itself as a cell's last expression. chart.save("chart.png") writes an image,
a video (".mp4", ".gif", ".webp") or an offline web page (".html"); install_browser() gets a
browser for exports on machines without one, such as Colab.

Examples:
    >>> import notecharts as nc
    >>> nc.Chart({"xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]}, "yAxis": {},
    ...           "series": [{"type": "line", "data": [150, 230, 224]}]})
    >>> nc.bar(x=["Mon", "Tue", "Wed"], y=[150, 230, 224], title="Visits")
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
