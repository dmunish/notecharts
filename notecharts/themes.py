"""The looks, as ECharts theme objects in the format the Theme Builder exports.

"echarts" and "echarts-dark" are ECharts' own. The other seven are
notecharts' looks: "light" (the default), "dark", "editorial",
"academic", "ink", "ink-dark" and "studio". theme() adjusts any of them.
"""

import copy
import dataclasses
from dataclasses import dataclass, field
from typing import Any, Literal

from ._merge import merge
from .palette import PaletteName, palette

ThemeName = Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                    'echarts', 'echarts-dark']

# Ten hues, ordered so the first few differ in both hue and lightness and stay apart for readers with
# any common colour-vision deficiency (simulated, the closest pair of the first six is still ΔE 11).
# Blue to grey hold 3:1 on white except amber, as yellows never do; the dark look lifts them a little.
_COLORS = ['#4766e5', '#f0a02b', '#14a89a', '#e8506b', '#9d6bd8',
           '#5fb446', '#e86fb6', '#2b9fd9', '#a47452', '#8a94a6']


@dataclass(frozen=True)
class Look:
    """A look's design. ``theme()`` turns it into the ECharts theme object, which is what is drawn;
    the bands are what templates need to lay out around the plot."""
    surface: str  # the background
    text: str  # titles, labels that matter, the tooltip's ink
    muted: str  # axis labels, subtitles
    rule: str  # baselines and frames
    grid: str  # gridlines
    accent: str  # the colour of a selected range
    colors: list[str]  # series, in order
    scale: list[str]  # the sequential scale, low to high
    font: str
    # The bands around the plot, in px, each the height of what fills it and the gap under it; bands()
    # stacks the ones a chart shows. Fonts differ by look, so each sizes its own.
    head: int = 20  # above the title, or above a top legend without one
    title: int = 32  # a one-line title
    subtitle: int = 20  # what a subtitle adds to its title
    legend: int = 32  # a row of legend, in the band it sits in
    above: bool = False  # the legend sits under the title, not under the plot
    axis: int = 20  # between the top band and the plot: room for an axis name, which sits above it
    foot: int = 24  # under the axis labels
    left: int | str = 24
    right: int | str = 24
    body: str | None = None  # the body text, when it isn't the ink
    base: 'dict | Look | None' = None  # theme keys, or a look, this one is built over; None is the web look
    tooltip: str | None = None  # a dark look over a light base: its tooltip's surface
    overrides: dict = field(default_factory=dict)  # theme keys merged last: what makes the look itself

    def theme(self) -> dict:
        """The look as an ECharts theme object."""
        furniture = _furniture(self.surface, self.text, self.muted, self.rule, self.grid, self.accent, self.font)
        if self.base is None:
            return merge(_web(self), furniture)
        layer = self.base.theme() if isinstance(self.base, Look) else self.base
        if self.tooltip is not None:
            layer = merge(layer, _dark(self.surface, self.text, self.muted, self.grid, self.tooltip, self.scale))
        return merge(layer, merge(self._head(), self.overrides) | furniture)

    def bands(self, title: bool = True, subtitle: bool = False, legend: bool = True) -> dict[str, int]:
        """The legend's top edge, when it sits above, and the plot's top and bottom bands, for a chart that
        shows a title, a subtitle under it and a legend or not. The theme holds those of a one-line title
        and a legend."""
        lead = self.head + (self.title + self.subtitle * subtitle if title else 0)
        return {**({'legend': lead} if self.above else {}), 'top': lead + self.legend * (legend and self.above) + self.axis,
                'bottom': self.foot + self.legend * (legend and not self.above)}

    def _head(self) -> dict:
        """The keys every look sets from its design values."""
        bands = self.bands()
        edge = {'left': self.left, 'padding': [5, 0]} if self.above else {}  # ECharts' own 5 px at the sides would indent both
        return {
            'color': self.colors, 'backgroundColor': self.surface, 'gradientColor': self.scale,
            'textStyle': {'fontFamily': self.font, 'color': self.body or self.text},
            'title': {'top': self.head, **edge},
            'grid': {'left': self.left, 'right': self.right, 'top': bands['top'], 'bottom': bands['bottom']},
            'pie': {'top': bands['top'], 'bottom': bands['bottom']},
            **({'legend': {'top': bands['legend'], **edge}} if self.above else {}),
        }


