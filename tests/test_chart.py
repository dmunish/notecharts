import datetime
import json
import typing
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from urllib.request import url2pathname

import numpy as np
import pandas as pd
import polars as pl
import pytest

from notecharts.chart import _fit_bands

from notecharts import Chart, JS
from notecharts import _html, bar, chart as chart_module, heatmap, line as line_chart, pie, scatter, theme
from notecharts._codec import _extract_tables
from notecharts._html import DRAWING, EXPORT, script
from notecharts.chart import scan
from notecharts.js import to_js, to_plain
from notecharts.themes import LOOKS, THEMES, ThemeName


def line(data):
    return {'title': {'text': 'Température ✓'}, 'series': [{'type': 'line', 'data': data}]}


ROUND_TRIPS = {
    'ints': list(range(-50, 50)),
    'decimals': [0.1, 0.25, -3.5, 1e-7, 31.520412, 74.358749],
    'fine_decimals': [31.95376472, 0.123456789012345, -88.1234567, 2],
    'float64': [1 / 3, 2 ** 0.5, 1e300, -1e-300],
    'big_ints': [2 ** 52, -(2 ** 52), 2 ** 53, 7],
    'mixed_rows': [[i, i * 1.5, f'cat{i % 3}'] for i in range(10)],
    'objects': [{'name': f'n{i}', 'value': i} for i in range(6)],
    'proto_key': [{'__proto__': i, 'value': i} for i in range(6)],
    'numbers_with_gaps': [[i, None if i % 7 == 0 else i * 0.5] for i in range(20)],
    'dates': [datetime.date(2024, 2, 27) + datetime.timedelta(days=i) for i in range(6)],
    'times_with_gaps': [{'t': None if i == 2 else datetime.datetime(2024, 1, 1, 23, 58) + datetime.timedelta(minutes=i),
                         'v': i} for i in range(6)],
    'microseconds': [datetime.datetime(2024, 1, 1, 0, 0, 59, 999_998) + datetime.timedelta(microseconds=i)
                     for i in range(4)],  # crosses a whole second, which isoformat() writes without a fraction
    'timezones': [datetime.datetime(2024, 1, 1, i, tzinfo=datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
                  for i in range(4)],
    'before_1970': [datetime.datetime(1900 + i, 6, 1, 12, 30) for i in range(4)],
    'zero_fractions': ['2024-01-01T00:00:00.000000', '2024-01-01T00:00:01.500000', '2024-01-01T00:00:02',
                       '2024-01-01T00:00:03'],  # isoformat() never writes .000000, so it can't be rebuilt
    'impossible_dates': ['2024-02-28', '2024-02-29', '2024-02-30', '2024-03-01'],
    'hour_24': ['2024-01-01T22:00:00', '2024-01-01T23:00:00', '2024-01-01T24:00:00', '2024-01-02T01:00:00'],
    'lines_in_a_value': ['2024-01-01', '2024-01-02\n2024-01-03', '2024-01-04', '2024-01-05'],
    'mixed_offsets': ['2024-01-01T00:00:00+05:00', '2024-01-01T01:00:00+05:00', '2024-01-01T02:00:00-03:00',
                      '2024-01-01T03:00:00+05:00'],
    'sum_overflows': [1e308, 1e308, -1e308, 5.0],
    'wide_deltas': [0, 10 ** 6, -(10 ** 9), 2 ** 40, 3],
    'numpy_floats': [np.float64(i / 4) for i in range(6)],
    'not_quite_iso': ['2024-01-01 10:00', '2024-01-01 11:00', '2024-01-01 12:00', '2024-01-01 13:00'],
    'not_columnar': [[1, '-'], [2, None], [True, 3], [{'a': 1}, 4]],
    'booleans': [{'x': i, 'wet': None if i == 3 else i % 2 == 0} for i in range(6)],
    'mixed_column': [[i, v] for i, v in enumerate([True, 1, 1.5, '1', None, '</script> é', [1, 2], {'a': {'b': 1}}])],
    'many_strings': [f's{i}' for i in range(70_000)],
}


@pytest.mark.parametrize('case', ROUND_TRIPS)
def test_options_reach_echarts_unchanged(run_js, case):
    chart = Chart(line(ROUND_TRIPS[case]))
    assert run_js(chart)['options'] == chart.options


def test_columns_of_one_type_plus_nulls_are_columnarized():
    tables = []
    skeleton = _extract_tables({'a': {'data': [1, 2, None, 4]}, 'b': {'data': [1, 2, 3, '-']}}, tables, set())
    assert skeleton == {'a': {'data': '@@C0@@'}, 'b': {'data': [1, 2, 3, '-']}}


def test_one_column_of_booleans_leaves_the_others_packed():
    frame = pd.DataFrame({'t': pd.date_range('2024-01-01', periods=5000, freq='h'), 'v': range(5000)})
    plain, flagged = (len(Chart({'dataset': {'source': df}})._bundle()[1]) for df in (frame, frame.assign(odd=frame['v'] % 2 == 1)))
    assert flagged < plain + 1000  # as JSON, the whole table is over 20,000 longer


def test_a_js_value_in_a_table_still_runs(run_js):
    rows = [{'value': i, 'label': {'formatter': JS('p => p.name')}} for i in range(5)]
    received = run_js(Chart(line(rows)))
    assert received['error'] is None
    assert received['options']['series'][0]['data'] == [{'value': i, 'label': {'formatter': '[function]'}} for i in range(5)]


@pytest.mark.parametrize('nodes, links', [('data', 'links'), ('nodes', 'edges')])
def test_a_network_s_links_are_packed_and_unchanged(run_js, nodes, links):
    chart = Chart({'series': [{'type': 'graph', nodes: [{'name': f'n{i}', 'value': i} for i in range(50)],
                               links: [{'source': i, 'target': i * 7 % 50, 'lineStyle': {'width': i % 3}} for i in range(50)]}]})
    assert _extract_tables(chart.options, [], set())['series'][0] == {'type': 'graph', nodes: '@@C0@@', links: '@@C1@@'}
    assert run_js(chart, eval=False)['options'] == chart.options


def test_large_time_series_stay_small():
    n = 100_000
    frame = pd.DataFrame({'t': pd.date_range('2024-01-01', periods=n, freq='min'),
                          'value': np.round(np.cumsum(np.random.default_rng(7).normal(0, 1, n)), 2)})
    frame.loc[5000:5100, 'value'] = np.nan
    assert len(Chart({'dataset': {'source': frame}}).to_html()) < 300_000  # rows as JSON: about 5 MB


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


RING = [[114.1, 22.35], [114.25, 22.4], [114.123456, 22.5], [114.1, 22.35]]
GEOMETRIES = {
    'every_type': [('Polygon', [RING, RING[::-1]]), ('MultiPolygon', [[RING], [RING, RING]]), ('LineString', RING),
                   ('MultiLineString', [RING[:2], RING]), ('MultiPoint', RING), ('Point', [1.5, 2])],
    'full_precision': [('LineString', [[x / 3, y * 1e5 / 7] for x, y in RING])],
    'heights': [('LineString', [[1, 2, 3], [4, 5, 6]]), ('Polygon', [RING, [[1, 2], [3, 4, 5]]]), ('Polygon', [RING])],
    'empty': [('Polygon', []), ('Polygon', [[]]), ('Polygon', [RING])],
    'encoded': [('Polygon', ['@@AB']), ('Polygon', [RING])],  # as ECharts' own map files are
    'gaps': [('Polygon', [[*RING, [None, 1]]])],
}


@pytest.mark.parametrize('case', GEOMETRIES)
def test_maps_reach_echarts_unchanged(run_js, case):
    features = [{'type': 'Feature', 'properties': {'name': f'f{i}', 'coordinates': 'x', '7': i},
                 'geometry': {'type': kind, 'coordinates': lines}} for i, (kind, lines) in enumerate(GEOMETRIES[case])]
    features += [{'type': 'Feature', 'properties': None, 'geometry': None},
                 {'type': 'Feature', 'properties': {}, 'geometry': {'type': 'GeometryCollection', 'geometries': [
                     {'type': 'LineString', 'coordinates': RING}]}}]
    geo = {'type': 'FeatureCollection', 'features': features}
    chart = Chart({'geo': {'map': geo}, 'series': [{'type': 'map', 'map': GEO}]})
    assert 'maps' in chart._bundle()[2]
    received = run_js(chart, eval=False)
    assert received['error'] is None and list(received['maps'].values()) == [geo, GEO]


def test_a_charts_options_keep_its_maps(run_js):
    chart = Chart({'geo': {'map': Shape()}})
    assert chart.options == {'geo': {'map': GEO}}
    assert run_js(Chart(chart.options))['maps'] == run_js(chart)['maps'] != {}


def test_map_contents_are_not_options():
    feature = {'type': 'Feature', 'geometry': None, 'properties': {'type': 'surface', 'fontFamily': 'Lobster'}}
    chart = Chart({'geo': {'map': feature}}, theme='echarts')
    config, *_ = chart._bundle()
    assert list(config['libraries']) == ['echarts'] and config['fonts'] is None


def test_scan_reads_maps_fonts_and_gl_in_one_pass_and_leaves_data_alone():
    options = {'geo': {'map': GEO}, 'title': {'textStyle': {'fontFamily': 'Lobster, serif'}},
               'series': [{'type': 'bar', 'data': [{'value': 1, 'label': {'fontFamily': 'Inter'}, 'type': 'Point', 'globe': 1}]}]}
    found = scan(options, {'textStyle': {'fontFamily': 'Oswald'}})
    assert list(found.maps.values()) == [GEO] and found.options['geo']['map'] in found.maps
    assert found.fonts == ['Lobster', 'Inter', 'Oswald'] and not found.uses_gl
    assert found.options['series'][0]['data'] == options['series'][0]['data']
    assert scan({'series': [{'type': 'surface'}]}).uses_gl and scan({'x': {'globe': {}}}).uses_gl
    assert scan({'title': {'text': 'x'}}, {'type': 'bar3D'}).uses_gl is False


def test_data_that_looks_like_geojson_stays_data(run_js):
    rows = [{'type': 'Point', 'value': i} for i in range(5)]
    chart = Chart({'dataset': {'source': rows}, 'series': [{'type': 'bar', 'data': [{'type': 'Feature'}]}]})
    assert chart.options['dataset']['source'] == rows and chart.options['series'][0]['data'] == [{'type': 'Feature'}]
    assert run_js(chart)['maps'] == {}


def test_themes_reach_echarts_init(run_js):
    assert run_js(Chart({}, theme='light'))['theme'] == THEMES['light']
    assert 'theme' not in Chart({})._bundle()[0]  # it travels in the compressed payload
    assert run_js(Chart({}, theme='echarts-dark'))['theme'] == 'dark'
    assert run_js(Chart({}, theme={'color': ['#123456']}))['theme'] == {'color': ['#123456']}


def test_fonts_load_from_the_options_and_the_theme_in_every_weight(run_js):
    [href] = run_js(Chart({'title': {'textStyle': {'fontFamily': "'Source Serif 4', serif"}}}, theme='ink'))['fonts']
    assert 'family=Source%20Serif%204:wght@300;400;500;600;700;800' in href
    assert 'family=Oswald:wght@' in href and 'serif:' not in href


def test_exports_switch_animation_off_for_timelines_too(run_js):
    plain = run_js(Chart({'series': [{'type': 'bar', 'data': [1]}]}), export='png')['options']
    timeline = run_js(Chart({'baseOption': {'timeline': {'data': ['a', 'b']}, 'series': [{'type': 'bar'}]},
                             'options': [{'series': [{'data': [1]}]}, {'series': [{'data': [2]}]}]}), export='png')['options']
    assert plain['animation'] is False and plain['series'][0]['animation'] is False
    assert timeline['baseOption']['animation'] is False and timeline['baseOption']['series'][0]['animation'] is False


def test_charts_take_the_notecharts_look_by_default():
    assert Chart({}).theme == 'light'


def test_every_theme_name_is_a_theme():
    assert set(typing.get_args(ThemeName)) == set(THEMES)


def test_jscode_becomes_a_function(run_js):
    chart = Chart({'tooltip': {'formatter': JS('function (p) { return p.name; }')}})
    assert run_js(chart)['options']['tooltip'] == {'formatter': '[function]'}


def test_a_js_value_may_end_in_a_line_comment(run_js):
    received = run_js(Chart({'tooltip': {'formatter': JS('v => v.name // note')}, 'series': []}))
    assert received['error'] is None
    assert received['options'] == {'tooltip': {'formatter': '[function]'}, 'series': []}


def test_options_without_jscode_render_where_eval_is_forbidden(run_js):
    options = {'title': {'text': '</script> & <b>'}, 'series': [{'type': 'bar', 'data': [1.5, None, 3, 4]}]}
    assert run_js(Chart(options), eval=False)['options'] == options
    jscode = Chart({'tooltip': {'formatter': JS('function (p) { return p.name; }')}})
    assert 'Code generation from strings disallowed' in run_js(jscode, eval=False)['error']


def test_a_fragment_is_one_compact_line(run_js):
    chart = Chart({'series': [{'type': 'bar', 'data': [1, 2]}]})
    html = chart.to_html()
    assert '\n' not in html and '"renderer":"canvas"' in html
    assert run_js(chart)['options'] == chart.options  # a comment left at a line's end would swallow the rest


def test_a_theme_with_js_values_renders(run_js):
    from notecharts import theme
    look = theme('light', {'tooltip': {'formatter': JS('function (p) { return p.name; }')}})
    received = run_js(Chart({'series': [{'type': 'bar', 'data': [1]}]}, theme=look))
    assert received['error'] is None and received['theme']['tooltip']['formatter'] == '[function]'


def test_the_script_is_chart_js_with_the_decoder_of_codec_js_built_in():
    whole = script(DRAWING | EXPORT)
    assert whole.startswith('function notecharts(config, payload) {') and whole.index('async function decode') < whole.index('function load(')
    assert '\n' not in whole and '// ' not in whole.replace('http://', '')


def test_the_script_s_parts_are_the_ones_python_picks():
    marked = {part for name in ('chart.js', '_codec.js') for line in
              Path(_html.__file__).with_name(name).read_text(encoding='utf-8').splitlines()
              if line.strip().startswith('// only ') for part in line.split()[2:]}
    assert marked == DRAWING | EXPORT


DAYS = [datetime.date(2024, 1, day) for day in range(1, 11)]
BARS = {'x': ['a', 'b'], 'y': [1, 2]}


@pytest.mark.parametrize('chart, parts', [
    (Chart({}), set()),
    (bar(**BARS), {'names'}),
    (bar(**BARS, title='T'), {'names', 'title'}),
    (bar(**BARS, horizontal=True), {'numbers'}),
    (bar(**BARS, options={'series': {'label': {'show': True}}}), {'names', 'labels'}),
    (bar(**BARS, theme=theme('light', {'bar': {'label': {'show': True}}})), {'names', 'labels'}),
    (bar(**BARS, theme='ink'), {'names'}),
    (line_chart(x=DAYS, y=list(range(10))), {'tables', 'times'}),
    (line_chart(x=list(range(10)), y=list(range(10))), {'numbers', 'tables'}),
    (pie({'a': 1, 'b': 2}), {'pie', 'labels'}),
    (heatmap([[1, 2]]), {'names', 'labels'}),
    (scatter(x=[1, 2], y=[1, 2]), {'numbers'}),
    (Chart({'xAxis': {'data': ['a']}, 'yAxis': {}, 'series': []}), {'names'}),
    (Chart({'series': [{'type': 'treemap', 'data': []}]}), {'labels'}),
    (Chart({'series': [{'type': 'line', 'markPoint': {}}]}), {'labels'}),
    (Chart({'baseOption': {'xAxis': {}}, 'options': [{'title': {'text': 'T'}}, {'series': {'type': 'pie'}}]}),
     {'numbers', 'title', 'pie'}),
    (Chart({'media': [{'option': {'title': {'text': 'T'}}}]}), {'title'}),
    (Chart({'geo': {'map': GEO}}), {'tables', 'maps'}),
    (Chart({'dataset': {'source': [[i, i > 2] for i in range(5)]}}), {'tables', 'mixed'}),
    (Chart({'dataset': {'source': [[i > 2, 'a' if i else 1] for i in range(5)]}}), set()),
    (Chart({'series': JS('[]')}), DRAWING),
])
def test_a_chart_carries_only_the_parts_of_the_script_it_needs(chart, parts):
    assert chart._bundle()[2] == parts
    assert chart._bundle('png')[2] == parts | {'export'} and chart._bundle('video')[2] == parts | EXPORT
    assert script(frozenset(parts)) in chart.to_html()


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


def test_settings_set_later_are_checked_and_converted():
    chart = Chart({'title': {'text': 'T'}})
    chart.width, chart.theme = 600, 'dark'
    assert (chart.width, chart.theme) == ('600px', 'dark') and 'width:600px;' in chart.to_html()
    chart.theme = None  # back to the default
    assert chart.theme == 'light'
    with pytest.raises(ValueError, match='Invalid theme'):
        chart.theme = 'nope'
    with pytest.raises(ValueError, match='Invalid pixel_ratio'):
        chart.pixel_ratio = 0


def test_options_edited_in_place_are_drawn_and_kept_by_with_options():
    from notecharts import bar
    chart = bar(x=['a', 'b'], y=[1, 2], options={'grid': {'top': 99}})
    assert _fit_bands(chart.options)['grid'] == {'top': 99, 'bottom': 24}  # the user's top stays theirs; the unused band is reclaimed
    chart.options['yAxis'] = {'name': 'U'}
    again = chart.with_options({'title': {'text': 'T'}})
    assert again.options['yAxis'] == {'name': 'U'} and _fit_bands(again.options)['grid']['top'] == 99
    again.options['series'][0]['name'] = 'changed'
    assert chart.options['series'][0]['name'] != 'changed'  # a copy shares nothing with its original


def test_a_title_added_in_place_gets_back_its_band():
    from notecharts import line
    chart = line(x=[1, 2], y=[3, 4])
    assert 'grid' not in chart.options and _fit_bands(chart.options)['grid'] == {'top': 40, 'bottom': 24}
    chart.options['title'] = {'text': 'T'}
    assert _fit_bands(chart.options)['grid'] == {'bottom': 24} and '"bottom": 24' not in chart.to_python() and 'bottom: 24' in chart.to_js()


def test_every_chart_gives_back_the_bands_of_a_missing_title_or_legend():
    axes = {'xAxis': {}, 'yAxis': {}}
    assert _fit_bands(axes)['grid'] == {'top': 40, 'bottom': 24}
    assert _fit_bands(axes | {'legend': {}, 'title': [{'text': 'T'}]}) == axes | {'legend': {}, 'title': [{'text': 'T'}]}  # shown unless show: False
    assert _fit_bands(axes | {'legend': {'show': False}, 'title': {'show': False}})['grid'] == {'top': 40, 'bottom': 24}
    assert _fit_bands(axes | {'grid': {'top': 5}})['grid'] == {'top': 5, 'bottom': 24}
    assert _fit_bands({'series': [{'type': 'pie'}]}) == {'series': [{'type': 'pie', 'top': 40, 'bottom': 24}]}
    from notecharts import bar
    chart = bar(x=['a', 'b'], y=[1, 2])
    assert Chart(chart.options)._bundle()[1] == chart._bundle()[1]  # the same chart, wherever its options came from


def test_the_gaps_between_a_pie_s_slices_are_even():
    # padAngle, an angle, made wedges of them: closed at the centre, wide at the rim.
    for name in ('light', 'dark', 'editorial', 'ink', 'ink-dark', 'studio'):
        pie, surface = THEMES[name]['pie'], THEMES[name]['backgroundColor']
        assert 'padAngle' not in pie and pie['itemStyle']['borderWidth'] and pie['itemStyle']['borderColor'] == surface


def test_a_pie_and_its_labels_fill_the_plot_s_band():
    # Centred on the whole canvas, a pie's outside labels ran into a legend below and off the bottom edge.
    for name, look in LOOKS.items():
        bands = look.bands()
        assert {k: THEMES[name]['pie'][k] for k in ('top', 'bottom')} == {'top': bands['top'], 'bottom': bands['bottom']}
        assert 'center' not in THEMES[name]['pie']
    shown = {'title': {'text': 'T'}, 'legend': {}}
    assert _fit_bands(shown | {'series': {'type': 'pie'}}) == shown | {'series': {'type': 'pie'}}  # the theme's bands
    fitted = _fit_bands({'legend': {}, 'series': [{'type': 'pie', 'bottom': 0}, {'type': 'bar'}]})
    assert fitted['series'] == [{'type': 'pie', 'top': 40, 'bottom': 0}, {'type': 'bar'}]  # a stated side stays
    placed = {'type': 'pie', 'center': ['50%', '50%']}  # as ECharts' examples place a pie, under a label at the middle
    assert _fit_bands(shown | {'series': [placed]})['series'] == [placed | {'top': 0, 'bottom': 0}]


def test_a_zoom_slider_gets_a_band_below_the_axis_labels():
    # Without one, ECharts' slider sat on the x axis' labels.
    axes = {'xAxis': {}, 'yAxis': {}}
    plain = _fit_bands(axes)['grid']['bottom']
    for zoom in ({}, [{'type': 'inside'}, {'type': 'slider'}]):
        assert _fit_bands(axes | {'dataZoom': zoom})['grid']['bottom'] == plain + 40
    for zoom in ({'type': 'inside'}, {'orient': 'vertical'}, {'bottom': 0}, {'show': False}):
        assert _fit_bands(axes | {'dataZoom': zoom})['grid']['bottom'] == plain
    below = _fit_bands(axes | {'legend': {}, 'dataZoom': [{'type': 'inside'}, {}]})  # light's legend is below
    assert below['dataZoom'] == [{'type': 'inside'}, {'bottom': LOOKS['light'].legend + 12}]


def test_size_numbers_are_pixels_and_attributes_escaped():
    html = Chart({}, width=600, height='calc(300px"><b)').to_html()
    assert 'width:600px;' in html and '"><b' not in html


def test_a_size_given_later_reaches_every_output(monkeypatch):
    monkeypatch.setattr(chart_module, 'render_image', lambda page: page.encode())
    monkeypatch.setattr(chart_module, 'encode', lambda format, fps, frames: b'')
    chart = Chart({}).with_options(width=600, height=' 50vh ')
    assert (chart.width, chart.height) == ('600px', '50vh')
    assert 'width:600px;height:50vh' in chart.to_html() and b'width:600px;height:50vh' in chart.to_image()
    assert chart.to_image().size == chart.to_video().size == {'width': 600}


@pytest.mark.parametrize('kwargs', [{'theme': 'blue'}, {'renderer': 'webgl'}])
def test_invalid_choices_are_rejected(kwargs):
    with pytest.raises(ValueError, match='Supported'):
        Chart({}, **kwargs)


def test_dataframes_convert_column_by_column_exactly_as_row_by_row():
    n = 6
    seconds = pd.Series(pd.date_range('1999-12-31 23:59:58', periods=n, freq='s'))
    seconds[2] = pd.NaT
    frame = pd.DataFrame({
        'int': range(n), 'uint': np.arange(n, dtype='uint8'), 'bool': [True, False] * 3,
        'float': [0.5, np.nan, np.inf, -np.inf, 1e300, -0.0], 'float32': np.arange(n, dtype='float32') / 3,
        'str': list('abcdef'), 'object': [None, 'x', 1, 2.5, [1, np.nan], {'k': pd.Timestamp('2024-01-01')}],
        'category': pd.Categorical(list('xyxyxy')), 'Int64': pd.array(range(n), dtype='Int64'),
        'seconds': seconds, 'second_units': seconds.astype('datetime64[s]'),
        'microseconds': pd.date_range('2024-01-01', periods=n, freq='250ms'),
        'nanoseconds': pd.date_range('2024-01-01', periods=n, freq='1ns'),
        'tz': pd.date_range('2024-01-01', periods=n, freq='h', tz='Asia/Kolkata'),
        'dates': [datetime.date(2024, 1, i + 1) for i in range(n)],
        7: range(n),
    })
    rows = to_plain(frame.to_dict('records'))
    assert to_plain(frame) == rows
    assert [type(v) for v in to_plain(frame)[0].values()] == [type(v) for v in rows[0].values()]
    duplicated = frame[['int', 'str']].set_axis(['a', 'a'], axis=1)
    assert to_plain(duplicated) == to_plain(duplicated.to_dict('records'))


def test_pandas_na_becomes_null_like_nan():
    assert to_plain({'a': pd.NA, 'b': [1, pd.NA, {'c': pd.NA}], 'c': np.array([pd.NA, 2], dtype=object)}) == {
        'a': None, 'b': [1, None, {'c': None}], 'c': [None, 2]}
    for dtype, value in (('Int64', 3), ('Float64', 1.5), ('boolean', True), ('string', 'x')):
        assert to_plain(pd.Series([value, pd.NA], dtype=dtype)) == [value, None]


def test_numpy_dates_become_the_text_of_a_pandas_column_in_every_unit():
    dates = np.array(['2025-01-02T03:04:05.678901', '2025-01-02T03:04:05', 'NaT', '1960-01-01'], dtype='datetime64[us]')
    for unit in ('D', 'h', 'm', 's', 'ms', 'us', 'ns'):
        array = dates.astype(f'datetime64[{unit}]')
        expected = [None if value is None else value.isoformat() for value in array.astype('datetime64[us]').tolist()]
        if unit == 'D':  # whole days are dates
            expected = [text and text[:10] for text in expected]
        assert to_plain(array) == to_plain(list(array)) == expected
        assert to_plain({'a': [array.reshape(2, 2)]}) == {'a': [[expected[:2], expected[2:]]]}
    nanoseconds = np.array(['2025-01-02T03:04:05.678901234', '2025-01-02T03:04:05.1'], dtype='datetime64[ns]')
    assert to_plain(nanoseconds) == to_plain(pd.Series(nanoseconds)) == to_plain(pd.Series(nanoseconds).array) == [
        '2025-01-02T03:04:05.678901234', '2025-01-02T03:04:05.100000']
    assert to_plain(np.array(['1970-01-01T00:00:01.000000001239'], dtype='datetime64[ps]')) == ['1970-01-01T00:00:01.000000001']


def test_ranges_become_lists():
    assert to_plain({'a': range(3), 'b': [range(0, 4, 2)], 'c': (range(0),)}) == {'a': [0, 1, 2], 'b': [[0, 2]], 'c': [[]]}


def test_decimals_become_numbers():
    values = [Decimal('1.5'), Decimal('NaN'), Decimal('-Infinity'), Decimal('sNaN'), Decimal('1e400'), Decimal('0.1')]
    expected = [1.5, None, None, None, None, 0.1]
    assert to_plain({'a': values[0], 'b': [values]}) == {'a': 1.5, 'b': [expected]}
    assert to_plain(pd.Series(values)) == to_plain(np.array(values, dtype=object)) == expected
    assert to_plain(pl.Series([Decimal('1.5'), None])) == [1.5, None]


def test_pandas_periods_and_intervals_become_their_text():
    months = pd.period_range('2025-01', periods=2, freq='M')
    bins = pd.cut([1, 2, 5], 2)
    assert to_plain({'a': months[0], 'b': [pd.Period('2025Q1')], 'c': pd.Interval(0, 1)}) == {
        'a': '2025-01', 'b': ['2025Q1'], 'c': '(0, 1]'}
    assert to_plain(months) == to_plain(months.to_series()) == ['2025-01', '2025-02']
    assert to_plain(pd.Series(bins)) == to_plain(list(bins)) == ['(0.996, 3.0]', '(0.996, 3.0]', '(3.0, 5.0]']
    assert to_plain(pd.Series([months[0], pd.NaT], dtype='period[M]')) == ['2025-01', None]


def test_values_without_a_json_form_are_not_guessed():
    with pytest.raises(TypeError, match='object is not JSON serializable'):
        Chart({'title': {'text': object()}}).to_html()


def test_polars_frames_convert_column_by_column_exactly_as_row_by_row():
    n = 6
    seconds = [datetime.datetime(1999, 12, 31, 23, 59, 58) + datetime.timedelta(seconds=i) for i in range(n)]
    seconds[2] = None
    frame = pl.DataFrame({
        'int': range(n), 'int_null': [1, None, 3, 4, 5, 6], 'uint': pl.Series(range(n), dtype=pl.UInt8),
        'bool': [True, None, False] * 2, 'float': [0.5, float('nan'), float('inf'), -float('inf'), None, -0.0],
        'float32': pl.Series([i / 3 for i in range(n)], dtype=pl.Float32), 'str': ['a', None, 'c', 'd', 'e', 'f'],
        'category': pl.Series(list('xyxyxy'), dtype=pl.Categorical), 'list': [[1.0, float('nan')]] * n,
        'struct': [{'k': datetime.date(2024, 1, 1)}] * n, 'seconds': seconds,
        'microseconds': [datetime.datetime(2024, 1, 1, 0, 0, 0, 250_000 * i) for i in range(4)] + [None] * 2,
        'tz': pl.Series(seconds).dt.replace_time_zone('Asia/Kolkata'),
        'dates': [datetime.date(2024, 1, i + 1) for i in range(n)], 'nulls': [None] * n,
    })
    rows = to_plain(frame.to_dicts())
    assert to_plain(frame) == rows
    assert [type(v) for v in to_plain(frame)[0].values()] == [type(v) for v in rows[0].values()]
    assert to_plain(frame['seconds']) == [row['seconds'] for row in rows]


def test_polars_frames_reach_echarts_as_rows(run_js):
    frame = pl.DataFrame({'day': ['Mon', 'Tue', 'Wed', 'Thu'], 'sales': [1.5, None, 2.0, float('nan')],
                          't': pl.datetime_range(datetime.datetime(2024, 1, 1), datetime.datetime(2024, 1, 4), '1d', eager=True)})
    received = run_js(Chart({'dataset': {'source': frame}, 'series': [{'type': 'line', 'data': frame['sales']}]}))['options']
    assert received['dataset']['source'] == [
        {'day': 'Mon', 'sales': 1.5, 't': '2024-01-01T00:00:00'}, {'day': 'Tue', 'sales': None, 't': '2024-01-02T00:00:00'},
        {'day': 'Wed', 'sales': 2.0, 't': '2024-01-03T00:00:00'}, {'day': 'Thu', 'sales': None, 't': '2024-01-04T00:00:00'}]
    assert received['series'][0]['data'] == [1.5, None, 2.0, None]


def test_a_chart_resizes_only_when_its_size_changes(run_js):
    # observe() reports the size at once, and a resize ends the entry animation. A disposed chart has no size to fit.
    assert run_js(Chart({'series': []}))['resizes'] == 1


def test_pixel_ratio_defaults_to_the_screen_then_2_for_images_and_1_for_videos():
    chart = Chart({'series': []})
    assert [chart._bundle(export)[0]['devicePixelRatio'] for export in (None, 'png', 'jpeg', 'video')] == [None, 2, 2, 1]
    given = Chart({'series': []}, pixel_ratio=3)
    assert {given._bundle(export)[0]['devicePixelRatio'] for export in (None, 'png', 'video')} == {3}


@pytest.mark.parametrize('look', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'toolbox' in theme])
def test_every_look_saves_toolbox_images_at_twice_the_pixels(look):
    assert THEMES[look]['toolbox']['feature']['saveAsImage'] == {'pixelRatio': 2}


