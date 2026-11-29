"""Valid options, from the ECharts gallery and notecharts' own idioms. Pyright must accept every one."""

import datetime

import numpy as np
import pandas as pd

from notecharts import Chart, JSCode, Option, bar, gradient, palette

frame = pd.DataFrame({'day': ['Mon', 'Tue'], 'sales': [1, 2]})

examples: list[Option] = [
    {  # basic bar, with notecharts' Python values
        'color': palette('Set2', 3),
        'dataset': {'source': frame},
        'xAxis': {'type': 'category'},
        'yAxis': {'max': np.int64(10), 'min': 0},
        'series': [{'type': 'bar', 'encode': {'x': 'day', 'y': 'sales'},
                    'itemStyle': {'color': gradient('Viridis')}}],
    },
    {  # mixed line and bar on two y axes
        'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'cross'}},
        'legend': {'data': ['Evaporation', 'Temperature']},
        'xAxis': [{'type': 'category', 'data': ['Jan', 'Feb', 'Mar'], 'axisPointer': {'type': 'shadow'}}],
        'yAxis': [{'type': 'value', 'name': 'Water', 'axisLabel': {'formatter': '{value} ml'}},
                  {'type': 'value', 'name': 'Temp', 'interval': 5, 'axisLabel': {'formatter': '{value} °C'}}],
        'series': [
            {'name': 'Evaporation', 'type': 'bar', 'data': [2.0, 4.9, 7.0],
             'tooltip': {'valueFormatter': JSCode('v => v + " ml"')}},
            {'name': 'Temperature', 'type': 'line', 'yAxisIndex': 1, 'data': [2.0, 2.2, 3.3], 'smooth': True,
             'markLine': {'data': [{'type': 'average', 'name': 'Avg'}]},
             'areaStyle': {'color': {'type': 'linear', 'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                                     'colorStops': [{'offset': 0, 'color': 'red'}, {'offset': 1, 'color': 'blue'}]}}},
        ],
    },
    {  # pie with rich labels and a single title
        'title': {'text': 'Referer', 'left': 'center', 'textStyle': {'rich': {'a': {'color': '#999', 'fontSize': 12}}}},
        'series': {'type': 'pie', 'radius': ['40%', '70%'], 'center': ['50%', '50%'], 'roseType': 'area',
                   'label': {'formatter': '{b}: {d}%'},
                   'data': [{'value': 1048, 'name': 'Search'}, {'value': 735, 'name': 'Direct'}]},
    },
    {  # time axis, zoom and a visual map
        'xAxis': {'type': 'time', 'min': datetime.date(2024, 1, 1)},
        'yAxis': {'type': 'value', 'boundaryGap': [0, '100%']},
        'dataZoom': [{'type': 'inside', 'start': 0, 'end': 20}, {'start': 0, 'end': 20}],
        'visualMap': {'show': False, 'dimension': 0, 'pieces': [{'lte': 6, 'color': 'green'}, {'gt': 6, 'color': 'red'}]},
        'series': [{'type': 'line', 'showSymbol': False, 'data': np.array([[1, 2], [3, 4]]),
                    'lineStyle': {'width': 1}}],
    },
    {  # heatmap, a map from GeoJSON, and 3D scatter from ECharts-GL
        'grid': {'height': '50%', 'top': '10%'},
        'visualMap': {'min': 0, 'max': 10, 'calculable': True, 'orient': 'horizontal', 'left': 'center'},
        'geo': {'map': {'type': 'FeatureCollection', 'features': []}, 'roam': True},
        'grid3D': {}, 'xAxis3D': {}, 'yAxis3D': {}, 'zAxis3D': {},
        'series': [{'type': 'heatmap', 'data': [[0, 0, 5]], 'label': {'show': True}},
                   {'type': 'scatter3D', 'symbolSize': 4, 'data': [[1, 2, 3]]}],
    },
    {  # an extension series type, and an option ECharts adds later
        'series': [{'type': 'wordCloud', 'shape': 'circle'}],
        'futureComponent': {'enabled': True},
    },
]

options = {'title': {'text': 'Built first'}, 'series': [{'type': 'bar', 'data': [1, 2]}]}
charts = [Chart(options), Chart({'title': {'show': 'yes'}}), bar(x=['a'], y=[1], options={'legend': {'top': 0}})]

wrong: Option = {'title': {'show': 'yes'}}  # the one type error