def _furniture(surface: str, text: str, muted: str, rule: str, grid: str, accent: str, font: str) -> dict:
    """The toolbox, zoom slider, gauge, matrix, calendar and marked areas in a look's own greys: muted at rest and *text* on
    hover or for the gauge's value and the matrix's labels, with *accent* only for the selected range. Left
    out, ECharts draws them in its own blue and dark grey, which vanishes on a dark surface, and a
    calendar's white days and sans-serif year, and a marked area in the series' own colour, heavy enough to
    hide its line."""
    tint = palette([accent], 1, alpha=0.12)[0]
    label = {'fontSize': 13, 'fontWeight': 500, 'color': text}
    return {
        'toolbox': {'iconStyle': {'borderColor': muted}, 'emphasis': {'iconStyle': {'borderColor': text}},
                    'feature': {'saveAsImage': {'pixelRatio': 2}}},  # fills in, never adds, the button
        'dataZoom': {'borderColor': rule, 'fillerColor': tint, 'textStyle': {'color': muted},
                     'handleStyle': {'color': surface, 'borderColor': muted}, 'moveHandleStyle': {'color': rule},
                     'brushStyle': {'color': tint},
                     'dataBackground': {'lineStyle': {'color': rule}, 'areaStyle': {'color': grid}},
                     'selectedDataBackground': {'lineStyle': {'color': accent},
                                                'areaStyle': {'color': accent, 'opacity': 0.15}},
                     'emphasis': {'handleStyle': {'borderColor': text}, 'moveHandleStyle': {'color': muted}}},
        'gauge': {'axisLine': {'lineStyle': {'color': [[1, grid]]}}, 'splitLine': {'lineStyle': {'color': muted}},
                  'axisTick': {'lineStyle': {'color': muted}}, 'axisLabel': {'color': muted},
                  'title': {'color': muted}, 'detail': {'color': text}},
        'matrix': {'x': {'label': label, 'itemStyle': {'borderWidth': 0}, 'dividerLineStyle': {'color': rule, 'width': 0}},
                   'y': {'label': label, 'itemStyle': {'borderWidth': 0}, 'dividerLineStyle': {'color': rule, 'width': 0}},
                   'body': {'label': label, 'itemStyle': {'borderWidth': 0}}, 'backgroundStyle': {'borderWidth': 0}},
        'calendar': {'itemStyle': {'color': surface, 'borderWidth': 0}, 'splitLine': {'lineStyle': {'color': rule, 'width': 1}},
                     'dayLabel': {'color': muted}, 'monthLabel': {'color': muted},
                     'yearLabel': {'color': muted, 'fontFamily': font, 'fontWeight': 600, 'fontSize': 16}},
        'markArea': {'itemStyle': {'color': palette([muted], 1, alpha=0.14)[0]}},
    }