@pytest.mark.parametrize('look', [name for name, theme in THEMES.items() if isinstance(theme, dict)])
def test_a_line_turned_into_bars_drops_the_ring_of_its_dots(look):
    # ECharts keeps a series' style when the toolbox changes its type, and a ring covers bars 3 px wide.
    theme = THEMES[look]
    ring = theme.get('line', {}).get('itemStyle', {}).get('borderWidth', 0)
    if ring:
        turned = theme['toolbox']['feature']['magicType']['option']
        assert turned['bar']['itemStyle']['borderWidth'] == theme['bar']['itemStyle'].get('borderWidth', 0)
        assert turned['line']['itemStyle']['borderWidth'] == ring


@pytest.mark.parametrize('look', [name for name in THEMES if name not in ('echarts', 'echarts-dark')])
def test_every_look_draws_a_calendar_on_its_own_surface_and_font(look):
    # ECharts' calendar has white days, a #ccc frame and a sans-serif year whatever the theme's textStyle says.
    calendar, theme = THEMES[look]['calendar'], THEMES[look]
    assert calendar['itemStyle']['color'] == theme['backgroundColor']
    assert calendar['yearLabel']['fontFamily'] == theme['textStyle']['fontFamily']


@pytest.mark.parametrize('look', [name for name in THEMES if name not in ('echarts', 'echarts-dark')])
def test_every_look_shades_a_marked_area_lightly(look):
    # ECharts fills a markArea with its series' colour, a solid block behind the line in monochrome looks.
    color = THEMES[look]['markArea']['itemStyle']['color']
    assert color.startswith('rgba(') and float(color.rstrip(')').split(',')[-1]) <= 0.2


