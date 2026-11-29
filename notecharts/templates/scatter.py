from __future__ import annotations

from ..option import Option
from . import _style
from ._base import PaletteSpec, Template, colors


class Scatter(Template):
    """Scatter plot; 3D when *z* is given.

    Args:
        x, y, z: Coordinates, or column names when *dataframe* is given. *z* is optional.
        title: Chart title.
        palette: A palette name, colours, or ``PaletteOptions``.
        options: ECharts options deep-merged over the defaults; a ``"series"`` dict
            applies to every series.
        dataframe: A pandas DataFrame to read the coordinates from.
        font: Font family, loaded from Google Fonts.
        width, height, renderer, theme, **kwargs: As for ``Chart``.
    """

    def __init__(self, x, y, z=None, title: str | None = None, palette: PaletteSpec = None,
                 width='99%', height='500px', renderer='canvas', theme='light',
                 options: Option | None = None, dataframe=None, font: str | None = None, **kwargs):
        axes = [x, y] if z is None else [x, y, z]
        if dataframe is not None:
            axes = [dataframe[column] for column in axes]
        axes = [list(values) for values in axes]
        is_3d = z is not None
        series = {'type': 'scatter3D' if is_3d else 'scatter', 'name': 'data',
                  'data': [list(point) for point in zip(*axes)], 'symbolSize': 10, **_style.ANIMATION}
        base = {
            'tooltip': {**_style.TOOLTIP, 'trigger': 'item'},
            'toolbox': _style.toolbox(title),
            'series': [series],
        }
        if is_3d:
            base |= {'grid3D': {'boxWidth': 100, 'boxDepth': 100, 'boxHeight': 100},
                     'xAxis3D': {'type': 'value'}, 'yAxis3D': {'type': 'value'}, 'zAxis3D': {'type': 'value'}}
        else:
            base |= {'xAxis': _style.VALUE_AXIS, 'yAxis': _style.VALUE_AXIS,
                     'grid': {**_style.GRID, 'top': '15%', 'bottom': '15%'}}
        super().__init__(base, title=title, font=font, colors=colors(palette, 1), options=options,
                         width=width, height=height, renderer=renderer, theme=theme, **kwargs)