def _web(look: Look) -> dict:
    """The clean web look on one surface: *rule* draws baselines and frames, *grid* the gridlines.
    Material 3 lends it the inverse tooltip, square legend chips, medium-weight labels and the gapped,
    rounded cells and slices."""
    surface, text, muted, rule, grid = look.surface, look.text, look.muted, look.rule, look.grid
    axis_label = {'fontSize': 12, 'fontWeight': 500, 'margin': 10, 'color': muted}
    category = {'axisLine': {'show': True, 'lineStyle': {'color': rule}}, 'axisTick': {'show': False},
                'axisLabel': axis_label, 'splitLine': {'show': False}, 'nameTextStyle': {'color': muted}}
    value = {'axisLine': {'show': False, 'onZero': False}, 'axisTick': {'show': False}, 'axisLabel': axis_label,
             'splitLine': {'lineStyle': {'color': grid}}, 'nameTextStyle': {'color': muted}}
    return {
        'color': look.colors,
        'backgroundColor': surface,
        'gradientColor': look.scale,
        'textStyle': {'fontFamily': look.font, 'color': look.body or text},
        'animationDuration': 700,
        'animationEasing': 'cubicOut',
        'animationDurationUpdate': 500,
        # Title, plot and legend share one 24 px margin.
        'title': {'left': 24, 'top': look.head, 'padding': 0, 'itemGap': 6,
                  'textStyle': {'fontSize': 20, 'fontWeight': 500, 'color': text},
                  'subtextStyle': {'fontSize': 13, 'color': muted}},
        'grid': {'left': look.left, 'right': look.right, **{k: look.bands()[k] for k in ('top', 'bottom')},
                 'outerBoundsMode': 'same', 'outerBoundsContain': 'axisLabel'},
        'legend': {'bottom': 16, 'icon': 'roundRect', 'itemWidth': 10, 'itemHeight': 10, 'itemGap': 20,
                   'textStyle': {'fontSize': 12, 'fontWeight': 500, 'color': text}, 'pageTextStyle': {'color': muted},
                   'pageIconColor': muted, 'pageIconInactiveColor': rule, 'inactiveColor': rule},
        # ECharts' default left: 'right' would stay beside right and squeeze the icons into a column.
        # A line turned into bars keeps the ring round its dots, wide enough to cover thin bars.
        'toolbox': {'top': 16, 'right': 16, 'left': 'auto', 'itemSize': 14, 'itemGap': 10,
                    'feature': {'magicType': {'option': {'bar': {'itemStyle': {'borderWidth': 0}},
                                                         'line': {'itemStyle': {'borderWidth': 1.5}}}}}},
        # Inverted, so it reads as a layer above the chart without a shadow.
        'tooltip': {'backgroundColor': text, 'borderWidth': 0, 'padding': [8, 12], 'shadowBlur': 0,
                    'textStyle': {'fontSize': 13, 'color': surface}, 'extraCssText': 'border-radius: 8px;',
                    'axisPointer': {'lineStyle': {'color': muted, 'type': 'dashed'},
                                    'crossStyle': {'color': muted},
                                    'shadowStyle': {'color': 'rgba(128, 138, 160, 0.1)'}}},
        'axisPointer': {'lineStyle': {'color': muted, 'type': 'dashed'}, 'crossStyle': {'color': muted},
                        'label': {'backgroundColor': text, 'color': surface, 'fontSize': 12}},
        'categoryAxis': category,
        'valueAxis': value,
        'line': {'symbol': 'circle', 'symbolSize': 8,
                 'lineStyle': {'width': 2.5, 'cap': 'round', 'join': 'round'},
                 'itemStyle': {'borderWidth': 1.5, 'borderColor': surface}, 'emphasis': {'lineStyle': {'width': 3}}},
        # A small radius: theme corners apply to every corner, so larger ones round stack seams and baselines.
        'bar': {'barCategoryGap': '40%', 'itemStyle': {'borderRadius': 4}},
        # A ring in the surface colour keeps overlapping points apart.
        'scatter': {'symbolSize': 9, 'itemStyle': {'opacity': 0.85, 'borderColor': surface, 'borderWidth': 0.75}},
        'boxplot': {'boxWidth': [12, 44], 'itemStyle': {'color': surface, 'borderWidth': 1.5}},
        'heatmap': {'itemStyle': {'borderColor': surface, 'borderWidth': 3, 'borderRadius': 5},
                    'label': {'fontSize': 12}, 'emphasis': {'itemStyle': {'borderColor': text, 'borderWidth': 1}}},
        'visualMap': {'orient': 'horizontal', 'left': 'center', 'bottom': 16, 'itemWidth': 10, 'itemHeight': 160,
                      'calculable': True, 'textStyle': {'fontSize': 12, 'color': muted},
                      'handleStyle': {'borderColor': surface}},
        # The slices and their labels fill the plot's band, which leaves room for the labels. A border parts the
        # slices evenly; padAngle's gaps widen towards the rim.
        'pie': {**{k: look.bands()[k] for k in ('top', 'bottom')}, 'radius': '75%',
                'itemStyle': {'borderRadius': 6, 'borderColor': surface, 'borderWidth': 2},
                'label': {'color': text, 'fontSize': 12}, 'labelLine': {'lineStyle': {'color': rule}}},
        # Read by both the radar component and radar series; each uses the keys it knows.
        'radar': {'radius': '56%', 'center': ['50%', '54%'], 'shape': 'polygon', 'symbol': 'circle', 'symbolSize': 6,
                  'areaStyle': {'opacity': 0.12}, 'lineStyle': {'width': 2}, 'splitArea': {'show': False},
                  'axisName': {'color': muted, 'fontSize': 12, 'fontWeight': 500},
                  'axisLine': {'lineStyle': {'color': grid}}, 'splitLine': {'lineStyle': {'color': rule}}},
        'graph': {'lineStyle': {'color': rule}, 'label': {'color': text}},
        'markLine': {'lineStyle': {'color': muted}, 'label': {'color': muted}},
    }