def test_with_options_copies_the_chart_and_keeps_its_settings():
    chart = Chart({'series': [{'type': 'bar', 'data': [1, 2]}]}, width=600, height=300, theme='ink',
                  renderer='svg', pixel_ratio=3)
    copy = chart.with_options({'series': {'label': {'show': True}}})
    assert copy is not chart and chart.options == {'series': [{'type': 'bar', 'data': [1, 2]}]}
    assert copy.options['series'] == [{'type': 'bar', 'data': [1, 2], 'label': {'show': True}}]
    assert (copy.width, copy.height, copy.theme, copy.renderer, copy.pixel_ratio) == ('600px', '300px', 'ink', 'svg', 3)
    wide = chart.with_options(width=1200, theme='studio')
    assert (wide.width, wide.theme, wide.options) == ('1200px', 'studio', chart.options)
    with pytest.raises(ValueError):
        chart.with_options(theme='nope')
    with pytest.raises(TypeError):
        chart.with_options([1])


def test_a_look_builds_its_theme_and_a_theme_object_gets_a_look_from_its_keys():
    from notecharts.themes import LOOKS, look_of, theme
    for name, look in LOOKS.items():
        built = look.theme()
        assert {k: v for k, v in THEMES[name].items() if k not in ('timeAxis', 'logAxis')} == built
        assert (built['backgroundColor'], built['color'], built['grid']['top']) == (look.surface, look.colors, look.bands()['top'])
        assert look_of(name) is look
        assert look_of(theme(name)).bands() == look.bands()  # a theme object keeps its look's bands
    assert look_of('studio').above and not look_of('light').above
    adjusted = look_of(theme('editorial', {'grid': {'top': 90}, 'legend': {'top': 'top'}, 'backgroundColor': '#010203'}))
    assert (adjusted.bands()['top'], adjusted.bands()['bottom'], adjusted.above, adjusted.surface) == (90, 28, False, '#010203')
    assert look_of('echarts-dark') == look_of({}) == look_of('light')


