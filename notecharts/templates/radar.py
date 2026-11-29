from __future__ import annotations

from ..js import JSCode, to_json
from ..option import Option
from . import _style
from ._base import PaletteSpec, Template, colors, shade


class Radar(Template):
    """Radar chart with one polygon per series.

    Args:
        data: ``{"series name": [value per axis]}``, or a pandas DataFrame with one row per
            series and one column per axis.
        axes: Axis names, or dicts like ``{"name": "Speed", "max": 120}``. Inferred from a
            DataFrame's columns (all except *series_col*, or the first column).
        series_col: DataFrame column naming each series; defaults to "Series 1", "Series 2", ...
        max_values: Axis maximums: one number, a list aligned with *axes*, or
            ``{"axis": max}``. Defaults to 110% of the DataFrame column's maximum, else 100.
        title: Chart title.
        palette: A palette name, colours, or ``PaletteOptions``.
        options: ECharts options deep-merged over the defaults; a ``"series"`` dict
            applies to every series.
        font: Font family, loaded from Google Fonts.
        width, height, renderer, theme, **kwargs: As for ``Chart``.
    """

    def __init__(self, data=None, axes=None, series_col: str | None = None, max_values=None,
                 title: str | None = None, palette: PaletteSpec = None, width='99%',
                 height='500px', renderer='canvas', theme='light', font: str | None = None,
                 options: Option | None = None, **kwargs):
        if hasattr(data, 'columns'):  # DataFrame: one row per series
            label = series_col or data.columns[0]
            axes = axes or [c for c in data.columns if c != label]
            records = data.to_dict('records')
            named = [(str(r[series_col]) if series_col else f'Series {i + 1}', [r[a] for a in axes])
                     for i, r in enumerate(records)]
        else:
            axes, named = axes or [], [(str(k), v) for k, v in (data or {}).items()]
        indicators = _indicators(axes, max_values, data if hasattr(data, 'columns') else None)

        dark = theme == 'dark'
        palette_colors = colors(palette, len(named))
        series = []
        for i, (name, values) in enumerate(named):
            entry = {
                'type': 'radar', 'name': name, 'data': [{'name': name, 'value': values}],
                'symbol': 'circle', 'symbolSize': 10, 'itemStyle': {'opacity': 0},
                'emphasis': {'focus': 'series', 'lineStyle': {'width': 3, 'opacity': 1},
                             'itemStyle': {'opacity': 1}, 'areaStyle': {'opacity': 1.0 if dark else 0.5}},
                'blur': {'lineStyle': {'width': 1, 'opacity': 0.3}, 'itemStyle': {'opacity': 0},
                         'areaStyle': {'opacity': 0.2 if dark else 0.02}},
            }
            if palette_colors:
                color = palette_colors[i]
                entry['itemStyle'] |= {'color': color} | ({'shadowBlur': 10, 'shadowColor': color} if dark else {})
                entry['lineStyle'] = {'color': color, 'width': 2}
                entry['areaStyle'] = ({'opacity': 0.3, 'color': _style.gradient(
                    color, shade(color, value='-0.5', alpha=0.0), diagonal=True)}
                    if dark else {'opacity': 0.05, 'color': color})
            series.append(entry)

        base = {
            'tooltip': {**_style.TOOLTIP, 'trigger': 'item', 'formatter': _tooltip([i['name'] for i in indicators])},
            'legend': {**_style.LEGEND, 'data': [name for name, _ in named], 'formatter': '{name}   ',
                       'itemStyle': {'opacity': 1}},
            'toolbox': _style.toolbox(title),
            'radar': {'radius': '60%', 'center': ['50%', '50%' if title else '42%'], 'startAngle': 90,
                      'triggerEvent': True, 'shape': 'polygon', 'indicator': indicators},
            'animationEasing': 'quinticOut',
            'animationDuration': 900,
            'series': series,
        }
        super().__init__(base, title=title, font=font, colors=None, options=options,
                         width=width, height=height, renderer=renderer, theme=theme, **kwargs)


def _indicators(axes: list, max_values, frame) -> list[dict]:
    if axes and isinstance(axes[0], dict):
        if max_values is None:
            return axes
        axes = [a['name'] for a in axes]

    def maximum(i: int, name: str) -> float:
        if isinstance(max_values, dict):
            return max_values.get(name, 100)
        if isinstance(max_values, list):
            return max_values[i] if i < len(max_values) else 100
        if max_values is not None:
            return float(max_values)
        peak = float(frame[name].max()) if frame is not None else 0
        return round(peak * 1.1) if peak > 0 else 100

    return [{'name': name, 'max': maximum(i, name)} for i, name in enumerate(axes)]


def _tooltip(axis_names: list[str]) -> JSCode:
    """Lists every axis value of the hovered series."""
    return JSCode(f"""function (params) {{
        var names = {to_json(axis_names)};
        var rows = params.value.map(function (v, i) {{
            return '<div style="display:flex;justify-content:space-between;gap:24px;font-size:13px">'
                + '<span>' + names[i] + '</span><b>' + Number(v).toLocaleString() + '</b></div>';
        }});
        return '<div style="font-size:15px;font-weight:600;margin-bottom:6px">'
            + params.marker + ' ' + params.name + '</div>' + rows.join('');
    }}""")