_GOOGLE_SANS = "'Google Sans', sans-serif"
_DARK_COLORS = palette(_COLORS, 10, lighten=0.08)
_LIGHT = Look(surface='#ffffff', text='#1c2230', muted='#687083', rule='#d5d9e0', grid='#eceef2',
              accent=_COLORS[0], colors=_COLORS, scale=palette(['#eef1fd', '#7f95ee', '#3048b8', '#16205c'], 7),
              font=_GOOGLE_SANS)
# The sequential scale runs dark to bright, so low values recede; its top stays dark enough for white labels.
_DARK = Look(surface='#0e1117', text='#e4e7ec', muted='#8d95a5', rule='#2e3440', grid='#1d222b',
             accent=_DARK_COLORS[0], colors=_DARK_COLORS, scale=palette(['#151a2b', '#24367f', '#4562e0', '#7b93ff'], 7),
             font=_GOOGLE_SANS)

# The layout and finish the other looks start from, each overriding what makes it itself.
_BASE = {
    'color': ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f', '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac'],
    'backgroundColor': '#ffffff',
    'gradientColor': palette('Teal', 7),
    'animationDuration': 1000,
    'animationEasing': 'cubicOut',
    'title': {'left': '5%', 'top': 24, 'textStyle': {'fontSize': 22, 'fontWeight': 600}},
    'legend': {'bottom': 20, 'icon': 'circle', 'itemGap': 35, 'itemWidth': 20, 'textStyle': {'fontSize': 13}},
    'tooltip': {'borderWidth': 0, 'padding': [14, 18], 'shadowBlur': 10,
                'shadowColor': 'rgba(0, 0, 0, 0.12)', 'extraCssText': 'border-radius: 12px;'},
    'grid': {'left': '5%', 'right': '5%', 'top': '18%', 'bottom': '18%',
             'outerBoundsMode': 'same', 'outerBoundsContain': 'axisLabel'},
    'categoryAxis': {'axisLine': {'show': False}, 'axisTick': {'show': False}, 'axisLabel': {'fontSize': 12, 'margin': 15}},
    'valueAxis': {'axisLine': {'onZero': False}, 'splitLine': {'lineStyle': {'type': 'dashed'}},
                  'axisLabel': {'fontSize': 12, 'margin': 15}},
    'line': {'symbol': 'circle', 'symbolSize': 8, 'lineStyle': {'width': 3}},
    'scatter': {'symbolSize': 10},
    'boxplot': {'boxWidth': [12, 40], 'itemStyle': {'color': 'transparent', 'borderWidth': 1.5}},
    'heatmap': {'itemStyle': {'borderColor': '#ffffff', 'borderWidth': 1.5}, 'label': {'fontSize': 12},
                'emphasis': {'itemStyle': {'shadowBlur': 8, 'shadowColor': 'rgba(0, 0, 0, 0.25)'}}},
    'visualMap': {'orient': 'horizontal', 'left': 'center', 'bottom': 16, 'itemWidth': 12, 'itemHeight': 180,
                  'calculable': True, 'textStyle': {'fontSize': 12}},
    'pie': {'radius': '75%', 'itemStyle': {'borderRadius': 10}},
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
        'heatmap': {'itemStyle': {'borderColor': background}},
        'pie': {'itemStyle': {'borderColor': background}},
        'visualMap': {'textStyle': {'color': text}},
    }