def test_theme_adjusts_a_copy_of_a_look():
    from notecharts import theme
    look = theme('editorial', {'title': {'textStyle': {'fontSize': 30}}}, font='Inter', colors='Set2')
    assert look['title']['textStyle']['fontSize'] == 30 and look['title']['textStyle']['fontWeight'] == 600
    assert look['textStyle']['fontFamily'] == look['title']['textStyle']['fontFamily'] == 'Inter'
    assert look['color'][0] == '#66c2a5' and len(look['color']) == len(THEMES['editorial']['color'])
    assert THEMES['editorial']['title']['textStyle']['fontSize'] == 24  # the look itself is untouched
    assert theme('echarts', font='Inter')['textStyle'] == {'fontFamily': 'Inter'}
    assert theme({'color': ['#000']}, colors=['#111', '#222'])['color'] == ['#111', '#222']
    with pytest.raises(ValueError, match='drawn by ECharts itself'):
        theme('echarts-dark')
    with pytest.raises(ValueError, match='Invalid theme'):
        theme('nope')


def test_near_misses_of_echarts_keys_and_types_warn_where_the_user_wrote_them():
    from notecharts import OptionWarning
    with pytest.warns(OptionWarning) as caught:
        Chart({'xaxis': {}, 'tooltip': {'formater': 'x'},
               'series': [{'type': 'bars'}, {'type': 'bar', 'itemstyle': {}, 'emphasis': {'lable': {}}}]})
    assert [str(w.message) for w in caught] == [
        "xaxis isn't an ECharts option; did you mean xAxis?",
        "tooltip.formater isn't an ECharts option; did you mean formatter?",
        "series[0].type 'bars' isn't a series type; did you mean 'bar'?",
        "series[1].itemstyle isn't an ECharts option; did you mean itemStyle?",
        "series[1].emphasis.lable isn't an ECharts option; did you mean label?",
    ]
    assert {w.filename for w in caught} == {__file__}


