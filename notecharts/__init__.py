"""Apache ECharts in Jupyter, VS Code and Colab, written exactly as in the ECharts docs."""

from .chart import Chart
from .js import JSCode
from .option import Option
from .palette import browse_palettes, gradient, palette
from .templates import bar, boxplot, heatmap, histogram, line, pie, radar, scatter

__version__ = "0.6.0"
__all__ = [
    "Chart", "JSCode", "Option",
    "palette", "gradient", "browse_palettes",
    "bar", "line", "scatter", "histogram", "boxplot", "heatmap", "pie", "radar",
]
