import datetime
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from notecharts import Chart, JSCode, PaletteBrowser, Radar
from notecharts._codec import extract_columnar

NODE = shutil.which('node')
HARNESS = Path(__file__).with_name('render_in_node.js')


def render(chart: Chart) -> dict:
    """What the browser-side script hands to ECharts."""
    if NODE is None:
        pytest.skip('node is not installed')
    proc = subprocess.run(
        [NODE, str(HARNESS)], input=chart._make_chart_html(),
        capture_output=True, text=True, encoding='utf-8', check=True,
    )
    return json.loads(proc.stdout)


def series(data):
    return {'title': {'text': 'Température ✓'}, 'series': [{'type': 'line', 'data': data}]}


ROUND_TRIP_CASES = {
    'ints': list(range(-50, 50)),
    'decimals': [0.1, 0.25, -3.5, 1e-7, 31.520412, 74.358749],
    'irrational': [1 / 3, 2 ** 0.5, 1e300, -1e-300],
    'big_ints': [2 ** 52, -(2 ** 52), 2 ** 53, 7],
    'rows': [[i, i * 1.5, f'cat{i % 3}'] for i in range(10)],
    'rows_with_gaps': [[1, 2], [2, '-'], [3, None], [4, 5]],
    'bools': [[True, 1], [False, 2], [True, 3], [False, 4]],
    'objects': [{'name': f'n{i}', 'value': i} for i in range(6)],
    'objects_nested': [{'name': str(i), 'value': i, 'itemStyle': {'borderRadius': 10}} for i in range(6)],
    'objects_extra_key': [{'a': 1}, {'a': 2}, {'a': 3}, {'a': 4, 'b': 9}],
    'mixed_header': [['Product', 'Sales'], ['Mon', 120], ['Tue', 150], ['Wed', 200]],
    'many_strings': [f's{i}' for i in range(70_000)],
}


@pytest.mark.parametrize('compress', [True, False])
@pytest.mark.parametrize('case', ROUND_TRIP_CASES)
def test_options_round_trip_through_browser_decoder(case, compress):
    chart = Chart(series(ROUND_TRIP_CASES[case]), compress=compress)
    assert render(chart)['options'] == chart.options


def test_homogeneous_data_is_columnarized():
    _, blob = extract_columnar(series([[i, i * 0.5] for i in range(10)]))
    assert blob


def test_maps_round_trip():
    geo = {'type': 'FeatureCollection', 'features': [{'properties': {'name': 'Ünïcode'}}]}
    assert render(Chart(series([1, 2]), maps={'world': geo}))['maps'] == {'world': geo}


@pytest.mark.parametrize('compress', [True, False])
def test_script_tag_in_strings_cannot_break_out(compress):
    options = {'title': {'text': '</script><script>alert(1)</script> & <b>'}}
    html = Chart(options, compress=compress)._make_chart_html()
    assert html.count('</script>') == 1
    assert render(Chart(options, compress=compress))['options']['title'] == options['title']


def test_numpy_pandas_and_dates_are_serialized():
    options = series(np.array([1.5, np.nan, 3.0, 4.0]))
    options['xAxis'] = {'data': pd.to_datetime(['2024-01-01', '2024-01-02']).tolist()}
    options['yAxis'] = {'max': np.int64(10), 'min': datetime.date(2024, 1, 1)}
    decoded = render(Chart(options))['options']
    assert decoded['series'][0]['data'] == [1.5, None, 3.0, 4.0]
    assert decoded['xAxis']['data'] == ['2024-01-01T00:00:00', '2024-01-02T00:00:00']
    assert decoded['yAxis'] == {'max': 10, 'min': '2024-01-01'}


def test_user_options_are_not_mutated():
    options = {'xAxis': {}, 'series': [{'type': 'bar', 'data': [1, 2, 3, 4, 5]}]}
    before = json.dumps(options)
    Chart(options)._make_chart_html()
    assert json.dumps(options) == before


def test_numeric_size_is_pixels_and_attribute_is_escaped():
    chart = Chart({}, width=600, height='300px"><b')
    html = chart._make_chart_html()
    assert 'width:600px;' in html
    assert '"><b' not in html


def test_jscode_survives_compression():
    chart = Chart({'tooltip': {'formatter': JSCode('function (p) { return "<" + p.name; }')}})
    assert render(chart)['options'] == {'tooltip': {}, 'backgroundColor': 'white'}  # functions don't stringify


def test_radar_indicator_names_are_valid_js():
    data = {"It's": [1, 2], '</script>"': [3, 4]}
    chart = Radar(data=data, axes=["O'Neil", 'B "x"'])
    assert [s['name'] for s in render(chart)['options']['series']] == list(data)


def test_palette_browser_accepts_list_of_names():
    PaletteBrowser(['Viridis', 'magma'])
