from __future__ import annotations

from ..option import Option
from . import _style
from ._base import PaletteSpec, Template, colors, columns, named_series


class Bar(Template):
    """Bar chart of one or more series over categories.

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
        series = [
            {'type': 'bar', 'name': name, 'data': data,
             'itemStyle': {'borderRadius': [4, 4, 0, 0]}, **_style.ANIMATION}
            for name, data in named_series(y)
        ]
        base = {
            'xAxis': _style.category_axis(x),
            'yAxis': _style.VALUE_AXIS,
            'tooltip': {**_style.TOOLTIP, 'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
            'toolbox': _style.toolbox(title, magicType={
                'type': ['line', 'stack'],
                'option': {'line': {'symbolSize': 10, 'lineStyle': {'width': 3}}},
            }),
            'dataZoom': {'type': 'inside'},
            'legend': _style.LEGEND,
            'grid': _style.GRID,
            'series': series,
        }
        super().__init__(base, title=title, font=font, colors=colors(palette, len(series)),
                         options=options, width=width, height=height, renderer=renderer,
                         theme=theme, **kwargs)
