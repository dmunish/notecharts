"""The look shared by all templates. Change it here, not in individual charts."""

from __future__ import annotations

ANIMATION = {'animationDuration': 1000, 'animationEasing': 'cubicOut'}

TOOLTIP = {
    'borderWidth': 0,
    'padding': [14, 18],
    'shadowBlur': 10,
    'shadowColor': 'rgba(0, 0, 0, 0.12)',
    'extraCssText': 'border-radius: 12px;',
}

LEGEND = {'bottom': 20, 'type': 'scroll', 'icon': 'circle', 'itemGap': 35, 'itemWidth': 20,
          'textStyle': {'fontSize': 13}}

GRID = {'left': '5%', 'right': '5%', 'top': '18%', 'bottom': '18%', 'containLabel': True}

AXIS_LABEL = {'fontSize': 12, 'margin': 15}

VALUE_AXIS = {'type': 'value', 'splitLine': {'lineStyle': {'type': 'dashed'}}, 'axisLabel': AXIS_LABEL}


def title(text: str) -> dict:
    return {'text': text, 'left': 'center', 'top': 24, 'textStyle': {'fontSize': 22, 'fontWeight': 600}}


def category_axis(data: list) -> dict:
    return {'type': 'category', 'data': data, 'axisLine': {'show': False},
            'axisTick': {'show': False}, 'axisLabel': AXIS_LABEL}


def toolbox(title: str | None, **features) -> dict:
    return {'feature': {'restore': {}, **features,
                        'saveAsImage': {'name': title or 'Chart', 'pixelRatio': 3}}}


def gradient(start: str, end: str, diagonal: bool = False) -> dict:
    return {'type': 'linear', 'x': 0, 'y': 0, 'x2': int(diagonal), 'y2': 1,
            'colorStops': [{'offset': 0, 'color': start}, {'offset': 1, 'color': end}]}
