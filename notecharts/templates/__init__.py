"""Charts made from a DataFrame in one call: bar, line, scatter, histogram, boxplot, heatmap, pie
and radar. Each builds ordinary ECharts options, which chart.options shows, to read and adapt."""

from ._cartesian import bar, line
from ._distribution import boxplot, histogram
from ._heatmap import heatmap
from ._pie import pie
from ._radar import radar
from ._scatter import scatter

__all__ = ['bar', 'line', 'scatter', 'histogram', 'boxplot', 'heatmap', 'pie', 'radar']
