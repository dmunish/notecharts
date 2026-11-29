from __future__ import annotations

from ..option import Option
from . import _style
from ._base import PaletteSpec, Template, colors, columns, named_series, shade


class Line(Template):
    """Smooth line chart of one or more series over categories; dark themes add a soft area fill.

    Args:
        x: Category labels, or a column name when *dataframe* is given.
        y: ``{"series name": values}`` or one list of values; with *dataframe*,
            ``{"series name": column}`` or one column name.
        title: Chart title.
        palette: A palette name, colours, or ``PaletteOptions``.
        options: ECharts options deep-merged over the defaults; a ``"series"`` dict
            applies to every series.
        dataframe: A pandas DataFrame to read *x* and *y* from.
        font: Font family, loaded from Google Fonts.
        width, height, renderer, theme, **kwargs: As for ``Chart``.
    """

    def __init__(self, x, y, title: str | None = None, palette: PaletteSpec = None,
                 width='99%', height='500px', renderer='canvas', theme='light',
                 options: Option | None = None, dataframe=None, font: str | None = None, **kwargs):
        if dataframe is not None:
            x, y = dataframe[x], columns(dataframe, y)
        pairs = named_series(y)
        palette_colors = colors(palette, len(pairs))
        series = []
        for i, (name, data) in enumerate(pairs):
            line = {'type': 'line', 'name': name, 'data': data, 'smooth': True, 'symbol': 'circle',
                    'symbolSize': 8, 'lineStyle': {'width': 3}, **_style.ANIMATION}
            if palette_colors and theme == 'dark':
                color = palette_colors[i]
                line['areaStyle'] = {'opacity': 0.5, 'color': _style.gradient(
                    shade(color, alpha=0.7), shade(color, alpha=0.0))}
            series.append(line)
        base = {
            'xAxis': _style.category_axis(x),
            'yAxis': _style.VALUE_AXIS,
            'tooltip': {**_style.TOOLTIP, 'trigger': 'axis'},
            'toolbox': _style.toolbox(title, magicType={'type': ['bar', 'stack']}),
            'dataZoom': {'type': 'inside'},
            'legend': _style.LEGEND,
            'grid': _style.GRID,
            'series': series,
        }
        super().__init__(base, title=title, font=font, colors=palette_colors, options=options,
                         width=width, height=height, renderer=renderer, theme=theme, **kwargs)
