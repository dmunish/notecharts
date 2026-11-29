import datetime
import json

import numpy as np
import pandas as pd
import pytest

from notecharts import Chart, JSCode
from notecharts._codec import _extract_tables
from notecharts.themes import THEMES


def line(data):
    return {'title': {'text': 'Température ✓'}, 'series': [{'type': 'line', 'data': data}]}


ROUND_TRIPS = {
    'ints': list(range(-50, 50)),
    'decimals': [0.1, 0.25, -3.5, 1e-7, 31.520412, 74.358749],
    'float64': [1 / 3, 2 ** 0.5, 1e300, -1e-300],
    'big_ints': [2 ** 52, -(2 ** 52), 2 ** 53, 7],
    'mixed_rows': [[i, i * 1.5, f'cat{i % 3}'] for i in range(10)],
    'objects': [{'name': f'n{i}', 'value': i} for i in range(6)],
    'not_columnar': [[1, '-'], [2, None], [True, 3], [{'a': 1}, 4]],
    'many_strings': [f's{i}' for i in range(70_000)],
}


@pytest.mark.parametrize('case', ROUND_TRIPS)
def test_options_reach_echarts_unchanged(run_js, case):
    chart = Chart(line(ROUND_TRIPS[case]))
    assert run_js(chart)['options'] == chart.options


def test_only_homogeneous_arrays_are_columnarized():
    tables = []
    skeleton = _extract_tables({'a': {'data': [1, 2, 3, 4]}, 'b': {'data': [1, 2, 3, None]}}, tables)
    assert skeleton == {'a': {'data': '@@C0@@'}, 'b': {'data': [1, 2, 3, None]}}


GEO = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'name': 'Ünïcode'},
       'geometry': {'type': 'Polygon', 'coordinates': [[[0, 0], [1, 0], [1, 1], [0, 0]]]}}]}


class Shape:  # like a GeoDataFrame or a shapely geometry
    __geo_interface__ = GEO


def test_geojson_goes_where_the_map_name_goes(run_js):
    chart = Chart({'geo': {'map': Shape()}, 'series': [{'type': 'map', 'map': GEO}]})
    received = run_js(chart)
    name = received['options']['geo']['map']
    assert received['options']['series'][0]['map'] == name  # the same map is embedded once
    assert received['maps'] == {name: GEO}


def test_themes_reach_echarts_init(run_js):
    assert run_js(Chart({}, theme='notecharts'))['theme'] == THEMES['notecharts']
    assert run_js(Chart({}, theme='dark'))['theme'] == 'dark'
    assert run_js(Chart({}, theme={'color': ['#123456']}))['theme'] == {'color': ['#123456']}


def test_jscode_becomes_a_function(run_js):
    chart = Chart({'tooltip': {'formatter': JSCode('function (p) { return p.name; }')}})
    assert run_js(chart)['options']['tooltip'] == {'formatter': '[function]'}


def test_strings_cannot_close_the_script_tag(run_js):
    options = {'title': {'text': '</script><script>alert(1)</script> & <b>'}}
    chart = Chart(options)
    assert chart.to_html().count('</script>') == 1
    assert run_js(chart)['options']['title'] == options['title']


def test_python_data_types_become_json(run_js):
    frame = pd.DataFrame({'day': ['Mon', 'Tue'], 'sales': [1.5, np.nan]})
    options = {
        'dataset': {'source': frame},
        'xAxis': {'data': pd.to_datetime(['2024-01-01', '2024-01-02'])},
        'yAxis': {'max': np.int64(10), 'min': datetime.date(2024, 1, 1)},
        'series': [{'type': 'line', 'data': np.array([1.5, np.inf])}],
    }
    received = run_js(Chart(options))['options']
    assert received['dataset']['source'] == [{'day': 'Mon', 'sales': 1.5}, {'day': 'Tue', 'sales': None}]
    assert received['xAxis']['data'] == ['2024-01-01T00:00:00', '2024-01-02T00:00:00']
    assert received['yAxis'] == {'max': 10, 'min': '2024-01-01'}
    assert received['series'][0]['data'] == [1.5, None]


def test_user_options_are_never_modified():
    options = {'series': [{'type': 'bar', 'data': [1, 2, 3, 4, 5]}]}
    before = json.dumps(options)
    Chart(options).to_html()
    assert json.dumps(options) == before


def test_size_numbers_are_pixels_and_attributes_escaped():
    html = Chart({}, width=600, height='300px"><b').to_html()
    assert 'width:600px;' in html and '"><b' not in html


@pytest.mark.parametrize('kwargs', [{'theme': 'blue'}, {'renderer': 'webgl'}])
def test_invalid_choices_are_rejected(kwargs):
    with pytest.raises(ValueError, match='Supported'):
        Chart({}, **kwargs)