# Newspaper graphics: a serif headline over a quiet sans, a dark baseline, faint horizontal rules.
_EDITORIAL = Look(
    surface='#fbfaf7', text='#121212', muted='#666666', rule='#cccccc', grid='#e2e0db', accent='#1f4e79',
    colors=['#1f4e79', '#c8553d', '#6c9bc4', '#e0a458', '#5b8c6e', '#8e7cab', '#9a9a9a'],
    scale=palette(['#e9eff5', '#1f4e79'], 7), font='Libre Franklin, sans-serif', body='#333333',
    head=20, title=41, subtitle=22, legend=22, above=True, foot=28, left=24, right=32, base=_BASE, overrides={
        'animationDuration': 700,
        'title': {'itemGap': 8,
                  'textStyle': {'fontFamily': "'Source Serif 4', serif", 'fontSize': 24, 'fontWeight': 600, 'color': '#121212'},
                  'subtextStyle': {'fontSize': 14, 'color': '#666666'}},
        'legend': {'bottom': 'auto', 'icon': 'rect', 'itemWidth': 14, 'itemHeight': 4,
                   'itemGap': 20, 'textStyle': {'fontSize': 13, 'color': '#333333'}},
        'tooltip': {'padding': [8, 12], 'shadowBlur': 0, 'borderWidth': 1, 'borderColor': '#cccccc',
                    'extraCssText': 'border-radius: 2px;'},
        # Axis names sit close to the plot, so under a top legend they read as the axis's, not a legend row.
        'categoryAxis': {'axisLine': {'show': True, 'onZero': False, 'lineStyle': {'color': '#121212'}},
                         'axisTick': {'show': True, 'length': 4, 'lineStyle': {'color': '#121212'}},
                         'axisLabel': {'fontSize': 12, 'margin': 10, 'color': '#555555'}, 'nameGap': 8},
        'valueAxis': {'axisLine': {'show': False}, 'axisTick': {'show': False},
                      'splitLine': {'lineStyle': {'type': 'solid', 'color': '#e2e0db'}},
                      'axisLabel': {'fontSize': 12, 'margin': 10, 'color': '#555555'}, 'nameGap': 8},
        'line': {'symbol': 'circle', 'symbolSize': 6, 'lineStyle': {'width': 2.5}},
        'scatter': {'symbolSize': 8, 'itemStyle': {'opacity': 0.8}},
        'bar': {'barCategoryGap': '30%'},
        'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
        'heatmap': {'itemStyle': {'borderColor': '#fbfaf7', 'borderWidth': 1}},
        'pie': {'itemStyle': {'borderRadius': 0, 'borderColor': '#fbfaf7', 'borderWidth': 1.5}},
    })

