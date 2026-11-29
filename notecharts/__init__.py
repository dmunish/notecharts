"""Apache ECharts in Jupyter, VS Code and Colab, written exactly as in the ECharts docs."""

from .chart import Chart
from .js import JSCode
from .option import Option
from .palette import Palette, PaletteBrowser
from .templates import Bar, Line, Pie, Radar, Scatter

__version__ = "0.5.2"
__all__ = ["Chart", "JSCode", "Palette", "PaletteBrowser", "Option", "Bar", "Line", "Scatter", "Radar", "Pie"]
