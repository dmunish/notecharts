import datetime
import json

import numpy as np
import pandas as pd
import pytest

from notecharts import Chart, JSCode
from notecharts._codec import _extract_tables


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


@pytest.mark.parametrize('compress', [True, False])
@pytest.mark.parametrize('case', ROUND_TRIPS)
def test_options_reach_echarts_unchanged(run_js, case, compress):
    chart = Chart(line(ROUND_TRIPS[case]), compress=compress)
    assert run_js(chart)['options'] == chart.options


def test_only_homogeneous_arrays_are_columnarized():
    tables = []
    skeleton = _extract_tables({'a': {'data': [1, 2, 3, 4]}, 'b': {'data': [1, 2, 3, None]}}, tables)
    assert skeleton == {'a': {'data': '@@C0@@'}, 'b': {'data': [1, 2, 3, None]}}


def test_maps_are_registered(run_js):
    geo = {'type': 'FeatureCollection', 'features': [{'properties': {'name': 'Ünïcode'}}]}
    assert run_js(Chart(line([1, 2]), maps={'world': geo}))['maps'] == {'world': geo}


def test_jscode_becomes_a_function(run_js):
    chart = Chart({'tooltip': {'formatter': JSCode('function (p) { return p.name; }')}})
    assert run_js(chart)['options']['tooltip'] == {'formatter': '[function]'}


@pytest.mark.parametrize('compress', [True, False])
def test_strings_cannot_close_the_script_tag(run_js, compress):
    options = {'title': {'text': '</script><script>alert(1)</script> & <b>'}}
    chart = Chart(options, compress=compress)
    assert chart._html().count('</script>') == 1
    assert run_js(chart)['options']['title'] == options['title']


def test_numpy_pandas_and_dates_become_json(run_js):
    options = line(np.array([1.5, np.nan, 3.0, 4.0]))
    options['xAxis'] = {'data': pd.to_datetime(['2024-01-01', '2024-01-02'])}
    options['yAxis'] = {'max': np.int64(10), 'min': datetime.date(2024, 1, 1)}
    received = run_js(Chart(options))['options']
    assert received['series'][0]['data'] == [1.5, None, 3.0, 4.0]
    assert received['xAxis']['data'] == ['2024-01-01T00:00:00', '2024-01-02T00:00:00']
    assert received['yAxis'] == {'max': 10, 'min': '2024-01-01'}


def test_user_options_are_never_modified():
    options = {'series': [{'type': 'bar', 'data': [1, 2, 3, 4, 5]}]}
    before = json.dumps(options)
    Chart(options)._html()
    assert json.dumps(options) == before


def test_size_numbers_are_pixels_and_attributes_escaped():
    html = Chart({}, width=600, height='300px"><b')._html()
    assert 'width:600px;' in html and '"><b' not in html


@pytest.mark.parametrize('kwargs', [{'theme': 'blue'}, {'renderer': 'webgl'}])
def test_invalid_choices_are_rejected(kwargs):
    with pytest.raises(ValueError, match='Supported'):
        Chart({}, **kwargs)
