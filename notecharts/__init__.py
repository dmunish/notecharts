"""Apache ECharts in Jupyter, VS Code and Colab, written exactly as in the ECharts docs."""

from importlib.metadata import version as _version

from ._export import install_browser
from .chart import Chart
from .js import JS
from .option import Option
from .palette import browse_palettes, gradient, palette
from .templates import bar, boxplot, heatmap, histogram, line, pie, radar, scatter

__version__ = _version(__name__)
__all__ = [
    "Chart", "JS", "Option",
    "palette", "gradient", "browse_palettes", "install_browser",
    "bar", "line", "scatter", "histogram", "boxplot", "heatmap", "pie", "radar",
]