def test_unknown_keys_far_from_any_echarts_key_and_data_stay_quiet():
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        Chart({'myExtension': 1, 'series': [{'type': 'wordCloud', 'shape': 'circle'},
                                             {'type': 'bar', 'data': [{'value': 1, 'itemstyle': {}}]},
                                             {'type': 'line', 'color': '#e8506b'}],   # undocumented, works
               'dataset': {'source': [{'xaxis': 1}]},
               'baseOption': {'timeline': {}}, 'options': [{'title': {}}], 'media': [{'query': {}, 'option': {}}]})


def test_with_options_checks_only_what_it_merges_in():
    from notecharts import OptionWarning
    with pytest.warns(OptionWarning):
        chart = Chart({'xaxis': {}})
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        chart.with_options({'title': {}}, width=300)
    with pytest.warns(OptionWarning, match='yaxis'):
        chart.with_options({'yaxis': {}})


def test_charts_and_templates_share_one_default_size():
    from notecharts import bar
    assert (Chart({}).width, Chart({}).height) == ('700px', '500px')
    assert (bar(x=['a'], y=[1]).width, bar(x=['a'], y=[1]).height) == ('700px', '500px')


def test_settings_are_checked_and_sized_in_css_and_replace_ignores_none():
    from notecharts.chart import BUILT_IN, Settings
    assert (BUILT_IN.width, BUILT_IN.height) == ('700px', '500px')
    changed = BUILT_IN.replace(width=' 50vh ', height=300, theme=None, renderer='svg')
    assert (changed.width, changed.height, changed.theme, changed.renderer) == ('50vh', '300px', 'light', 'svg')
    assert BUILT_IN.replace() == BUILT_IN
    for bad in ({'theme': 'paper'}, {'renderer': 'webgl'}, {'pixel_ratio': True}):
        with pytest.raises(ValueError):
            Settings(**bad)


