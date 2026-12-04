"""Built-in themes: ECharts theme objects, the same format as ECharts' Theme Builder exports.

"light" and "dark" are stock ECharts; "notecharts" and "notecharts-dark" are this library's look.
"""

from __future__ import annotations

from typing import Literal

from ._merge import merge

ThemeName = Literal['light', 'dark', 'notecharts', 'notecharts-dark']

# Tableau 10: distinct, colour-blind aware, and legible on light and dark backgrounds.
_COLORS = ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f',
           '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac']

_NOTECHARTS = {
    'color': _COLORS,
    'backgroundColor': '#ffffff',
    'animationDuration': 1000,
    'animationEasing': 'cubicOut',
    'title': {'left': 'center', 'top': 24, 'textStyle': {'fontSize': 22, 'fontWeight': 600}},
    'legend': {'bottom': 20, 'icon': 'circle', 'itemGap': 35, 'itemWidth': 20,
               'textStyle': {'fontSize': 13}},
    'tooltip': {'borderWidth': 0, 'padding': [14, 18], 'shadowBlur': 10,
                'shadowColor': 'rgba(0, 0, 0, 0.12)', 'extraCssText': 'border-radius: 12px;'},
    'grid': {'left': '5%', 'right': '5%', 'top': '18%', 'bottom': '18%',
             'outerBoundsMode': 'same', 'outerBoundsContain': 'axisLabel'},
    'categoryAxis': {'axisLine': {'show': False}, 'axisTick': {'show': False},
                     'axisLabel': {'fontSize': 12, 'margin': 15}},
    'valueAxis': {'axisLine': {'onZero': False}, 'splitLine': {'lineStyle': {'type': 'dashed'}},
                  'axisLabel': {'fontSize': 12, 'margin': 15}},
    'line': {'symbol': 'circle', 'symbolSize': 8, 'lineStyle': {'width': 3}},
    'scatter': {'symbolSize': 10},
    'boxplot': {'boxWidth': [12, 40], 'itemStyle': {'color': 'transparent', 'borderWidth': 1.5}},
    'heatmap': {'itemStyle': {'borderColor': '#ffffff', 'borderWidth': 1.5}, 'label': {'fontSize': 11},
                'emphasis': {'itemStyle': {'shadowBlur': 8, 'shadowColor': 'rgba(0, 0, 0, 0.25)'}}},
    'visualMap': {'orient': 'horizontal', 'left': 'center', 'bottom': 16, 'itemWidth': 12, 'itemHeight': 180,
                  'calculable': True, 'textStyle': {'fontSize': 12}},
    # Circular charts sit a little low, between a top title and a bottom legend.
    'pie': {'radius': '55%', 'center': ['50%', '53%'], 'itemStyle': {'borderRadius': 10}},
    # Read by both the radar component and radar series; each uses the keys it knows.
    'radar': {'radius': '52%', 'center': ['50%', '54%'], 'shape': 'polygon', 'symbol': 'circle', 'symbolSize': 8,
              'areaStyle': {'opacity': 0.12}, 'lineStyle': {'width': 2}},
}

_DARK = {
    'backgroundColor': '#0b0f19',
    'textStyle': {'color': '#d1d5db'},
    'title': {'textStyle': {'color': '#f3f4f6'}},
    'legend': {'textStyle': {'color': '#d1d5db'}, 'pageTextStyle': {'color': '#d1d5db'}},
    'tooltip': {'backgroundColor': '#1f2633', 'textStyle': {'color': '#e5e7eb'},
                'shadowColor': 'rgba(0, 0, 0, 0.5)'},
    'categoryAxis': {'axisLabel': {'color': '#9ca3af'}, 'splitLine': {'lineStyle': {'color': '#1f2633'}}},
    'valueAxis': {'axisLabel': {'color': '#9ca3af'}, 'splitLine': {'lineStyle': {'color': '#263042'}}},
    'radar': {'axisName': {'color': '#9ca3af'}, 'axisLine': {'lineStyle': {'color': '#263042'}},
              'splitLine': {'lineStyle': {'color': '#263042'}}, 'splitArea': {'show': False},
              'areaStyle': {'opacity': 0.25}},
    'toolbox': {'iconStyle': {'borderColor': '#9ca3af'}},
    'heatmap': {'itemStyle': {'borderColor': '#0b0f19'}},
    'visualMap': {'textStyle': {'color': '#d1d5db'}},
}


THEMES: dict[str, dict | str] = {
    'light': {'backgroundColor': '#ffffff'},
    'dark': 'dark',  # registered by ECharts itself
    'notecharts': _NOTECHARTS,
    'notecharts-dark': merge(_NOTECHARTS, _DARK),
}