# Journal figures: one serif, a closed black frame with ticks inside, no gridlines, Okabe-Ito colours.
_INK = '#000000'
_ACADEMIC = Look(
    surface='#ffffff', text=_INK, muted='#555555', rule='#999999', grid='#e6e6e6', accent='#0072b2',
    colors=[_INK, '#0072b2', '#d55e00', '#009e73', '#cc79a7', '#e69f00', '#56b4e9', '#f0e442'],
    scale=palette('Viridis', 7), font='STIX Two Text, serif',
    head=12, title=24, subtitle=24, legend=28, axis=12, foot=20, left=32, right=32, base=_BASE, overrides={
        'animation': False,
        'title': {'textStyle': {'fontSize': 16, 'fontWeight': 600, 'color': _INK},
                  'subtextStyle': {'fontSize': 13, 'color': '#333333'}},
        # Chips drop the bars' black outline, which fills a 3 px chip and hides its colour.
        'legend': {'bottom': 12, 'icon': 'rect', 'itemWidth': 18, 'itemHeight': 3, 'itemGap': 24,
                   'itemStyle': {'borderWidth': 0},
                   'textStyle': {'fontSize': 13, 'color': _INK}},
        'tooltip': {'padding': [6, 10], 'shadowBlur': 0, 'borderWidth': 1, 'borderColor': _INK,
                    'textStyle': {'color': _INK}, 'extraCssText': 'border-radius: 0;'},
        # Axis names sit beside and under the frame: the plot makes room for them, so no band waits empty.
        'grid': {'show': True, 'borderColor': _INK, 'borderWidth': 1, 'outerBoundsContain': 'all'},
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
# Oswald, condensed, reads as a slide or poster and keeps long legends on one row; at 12 px its
# medium weight looks heavy, so labels stay at 400.
# Three evenly spaced steps from the ink keep three series apart even as thin lines and small points;
# past three, paper highlights one series and greys the rest rather than adding steps.
_PAPER_BG, _PAPER_INK = '#f3f1ec', '#22201c'
_PAPER = Look(
    surface=_PAPER_BG, text=_PAPER_INK, muted='#6f6c64', rule='#c9c6bd', grid='#e3e0d8', accent=_PAPER_INK,
    colors=[_PAPER_INK, '#64625d', '#a7a5a0', '#45433f', '#86847f', '#c6c4bf'],
    scale=palette(['#e4e1d9', _PAPER_INK], 7), font='Oswald, sans-serif',
    head=24, title=34, legend=22, above=True, foot=28, left=28, right=28, base=_BASE, overrides={
        'animationDuration': 900,
        'animationEasing': 'quarticOut',
        'title': {'itemGap': 6,
                  'textStyle': {'fontSize': 18, 'fontWeight': 700, 'color': _PAPER_INK},
                  'subtextStyle': {'fontSize': 13, 'color': '#6f6c64'}},
        'legend': {'bottom': 'auto', 'icon': 'circle', 'itemWidth': 8,
                   'itemHeight': 8, 'itemGap': 18, 'textStyle': {'fontSize': 12, 'color': '#55524b'}},
        'tooltip': {'backgroundColor': _PAPER_INK, 'padding': [10, 14], 'shadowBlur': 0,
                    'textStyle': {'color': _PAPER_BG, 'fontSize': 12}, 'extraCssText': 'border-radius: 10px;'},
        'categoryAxis': {'axisLine': {'show': True, 'lineStyle': {'color': '#c9c6bd'}},
                         'axisLabel': {'fontSize': 12, 'fontWeight': 400, 'margin': 12, 'color': '#6f6c64'}, 'nameGap': 8},
        'valueAxis': {'axisLine': {'show': False}, 'splitLine': {'lineStyle': {'type': 'solid', 'color': '#e3e0d8'}},
                      'axisLabel': {'fontSize': 12, 'fontWeight': 400, 'margin': 12, 'color': '#6f6c64'}, 'nameGap': 8},
        'line': {'symbol': 'circle', 'symbolSize': 6, 'lineStyle': {'width': 2}},
        'scatter': {'symbolSize': 8},
        'bar': {'barCategoryGap': '45%', 'itemStyle': {'borderRadius': 3}},
        'boxplot': {'itemStyle': {'borderWidth': 1.5}},
        'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
        'heatmap': {'itemStyle': {'borderColor': _PAPER_BG, 'borderWidth': 2, 'borderRadius': 3},
                    'emphasis': {'itemStyle': {'shadowBlur': 0}}},
        'pie': {'itemStyle': {'borderRadius': 4, 'borderColor': _PAPER_BG, 'borderWidth': 2}},
        'radar': {'areaStyle': {'opacity': 0.08}, 'splitArea': {'show': False},
                  'splitLine': {'lineStyle': {'color': '#dcd9d0'}}, 'axisLine': {'lineStyle': {'color': '#dcd9d0'}},
                  'axisName': {'color': '#6f6c64'}},
    })

_PAPER_DARK = Look(
    surface='#1c1b18', text='#ece9e2', muted='#8f8c84', rule='#46443f', grid='#33312c', accent='#ece9e2',
    colors=['#ece9e2', '#97958f', '#575652', '#c2c0b9', '#777570', '#45433f'],
    scale=palette(['#2c2a26', '#ece9e2'], 7), font='Oswald, sans-serif',
    head=24, title=34, legend=22, above=True, foot=28, left=28, right=28, base=_PAPER, tooltip='#ece9e2',
    overrides={'tooltip': {'textStyle': {'color': '#1c1b18'}}})

# Showpiece: a deep night background, saturated colours, rounded marks. Glow is per series, since a
# shadow can't take its series' colour from a theme.
_STUDIO_BG = '#0e1120'
_STUDIO = Look(
    surface=_STUDIO_BG, text='#e8eaf6', muted='#8c92ad', rule='#3a4060', grid='#232842', accent='#7b8cff',
    colors=['#7b8cff', '#ff6b8b', '#ffc15e', '#3dd9d6', '#b48cff', '#8be28f', '#ff9a5c'],
    scale=palette(['#1c2142', '#7b8cff', '#e3e7ff'], 7), font='Bricolage Grotesque, sans-serif',
    head=24, title=42, subtitle=22, legend=24, above=True, foot=28, left=28, right=28, base=_BASE, tooltip='#ffffff', overrides={
        'title': {'itemGap': 8, 'textStyle': {'fontSize': 26, 'fontWeight': 700}},
        'legend': {'bottom': 'auto', 'itemGap': 20, 'itemWidth': 10, 'itemHeight': 10},
        'tooltip': {'textStyle': {'color': _STUDIO_BG}, 'padding': [12, 16]},
        'categoryAxis': {'nameGap': 8},
        'valueAxis': {'nameGap': 8},
        'line': {'symbolSize': 7, 'lineStyle': {'width': 3}},
        'bar': {'barCategoryGap': '40%', 'itemStyle': {'borderRadius': 6}},
        'scatter': {'itemStyle': {'opacity': 0.85}},
        'pie': {'itemStyle': {'borderRadius': 12, 'borderColor': _STUDIO_BG, 'borderWidth': 2}},
        'visualMap': {'top': 28, 'right': 28, 'left': 'auto', 'bottom': 'auto', 'itemHeight': 140},  # key beside the title
        'heatmap': {'itemStyle': {'borderWidth': 2, 'borderRadius': 4}},
    })

LOOKS = {
    'light': _LIGHT,
    'dark': _DARK,
    'editorial': _EDITORIAL,
    'academic': _ACADEMIC,
    'ink': _PAPER,
    'ink-dark': _PAPER_DARK,
    'studio': _STUDIO,
}
THEMES: dict[str, dict | str] = {
    # ECharts styles each axis type by its own key, so dates and log scales would keep its stock grey.
    **{name: {'timeAxis': theme['categoryAxis'], 'logAxis': theme['valueAxis'], **theme}
       for name, theme in ((name, look.theme()) for name, look in LOOKS.items())},
    'echarts': {'backgroundColor': '#ffffff'},
    'echarts-dark': 'dark',  # registered by ECharts itself
}


def look_of(theme: ThemeName | dict) -> Look:
    """The Look behind *theme*, a name or a theme object. A built-in look is its own. An object, such as
    one from theme() or the ECharts Theme Builder, has no design to read, so it is the light look with
    the surface, colours, bands and legend position the object states; "echarts-dark", which ECharts draws
    itself, states none."""
    if isinstance(theme, str) and theme in LOOKS:
        return LOOKS[theme]
    theme = THEMES.get(theme) if isinstance(theme, str) else theme
    theme = theme if isinstance(theme, dict) else {}
    grid, legend, title = ((theme.get(key) if isinstance(theme.get(key), dict) else {}) for key in ('grid', 'legend', 'title'))
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool)
    # The stated bands are a one-line title's and a legend's; the rows in them keep the light look's sizes.
    head = title['top'] if number(title.get('top')) else _LIGHT.head
    above = number(legend.get('top'))
    bands = {'head': head, 'above': above, 'title': legend['top'] - head if above else _LIGHT.title}
    if number(top := grid.get('top')):
        bands['axis'] = top - head - bands['title'] - _LIGHT.legend * above
    if number(bottom := grid.get('bottom')):
        row = 0 if above else min(_LIGHT.legend, bottom)
        bands |= {'foot': bottom - row} | ({} if above else {'legend': row})
    stated = {'surface': theme.get('backgroundColor'), 'colors': theme.get('color'), 'scale': theme.get('gradientColor'),
              'left': grid.get('left'), 'right': grid.get('right')}
    return dataclasses.replace(_LIGHT, **bands, **{name: value for name, value in stated.items() if value is not None})


def theme(
    base: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                  'echarts', 'echarts-dark'] | dict = 'light',
    overrides: dict | None = None,
    /,
    *,
    font: str | None = None,
    colors: PaletteName | str | list[str] | None = None,
) -> dict:
    """Return a look with its font, colours or other keys changed, for theme=.

    ```python
    theme("editorial", font="Inter")
    ```

    The result is a plain ECharts theme dict, a copy, so it prints, edits
    and saves like any dict. Pass it to theme=, or to set_defaults(theme=...)
    for every chart. For one chart's changes, use options= instead.

    Guide: https://dmunish.github.io/notecharts/docs/looks#adjusting-a-look

    Args:
        base: The look to start from. By default "light".
            "echarts-dark" is drawn by ECharts itself and has no dict to
            adjust, so it isn't accepted.
            - "light": clean and modern, like a product dashboard: vivid
              colours and rounded bars on white.
            - "dark": light's dark twin, for dark notebooks and apps.
            - "editorial": a newspaper graphic: a serif headline, navy and
              brick colours, warm paper.
            - "academic": a journal figure: boxed axes, outlined bars, serif
              type and no animation.
            - "ink", "ink-dark": a poster in greys, with bold condensed type,
              for slides. Up to three series.
            - "studio": bright and playful on deep navy, for social posts.
            - "echarts": ECharts' own look, unchanged.
            - An ECharts theme dict, such as JSON from the Theme Builder.

        overrides: ECharts theme keys to merge over the look, in camelCase.
            {"title": {"textStyle": {"fontSize": 22}}} changes the title's
            size and keeps the rest of its style. Dicts merge key by key;
            other values replace. By default, none.

        font: A Google Fonts family for all of the look's text.
            For example "Inter" or "Poppins". A look with a title font of
            its own, such as editorial's serif, loses it; set it back in
            overrides. Quote a name with a digit in it: "'Source Serif 4'".
            By default, the look's own.

        colors: The series colours. By default, the look's own.
            - A palette name, sampled to as many colours as the look has.
              browse_palettes() shows all 185.
            - A list of colours, in order.

    Returns:
        The theme, as a new dict.

    Raises:
        ValueError: base is not a look's name, or is "echarts-dark".

    Examples:
        >>> bar(x=["a", "b", "c"], y=[3, 1, 2],
        ...     theme=theme("editorial", font="Inter"))

        The series in a palette's colours:

        >>> theme("light", colors="Set2")

        A bigger title, keeping the rest of its style:

        >>> theme("academic", {"title": {"textStyle": {"fontSize": 22}}})

        One look for every chart in the notebook:

        >>> set_defaults(theme=theme("dark", font="Inter"))
        >>> set_defaults()

    See Also:
        - set_defaults: use the look for every chart, not just one.
        - Chart.with_options: a chart's copy with a new theme or more
          options.
        - palette: colours for the colors argument, or for any colour
          option.
    """
    if isinstance(base, str):
        look = THEMES.get(base)
        if look is None:
            raise ValueError(f'Invalid theme {base!r}. Supported: {", ".join(THEMES)}.')
        if not isinstance(look, dict):
            raise ValueError(f'The {base!r} theme is drawn by ECharts itself and has no dict to adjust. '
                             f'Pass theme={base!r} as it is, or start from a notecharts look.')
        base = look
    result = copy.deepcopy(base)
    if font is not None:
        _set_fonts(result, font)
        result.setdefault('textStyle', {})['fontFamily'] = font
    if colors is not None:
        result['color'] = colors if isinstance(colors, list) else palette(colors, len(result.get('color') or _COLORS))
    return merge(result, overrides or {})


def _set_fonts(node: Any, font: str) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == 'fontFamily':
                node[key] = font
            else:
                _set_fonts(value, font)
    elif isinstance(node, list):
        for item in node:
            _set_fonts(item, font)