@pytest.mark.parametrize('size', ['big', '600', '', '10 px', '10bananas', -5, float('nan'), '100%;color:red'])
def test_sizes_css_does_not_know_are_rejected(size):
    for name in ('width', 'height'):
        with pytest.raises(ValueError, match=f'Invalid {name}'):
            chart_module.Settings(**{name: size})


@pytest.mark.parametrize('size, css', [
    (600, '600px'), (600.5, '600.5px'), (' 720px ', '720px'), ('100%', '100%'), ('40EM', '40EM'), ('.5in', '.5in'), ('80dvh', '80dvh'),
    ('calc(100% - 20px)', 'calc(100% - 20px)'), ('min(100%, 40rem)', 'min(100%, 40rem)'), ('var(--w)', 'var(--w)'), ('auto', 'auto'),
])
def test_css_sizes_are_kept(size, css):
    assert chart_module.Settings(width=size, height=size).width == css


def test_set_defaults_changes_what_later_charts_take_and_restores_with_no_arguments():
    from notecharts import bar, set_defaults
    shown = Chart({})
    try:
        set_defaults(theme='academic', width=600)
        set_defaults(renderer='svg', pixel_ratio=2)
        made = bar(x=['a'], y=[1])
        assert (made.theme, made.width, made.height, made.renderer, made.pixel_ratio) == ('academic', '600px', '500px', 'svg', 2)
        assert Chart({}, theme='studio').theme == 'studio'  # a chart's own argument wins
        assert shown.theme == 'light'  # a chart keeps what it was made with
    finally:
        set_defaults()
    assert (Chart({}).theme, Chart({}).width, Chart({}).pixel_ratio) == ('light', '700px', 'auto')


