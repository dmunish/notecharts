"""Built-in themes: ECharts theme objects, the same format as ECharts' Theme Builder exports.

"light" and "dark" are stock ECharts. The rest are notecharts' looks, each with a Google Font:
"notecharts" (the default, clean web), "editorial", "academic", "paper" and "studio".
"""

from __future__ import annotations

from typing import Literal

from ._merge import merge
from .palette import palette

ThemeName = Literal['light', 'dark', 'notecharts', 'notecharts-dark', 'editorial', 'academic',
                    'paper', 'paper-dark', 'studio']

# Tableau 10: distinct, colour-blind aware, and legible on light and dark backgrounds.
_COLORS = ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f',
           '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac']

_NOTECHARTS = {
    'color': _COLORS,
    'backgroundColor': '#ffffff',
    'gradientColor': palette('Teal', 7),  # the default sequential scale, low to high
    'textStyle': {'fontFamily': 'Josefin Sans, sans-serif'},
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


def _dark(background: str, text: str, muted: str, rule: str, tooltip: str, scale: list[str]) -> dict:
    """The keys a light look changes to sit on a dark *background*. Its sequential *scale* runs
    dark to bright, so low values recede."""
    return {
        'backgroundColor': background,
        'gradientColor': scale,
        'textStyle': {'color': text},
        'title': {'textStyle': {'color': text}, 'subtextStyle': {'color': muted}},
        'legend': {'textStyle': {'color': text}, 'pageTextStyle': {'color': text}},
        'tooltip': {'backgroundColor': tooltip, 'textStyle': {'color': text}, 'shadowColor': 'rgba(0, 0, 0, 0.5)'},
        'categoryAxis': {'axisLabel': {'color': muted}, 'axisLine': {'lineStyle': {'color': rule}},
                         'splitLine': {'lineStyle': {'color': rule}}},
        'valueAxis': {'axisLabel': {'color': muted}, 'axisLine': {'lineStyle': {'color': rule}},
                      'splitLine': {'lineStyle': {'color': rule}}},
        'radar': {'axisName': {'color': muted}, 'axisLine': {'lineStyle': {'color': rule}},
                  'splitLine': {'lineStyle': {'color': rule}}, 'splitArea': {'show': False},
                  'areaStyle': {'opacity': 0.25}},
        'toolbox': {'iconStyle': {'borderColor': muted}},
        'heatmap': {'itemStyle': {'borderColor': background}},
        'pie': {'itemStyle': {'borderColor': background}},
        'visualMap': {'textStyle': {'color': text}},
    }


# Newspaper graphics: a serif headline over a quiet sans, a dark baseline, faint horizontal rules.
_EDITORIAL = merge(_NOTECHARTS, {
    'color': ['#1f4e79', '#c8553d', '#6c9bc4', '#e0a458', '#5b8c6e', '#8e7cab', '#9a9a9a'],
    'backgroundColor': '#fbfaf7',
    'gradientColor': palette(['#e9eff5', '#1f4e79'], 7),
    'textStyle': {'fontFamily': 'Libre Franklin, sans-serif', 'color': '#333333'},
    'animationDuration': 700,
    'title': {'left': 24, 'top': 20, 'itemGap': 8,
              'textStyle': {'fontFamily': "'Source Serif 4', serif", 'fontSize': 24, 'fontWeight': 600, 'color': '#121212'},
              'subtextStyle': {'fontSize': 14, 'color': '#666666'}},
    'legend': {'top': 84, 'bottom': 'auto', 'left': 20, 'icon': 'rect', 'itemWidth': 14, 'itemHeight': 4,
               'itemGap': 20, 'textStyle': {'fontSize': 13, 'color': '#333333'}},
    'tooltip': {'padding': [8, 12], 'shadowBlur': 0, 'borderWidth': 1, 'borderColor': '#cccccc',
                'extraCssText': 'border-radius: 2px;'},
    'grid': {'left': 24, 'right': 32, 'top': 124, 'bottom': 48},
    'categoryAxis': {'axisLine': {'show': True, 'onZero': False, 'lineStyle': {'color': '#121212'}},
                     'axisTick': {'show': True, 'length': 4, 'lineStyle': {'color': '#121212'}},
                     'axisLabel': {'fontSize': 12, 'margin': 10, 'color': '#555555'}},
    'valueAxis': {'axisLine': {'show': False}, 'axisTick': {'show': False},
                  'splitLine': {'lineStyle': {'type': 'solid', 'color': '#e2e0db'}},
                  'axisLabel': {'fontSize': 12, 'margin': 10, 'color': '#555555'}},
    'line': {'symbol': 'circle', 'symbolSize': 6, 'lineStyle': {'width': 2.5}},
    'scatter': {'symbolSize': 8, 'itemStyle': {'opacity': 0.8}},
    'bar': {'barCategoryGap': '30%'},
    'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
    'heatmap': {'itemStyle': {'borderColor': '#fbfaf7', 'borderWidth': 1}},
    'pie': {'radius': '50%', 'center': ['50%', '60%'], 'itemStyle': {'borderRadius': 0, 'borderColor': '#fbfaf7', 'borderWidth': 1.5}},
})

# Journal figures: one serif, a closed black frame with ticks inside, no gridlines, Okabe-Ito colours.
_INK = '#000000'
_ACADEMIC = merge(_NOTECHARTS, {
    'color': [_INK, '#0072b2', '#d55e00', '#009e73', '#cc79a7', '#e69f00', '#56b4e9', '#f0e442'],
    'gradientColor': palette('Viridis', 7),
    'textStyle': {'fontFamily': 'STIX Two Text, serif', 'color': _INK},
    'animation': False,
    'title': {'top': 12, 'textStyle': {'fontSize': 16, 'fontWeight': 600, 'color': _INK},
              'subtextStyle': {'fontSize': 13, 'color': '#333333'}},
    'legend': {'bottom': 12, 'icon': 'rect', 'itemWidth': 18, 'itemHeight': 3, 'itemGap': 24,
               'textStyle': {'fontSize': 13, 'color': _INK}},
    'tooltip': {'padding': [6, 10], 'shadowBlur': 0, 'borderWidth': 1, 'borderColor': _INK,
                'textStyle': {'color': _INK}, 'extraCssText': 'border-radius: 0;'},
    'grid': {'show': True, 'borderColor': _INK, 'borderWidth': 1, 'top': 72, 'bottom': 84, 'left': 72, 'right': 32},
    'categoryAxis': {'axisLine': {'show': True, 'onZero': False, 'lineStyle': {'color': _INK}},
                     'axisTick': {'show': True, 'inside': True, 'length': 5, 'lineStyle': {'color': _INK}},
                     'axisLabel': {'fontSize': 13, 'margin': 8, 'color': _INK},
                     'nameLocation': 'middle', 'nameGap': 32, 'nameTextStyle': {'fontSize': 14}},
    'valueAxis': {'axisLine': {'show': True, 'lineStyle': {'color': _INK}},
                  'axisTick': {'show': True, 'inside': True, 'length': 5, 'lineStyle': {'color': _INK}},
                  'minorTick': {'show': True, 'length': 3, 'lineStyle': {'color': _INK}},
                  'splitLine': {'show': False},
                  'axisLabel': {'fontSize': 13, 'margin': 8, 'color': _INK},
                  'nameLocation': 'middle', 'nameGap': 40, 'nameTextStyle': {'fontSize': 14}},
    'line': {'symbol': 'circle', 'symbolSize': 5, 'lineStyle': {'width': 1.5}},
    'scatter': {'symbol': 'emptyCircle', 'symbolSize': 7},
    'bar': {'itemStyle': {'borderColor': _INK, 'borderWidth': 1}, 'barCategoryGap': '35%'},
    'boxplot': {'itemStyle': {'borderWidth': 1.2}},
    'heatmap': {'itemStyle': {'borderWidth': 0}, 'label': {'fontSize': 12}},
    'pie': {'itemStyle': {'borderRadius': 0, 'borderColor': _INK, 'borderWidth': 1}},
    'radar': {'shape': 'circle', 'areaStyle': {'opacity': 0}, 'lineStyle': {'width': 1.5},
              'axisLine': {'lineStyle': {'color': '#999999'}}, 'splitLine': {'lineStyle': {'color': '#cccccc'}},
              'splitArea': {'show': False}, 'axisName': {'color': _INK}},
})

# Ink on paper: lightness ranks importance, so the darkest mark is the point. Flat, no shadows.
_PAPER_BG, _PAPER_INK = '#f3f1ec', '#22201c'
_PAPER = merge(_NOTECHARTS, {
    'color': [_PAPER_INK, '#7d7a72', '#b3b0a7', '#55524b', '#d2cfc6', '#99968d'],
    'backgroundColor': _PAPER_BG,
    'gradientColor': palette(['#e4e1d9', _PAPER_INK], 7),
    'textStyle': {'fontFamily': 'Inter, sans-serif', 'color': _PAPER_INK},
    'animationDuration': 900,
    'animationEasing': 'quarticOut',
    'title': {'left': 28, 'top': 24, 'itemGap': 6,
              'textStyle': {'fontSize': 18, 'fontWeight': 700, 'color': _PAPER_INK},
              'subtextStyle': {'fontSize': 13, 'color': '#6f6c64'}},
    'legend': {'top': 70, 'bottom': 'auto', 'left': 22, 'icon': 'circle', 'itemWidth': 8,
               'itemHeight': 8, 'itemGap': 18, 'textStyle': {'fontSize': 12, 'color': '#55524b'}},
    'tooltip': {'backgroundColor': _PAPER_INK, 'padding': [10, 14], 'shadowBlur': 0,
                'textStyle': {'color': _PAPER_BG, 'fontSize': 12}, 'extraCssText': 'border-radius: 10px;'},
    'grid': {'left': 28, 'right': 28, 'top': 112, 'bottom': 40},
    'categoryAxis': {'axisLine': {'show': True, 'lineStyle': {'color': '#c9c6bd'}},
                     'axisLabel': {'fontSize': 12, 'fontWeight': 500, 'margin': 12, 'color': '#6f6c64'}},
    'valueAxis': {'axisLine': {'show': False}, 'splitLine': {'lineStyle': {'type': 'solid', 'color': '#e3e0d8'}},
                  'axisLabel': {'fontSize': 12, 'fontWeight': 500, 'margin': 12, 'color': '#6f6c64'}},
    'line': {'symbol': 'circle', 'symbolSize': 6, 'lineStyle': {'width': 2}},
    'scatter': {'symbolSize': 8},
    'bar': {'barMaxWidth': 28, 'itemStyle': {'borderRadius': 3}},
    'boxplot': {'itemStyle': {'borderWidth': 1.5}},
    'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
    'heatmap': {'itemStyle': {'borderColor': _PAPER_BG, 'borderWidth': 2, 'borderRadius': 3},
                'emphasis': {'itemStyle': {'shadowBlur': 0}}},
    'pie': {'radius': '50%', 'center': ['50%', '60%'], 'itemStyle': {'borderRadius': 4, 'borderColor': _PAPER_BG, 'borderWidth': 2}},
    'radar': {'areaStyle': {'opacity': 0.08}, 'splitArea': {'show': False},
              'splitLine': {'lineStyle': {'color': '#dcd9d0'}}, 'axisLine': {'lineStyle': {'color': '#dcd9d0'}},
              'axisName': {'color': '#6f6c64'}},
})

_PAPER_DARK = merge(merge(_PAPER, _dark('#1c1b18', '#ece9e2', '#8f8c84', '#33312c', '#ece9e2',
                                       palette(['#2c2a26', '#ece9e2'], 7))), {
    'color': ['#ece9e2', '#8f8c84', '#5c5a54', '#bdbab2', '#46443f', '#a6a39b'],
    'tooltip': {'textStyle': {'color': '#1c1b18'}},
})

# Showpiece: a deep night background, saturated colours, rounded marks. Glow is per series, since a
# shadow can't take its series' colour from a theme.
_STUDIO_BG = '#0e1120'
_STUDIO = merge(merge(_NOTECHARTS, _dark(_STUDIO_BG, '#e8eaf6', '#8c92ad', '#232842', '#ffffff',
                                    palette(['#1c2142', '#7b8cff', '#ff6b8b', '#ffc15e'], 7))), {
    'color': ['#7b8cff', '#ff6b8b', '#ffc15e', '#3dd9d6', '#b48cff', '#8be28f', '#ff9a5c'],
    'textStyle': {'fontFamily': 'Space Grotesk, sans-serif'},
    'title': {'left': 28, 'top': 24, 'itemGap': 8, 'textStyle': {'fontSize': 26, 'fontWeight': 700}},
    'legend': {'top': 80, 'bottom': 'auto', 'left': 22, 'itemGap': 20, 'itemWidth': 10, 'itemHeight': 10},
    'tooltip': {'textStyle': {'color': _STUDIO_BG}, 'padding': [12, 16]},
    'grid': {'left': 28, 'right': 28, 'top': 124, 'bottom': 40},
    'line': {'symbolSize': 7, 'lineStyle': {'width': 3}},
    'bar': {'barMaxWidth': 36, 'itemStyle': {'borderRadius': 6}},
    'scatter': {'itemStyle': {'opacity': 0.85}},
    'pie': {'radius': '50%', 'center': ['50%', '60%'], 'padAngle': 2, 'itemStyle': {'borderRadius': 12, 'borderWidth': 0}},
    'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
    'heatmap': {'itemStyle': {'borderWidth': 2, 'borderRadius': 4}},
})

THEMES: dict[str, dict | str] = {
    'light': {'backgroundColor': '#ffffff'},
    'dark': 'dark',  # registered by ECharts itself
    'notecharts': _NOTECHARTS,
    'notecharts-dark': merge(_NOTECHARTS, _dark('#0b0f19', '#d1d5db', '#9ca3af', '#263042', '#1f2633',
                                                     palette('Teal', 7, reverse=True))),
    'editorial': _EDITORIAL,
    'academic': _ACADEMIC,
    'paper': _PAPER,
    'paper-dark': _PAPER_DARK,
    'studio': _STUDIO,
}
