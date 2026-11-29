from __future__ import annotations

from ..option import Option
from . import _style
from ._base import PaletteSpec, Template, colors, shade


class Pie(Template):
    """Pie chart with gradient slices (and a glow on dark themes).

    Args:
        data: ``{"name": value}``, or a pandas DataFrame read via *name* and *value*.
        name: Slice names, or the DataFrame column holding them. Defaults to "Item i".
        value: Slice values, or the DataFrame column holding them.
        title: Chart title.
        palette: A palette name, colours, or ``PaletteOptions``.
        options: ECharts options deep-merged over the defaults; a ``"series"`` dict
            applies to every series.
        font: Font family, loaded from Google Fonts.
        width, height, renderer, theme, **kwargs: As for ``Chart``.
    """

    def __init__(self, data=None, name=None, value=None, title: str | None = None,
                 palette: PaletteSpec = None, width='99%', height='500px', renderer='canvas',
                 theme='light', options: Option | None = None, font: str | None = None, **kwargs):
        if isinstance(data, dict):
            name, value = list(data), list(data.values())
        elif data is not None:
            name, value = (data[name] if name else None), data[value]
        value = list(value)
        names = [str(n) for n in name] if name is not None else [f'Item {i}' for i in range(len(value))]

        slices = [{'name': n, 'value': v, 'itemStyle': {'borderRadius': 10}} for n, v in zip(names, value)]
        legend = [{'name': n} for n in names]
        dark = theme == 'dark'
        for item, legend_item, color in zip(slices, legend, colors(palette, len(slices)) or []):
            light_end = shade(color, value='+0.3' if dark else '+0.7')
            dark_end = shade(color, value='-0.3', saturation='-0.1') if dark else shade(color, saturation='-0.1')
            item['itemStyle']['color'] = _style.gradient(light_end, dark_end, diagonal=True)
            item['labelLine'] = {'lineStyle': {'width': 2, 'color': light_end}}
            legend_item['itemStyle'] = {'color': light_end}
            if dark:
                item['itemStyle'] |= {'shadowBlur': 25, 'shadowColor': shade(color, value='-0.2', alpha=0.8)}

        base = {
            'tooltip': {**_style.TOOLTIP, 'trigger': 'item', 'formatter': '{b} : {c} ({d}%)',
                        'textStyle': {'fontSize': 14}},
            'legend': {**_style.LEGEND, 'data': legend, 'bottom': '5%', 'itemGap': 20},
            'toolbox': _style.toolbox(title),
            'series': [{'type': 'pie', 'name': title or 'Data Proportion', 'radius': '60%',
                        'center': ['50%', '50%' if title else '45%'], 'data': slices, **_style.ANIMATION}],
        }
        super().__init__(base, title=title, font=font, colors=None, options=options,
                         width=width, height=height, renderer=renderer, theme=theme, **kwargs)