@pytest.mark.parametrize('kwargs', [{'theme': 'paper'}, {'renderer': 'webgl'}, {'pixel_ratio': 0}, {'pixel_ratio': 'high'}])
def test_set_defaults_rejects_what_chart_rejects(kwargs):
    from notecharts import set_defaults
    with pytest.raises(ValueError):
        set_defaults(**kwargs)
    with pytest.raises(ValueError):
        Chart({}, **kwargs)


def test_to_html_gives_a_fragment_or_a_page_built_in_or_online(monkeypatch):
    chart = Chart({'series': [{'type': 'bar', 'data': [1]}]})
    fragment, page = chart.to_html(), chart.to_html(page=True)
    assert fragment.startswith('<div') and 'cdn.jsdelivr' in fragment
    assert page.startswith('<!DOCTYPE html>') and 'data:' in page and 'cdn.jsdelivr' not in page
    assert 'cdn.jsdelivr' in chart.to_html(page=True, inline=False)
    monkeypatch.setenv('NOTECHARTS_OFFLINE', '1')
    assert 'cdn.jsdelivr' not in chart.to_html()


@pytest.mark.parametrize('kwargs', [{'fps': 10}, {'duration': 2}])
def test_save_rejects_video_settings_for_other_formats(tmp_path, kwargs):
    with pytest.raises(TypeError, match='only apply to videos'):
        Chart({}).save(tmp_path / 'chart.png', **kwargs)


def test_save_passes_only_given_video_settings(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(Chart, 'to_video', lambda self, format, **kwargs: calls.append(kwargs) or b'')
    Chart({}).save(tmp_path / 'a.gif')
    Chart({}).save(tmp_path / 'b.mp4', fps=10)
    assert calls == [{}, {'fps': 10}]


def test_charts_describe_themselves_in_one_line():
    chart = Chart({'series': [{'type': 'bar'}, {'type': 'bar'}, {'type': 'line'}]}, width='100%', theme='dark')
    assert repr(chart) == "<Chart bar×2, line · 100%×500 · theme 'dark'>"
    assert repr(Chart({}, theme={'color': ['#000']})) == '<Chart no series · 700×500 · theme custom>'


def test_to_python_draws_the_same_chart_and_shortens_long_tables():
    import notecharts as nc
    from notecharts import line
    chart = line(x=list(range(10)), y=list(range(10)), title='T', width=600, theme='ink')
    namespace = {}
    exec(chart.to_python(data=True), namespace)
    exec('drawn = ' + chart.to_python(data=True).split('\n\n', 1)[1], namespace)
    drawn = namespace['drawn']
    assert to_js(drawn.options) == to_js(chart.options) and (drawn.width, drawn.theme) == ('600px', 'ink')
    short = chart.to_python()
    assert '{"x": 2, "value": 2}' in short and '{"x": 3' not in short and '# ... 7 more, all shown by to_python(data=True)' in short
    assert short.language == 'python' and short._repr_markdown_().startswith('```python\n')
    assert Chart({}).to_python() == 'import notecharts as nc\n\nnc.Chart({})'  # built-in settings stay out
    assert nc.Chart({}, height='60vh', pixel_ratio=2).to_python().endswith('nc.Chart({}, height="60vh", pixel_ratio=2)')


def test_to_js_registers_the_theme_and_maps_and_sets_the_options():
    import subprocess
    from conftest import NODE
    if NODE is None:
        pytest.skip('node is not installed')
    feature = {'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [0, 0]}, 'properties': {}}
    chart = Chart({'geo': {'map': feature}, 'series': [{'type': 'bar', 'data': [1, 2]}]}, theme='ink')
    stub = ('const done = {maps: {}}; const document = {getElementById: () => ({})};'
            'const echarts = {registerMap: (n, m) => done.maps[n] = m, registerTheme: (n, t) => done.theme = [n, t],'
            ' init: (dom, theme, opts) => { done.init = [theme, opts]; return {setOption: o => done.option = o}; }};')
    out = subprocess.run([NODE, '-e', stub + chart.to_js() + '\nconsole.log(JSON.stringify(done));'],
                         capture_output=True, text=True, encoding='utf-8', check=True).stdout
    done = json.loads(out)
    [name] = done['maps']
    assert done['maps'][name] == feature and done['option']['geo']['map'] == name
    assert done['theme'] == ['notecharts', THEMES['ink']] and done['init'] == ['notecharts', {'renderer': 'canvas'}]
    assert done['option']['series'] == chart.options['series']
    assert 'Oswald' in chart.to_js() and '700px wide, 500px high' in chart.to_js()
    assert '"dark"' in Chart({}, theme='echarts-dark').to_js() and 'registerTheme' not in Chart({}, theme='echarts').to_js()


def test_to_python_shortens_only_tables_not_other_lists_called_data():
    names = ['a', 'b', 'c', 'd', 'e', 'f']
    chart = Chart({'matrix': {'x': {'data': names}, 'body': {'data': [{'coord': [i, 0], 'value': n} for i, n in enumerate(names)]}},
                   'legend': {'data': names}, 'xAxis': {'type': 'category', 'data': names},
                   'dataset': {'source': [[i, i] for i in range(10)]},
                   'series': [{'type': 'line', 'data': list(range(10))}]})
    short = chart.to_python()
    assert short.count('"f"') == 3 and '{"coord": [5, 0], "value": "f"}' in short   # matrix headers, labels and legend whole
    assert short.count('# ...') == 3 and '"e"' not in short.split('"xAxis"')[1].split('"dataset"')[0]   # axis, source, series cut


@pytest.fixture
def opened(monkeypatch, tmp_path):
    """The pages show() opens in a web browser, none of which really opens."""
    pages = []
    monkeypatch.setattr(chart_module.webbrowser, 'open', lambda url: pages.append(Path(url2pathname(urlsplit(url).path))) or True)
    monkeypatch.setattr(chart_module.tempfile, 'tempdir', str(tmp_path))
    return pages


def test_show_displays_the_chart_in_a_notebook(monkeypatch, opened):
    shown = []
    monkeypatch.setattr(chart_module, 'get_ipython', lambda: SimpleNamespace(kernel=object()))
    monkeypatch.setattr(chart_module, 'display', shown.append)
    chart = bar([1, 2])
    assert chart.show() is None and shown == [chart] and not opened  # a value would show it a second time


@pytest.mark.parametrize('shell', [None, SimpleNamespace()], ids=['python', 'ipython terminal'])
def test_show_opens_each_chart_as_a_page_of_its_own_elsewhere(monkeypatch, opened, shell):
    monkeypatch.setattr(chart_module, 'get_ipython', lambda: shell)
    monkeypatch.setattr(chart_module.uuid, 'uuid4', lambda: SimpleNamespace(hex='0'))  # the same id in both pages
    charts = [bar([1, 2], title='Été'), bar([3, 4])]
    for chart in charts:
        assert chart.show() is None
    assert [page.read_text(encoding='utf-8') for page in opened] == [c.to_html(page=True, inline=False) for c in charts]
    monkeypatch.setenv('NOTECHARTS_OFFLINE', '1')
    charts[0].show()
    assert 'cdn.jsdelivr' not in opened[2].read_text(encoding='utf-8')


def test_show_says_where_the_page_is_when_no_browser_opens(monkeypatch, opened, tmp_path):
    monkeypatch.setattr(chart_module.webbrowser, 'open', lambda url: False)
    with pytest.warns(UserWarning, match='No web browser opened') as warned:
        bar([1, 2]).show()
    page, = tmp_path.glob('*.html')
    assert str(page) in str(warned[0].message) and warned[0].filename == __file__


@pytest.mark.parametrize('rows, plain', [
    ([[1, 'a'], [2.5, None]], [[1, 'a'], [2.5, None]]), ([[1.0], [float('nan')]], [[1.0], [None]]),
    ([{'a': 1.0}, {'a': float('inf')}], [{'a': 1.0}, {'a': None}]), ([[np.float64(1)], [np.int64(2)]], [[1.0], [2]]),
    ([[1], (2,)], [[1], [2]]), ([[1], [[2]]], [[1], [[2]]]), ([{'a': datetime.date(2024, 1, 2)}] * 2, [{'a': '2024-01-02'}] * 2)])
def test_rows_are_copied_and_made_plain(rows, plain):
    copy = to_plain(rows)
    assert copy == plain and json.dumps(copy) == json.dumps(plain)
    assert not any(a is b for a, b in zip(copy, rows))


def test_fonts_and_labels_in_rows_of_data_still_count():
    def found(row):
        return scan(Chart({'series': [{'type': 'line', 'data': [{'value': 1}, {'value': 2} | row]}]}).options)
    assert found({'fontFamily': 'Inter'}).fonts == ['Inter']
    assert 'labels' in found({'label': None}).parts and 'labels' not in found({}).parts
