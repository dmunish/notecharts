import datetime
import json
import pathlib
import re
import textwrap
import warnings
from decimal import Decimal

import numpy as np
import pandas as pd
import polars as pl
import pytest

from notecharts.chart import _fit_bands

from notecharts import bar, boxplot, heatmap, histogram, line, palette, pie, radar, scatter
from notecharts.js import JS, to_js
from notecharts.templates._layout import _NUMBER
from notecharts.themes import THEMES

FRAME = pd.DataFrame({'day': ['Mon', 'Tue', 'Wed', 'Thu'], 'sales': [1, 2, 3, 4],
                      'costs': [4, 3, 2, 1], 'team': ['w', 'x', 'y', 'z']})

LONG = pd.DataFrame({'epoch': [1, 2, 3, 4] * 2, 'loss': [0.9, 0.5, 0.3, 0.2, 0.8, 0.6, 0.5, 0.4],
                     'run': ['a'] * 4 + ['b'] * 4})

BUILDERS = {
    'bar': lambda **kw: bar(FRAME, x='day', y=['sales', 'costs'], **kw),
    'line': lambda **kw: line(x=['Mon', 'Tue'], y={'A': [1, 2], 'B': [3, 4]}, **kw),
    'scatter': lambda **kw: scatter(FRAME, x='sales', y='costs', **kw),
    'scatter3d': lambda **kw: scatter(x=[1, 2], y=[3, 4], z=[5, 6], **kw),
    'pie': lambda **kw: pie(FRAME, names='day', values='sales', **kw),
    'radar': lambda **kw: radar(FRAME[['team', 'sales', 'costs']], names='team', **kw),
    'grouped_line': lambda **kw: line(LONG, x='epoch', y='loss', group='run', **kw),
    'stacked_hbar': lambda **kw: bar(FRAME, x='day', y=['sales', 'costs'], stack=True, horizontal=True, **kw),
    'histogram': lambda **kw: histogram(FRAME, x='sales', bins=3, **kw),
    'boxplot': lambda **kw: boxplot(LONG, x='run', y='loss', **kw),
    'heatmap': lambda **kw: heatmap(FRAME[['sales', 'costs']].corr(), **kw),
}


LOOKS = [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme]


# Each template in one look, taking the looks in turn: every template and every look renders, without all their pairs.
@pytest.mark.parametrize('name, theme', [(name, LOOKS[i % len(LOOKS)]) for i, name in enumerate(BUILDERS)])
def test_templates_render_with_style_keywords(run_js, name, theme):
    result = run_js(BUILDERS[name](title='T', palette='Viridis_r',
                                   theme=theme, height=300))
    assert result['error'] is None
    assert result['options']['title'] == {'text': 'T'}
    assert result['theme']['title']  # the theme carries the styling


def test_data_frames_and_plain_values_build_the_same_chart():
    from_frame = bar(FRAME, x='day', y={'Sales': 'sales'})
    from_values = bar(x=FRAME['day'], y={'Sales': FRAME['sales']})
    rows = [{'day': d, 'Sales': s} for d, s in zip(FRAME['day'], FRAME['sales'])]
    assert from_frame.options['dataset']['source'] == rows
    assert [r['Sales'] for r in from_values.options['dataset']['source']] == FRAME['sales'].tolist()


def test_options_deep_merge_and_a_series_dict_applies_to_every_series():
    chart = bar(x=['a', 'b'], y={'A': [1, 2], 'B': [3, 4]},
                options={'legend': {'top': 0}, 'series': {'label': {'show': True}}})
    assert chart.options['legend'] == {'show': True, 'type': 'scroll', 'top': 0}
    assert all(s['label'] == {'show': True} and s['type'] == 'bar' for s in chart.options['series'])


def test_radar_axis_maximums():
    chart = radar(axes=['speed', 'power', 'skill'], values={'A': [1, 2, 3]}, max=[10])
    assert chart.options['radar']['indicator'] == [{'name': 'speed', 'max': 10}, {'name': 'power'}, {'name': 'skill'}]
    chart = radar(axes=['speed', 'power'], values={'A': [1, 2]}, max={'power': 5})
    assert chart.options['radar']['indicator'] == [{'name': 'speed'}, {'name': 'power', 'max': 5}]


def test_columns_of_different_lengths_are_rejected():
    with pytest.raises(ValueError, match='differ in length'):
        line(x=['a', 'b', 'c'], y=[1, 2])


TIPS = pd.DataFrame({'day': ['Mon', 'Mon', 'Mon', 'Tue'], 'tip': [5, 3, 9, 2], 'time': ['noon', 'night', 'noon', 'noon']})


@pytest.mark.parametrize('build, message', [
    (lambda: bar(TIPS, x='day', y='tip'), "x has 'Mon' more than once, .*"
     r"df.groupby\('day', as_index=False\)\['tip'\].sum\(\); or pass group="),
    (lambda: bar(TIPS, x='day', y={'Tips': 'tip'}, horizontal=True, stack=True), "'Mon' more than once"),
    (lambda: bar(TIPS, x='day', y='tip', group='time', stack=True), "'Mon' more than once in the group 'noon'.*"
     r"df.groupby\(\['time', 'day'\], as_index=False\)\['tip'\].sum\(\)\.$"),
    (lambda: bar(x=['a', 'b', 'a'], y=[1, 2, 3]), "'a' more than once, .* to one per bar first; or"),
    (lambda: bar(x=[1.0, None, np.nan], y=[1, 2, 3], group=['g'] * 3), 'None more than once'),
    (lambda: TIPS.set_index('day')['tip'].plot.bar(backend='notecharts'),
     r"The index has 'Mon' more than once, .*df.groupby\(level=0\)\['tip'\].sum\(\)"),
    (lambda: bar(TIPS.set_index('day')['tip']), r'The index has .*series.groupby\(level=0\).sum\(\)'),
])
def test_bars_that_would_cover_each_other_are_rejected(build, message):
    # ECharts draws them all at the category, so only the last shows: Monday read 9.
    with pytest.raises(ValueError, match=message):
        build()


def test_repeated_categories_are_fine_while_each_series_has_one_bar_there():
    bar(TIPS.drop(index=2), x='day', y='tip', group='time')
    bar(x=['Mon', 'Mon'], y={'a': [5, None], 'b': [None, 3]})  # a missing value draws no bar
    line(TIPS, x='day', y='tip')


DAYS = pd.Index(['Mon', 'Tue', 'Wed', 'Thu'], name='day')
SALES = pd.Series([1, 2, 3, 4], index=DAYS, name='sales')


@pytest.mark.parametrize('build', [
    lambda f, c: bar(f, x=c(0), y=c(1)),
    lambda f, c: bar(f, x=c(0), y=c(1), group=c(3), stack=True),
    lambda f, c: line(f, x=c(0), y=[c(1), c(2)]),
    lambda f, c: line(f, x=c(0), y={'a': c(1)}),
    lambda f, c: scatter(f, x=c(1), y=c(2), group=c(0)),
    lambda f, c: histogram(f, x=c(1)),
    lambda f, c: boxplot(f, x=c(0), y=c(1)),
    lambda f, c: boxplot(f, y=[c(1), c(2)]),
    lambda f, c: heatmap(f, x=c(0), y=c(3), value=c(1)),
    lambda f, c: pie(f, names=c(0), values=c(1)),
    lambda f, c: radar(f, axes=[c(1), c(2)], names=c(0), max={c(1): 5}),
    lambda f, c: radar(f, names=c(0)) if c(0) == 0 else radar(f, axes=['1', '2', '3'], names='0'),
])
def test_columns_can_have_names_that_are_not_strings(build):
    numbered = pd.DataFrame({0: ['a', 'b'], 1: [1, 2], 2: [3, 4], 3: [5, 6]})
    expected = to_js(build(numbered.rename(columns=str), str).options)
    assert to_js(build(numbered, int).options) == expected
    assert to_js(build(numbered, np.int64).options) == expected
    assert to_js(build(numbered.to_dict('list'), int).options) == expected


@pytest.mark.parametrize('data', [FRAME, pl.from_dict(FRAME.to_dict('list')), FRAME.to_dict('list')], ids=['pandas', 'polars', 'dict'])
@pytest.mark.parametrize('build', [
    lambda f: bar(f, x='day', y='sale'), lambda f: bar(f, x='sale', y='sales'), lambda f: line(f, x='day', y=['costs', 'sale']),
    lambda f: line(f, y={'a': 'sale'}), lambda f: scatter(f, x='sales', y='costs', group='sale'),
    lambda f: histogram(f, x='sale'), lambda f: boxplot(f, x='day', y='sale'), lambda f: heatmap(f, x='day', y='team', value='sale'),
    lambda f: pie(f, names='sale', values='sales'), lambda f: radar(f, axes=['sale']), lambda f: radar(f, axes=['sales'], names='sale'),
])
def test_a_column_that_does_not_exist_is_named_beside_those_that_do(build, data):
    with pytest.raises(ValueError, match="^data has no column 'sale'. It has 'day', 'sales', 'costs', 'team'.$"):
        build(data)


def test_the_first_level_of_a_multiindex_finds_its_column():
    sums = FRAME.groupby('day').agg({'sales': ['sum', 'max']}).reset_index()
    assert bar(sums, x='day', y={'a': sums['sales', 'sum']}).options['dataset']['source'][0] == {'day': 'Mon', 'a': 1}


def test_errors_shorten_long_lists_of_columns():
    with pytest.raises(ValueError, match="^data has no column 0. It has 'c0', .*, 'c19' and 480 more.$"):
        bar(pl.DataFrame({f'c{i}': [1] for i in range(500)}), x='c0', y=0)


def test_a_column_name_needs_data_with_columns():
    with pytest.raises(ValueError, match="'day' looks like a column, but there is no data"):
        bar(SALES, x='day')


def test_a_series_array_or_list_as_data_is_the_values():
    def same(chart, expected):
        assert to_js(chart.options) == to_js(expected.options)

    same(histogram(range(4), bins=2), histogram([0, 1, 2, 3], bins=2))
    same(boxplot(range(4)), boxplot([0, 1, 2, 3]))
    same(line(x=range(3), y={'a': range(3)}), line(x=[0, 1, 2], y={'a': [0, 1, 2]}))
    same(radar(axes=['a', 'b'], values={'r': range(2)}), radar(axes=['a', 'b'], values={'r': [0, 1]}))
    for template in (bar, line):
        same(template(range(3)), template([0, 1, 2]))
        same(template(SALES), template(FRAME, x='day', y='sales'))
        for values in ([3, 1, 2], (3, 1, 2), np.array([3, 1, 2])):
            same(template(values), template(x=[0, 1, 2], y=[3, 1, 2]))
        same(template(pl.Series('sales', [3, 1])), template(x=[0, 1], y={'sales': [3, 1]}))
        same(template(pd.Series([3, 1])), template(x=pd.Series([0, 1], name='index'), y=[3, 1]))
    same(histogram(SALES, bins=2), histogram(FRAME, x='sales', bins=2))
    same(histogram([1, 2, 4]), histogram(x=[1, 2, 4]))
    same(boxplot(SALES), boxplot(FRAME, y='sales'))
    same(pie(SALES), pie(FRAME, names='day', values='sales'))
    same(pie(np.array([3, 1])), pie(values=[3, 1]))


def test_x_is_the_pandas_index_or_else_a_count():
    def rows(chart):
        return chart.options['dataset']['source']

    indexed = FRAME.set_index('day')
    for template in (bar, line):
        assert rows(template(indexed, y='sales')) == rows(template(FRAME, x='day', y='sales'))
        assert rows(template(y={'A': SALES})) == rows(template(FRAME, x='day', y={'A': 'sales'}))
        for data in (pl.DataFrame({'sales': [3, 1]}), {'sales': [3, 1]}, {'sales': np.array([3, 1])}):
            assert rows(template(data, y='sales')) == [{'x': 0, 'sales': 3}, {'x': 1, 'sales': 1}]
        assert rows(template(y=(v for v in [3, 1]))) == [{'x': 0, 'value': 3}, {'x': 1, 'value': 1}]
    assert line(indexed, y='sales', group='team').options['series'][0]['data'] == [['Mon', 1]]
    assert line(pd.Series([1, 2], index=pd.date_range('2025', periods=2))).options['xAxis']['type'] == 'time'
    with pytest.raises(ValueError, match='different indexes'):
        line(y={'a': SALES, 'b': SALES[::-1]})


def test_a_series_called_x_keeps_its_categories():
    assert bar(x=['a', 'b'], y={'x': [1, 2]}).options['dataset']['source'] == [{'x_': 'a', 'x': 1}, {'x_': 'b', 'x': 2}]


@pytest.mark.parametrize('index, labels', [
    (pd.PeriodIndex(['2025-02', '2025-01', '2025-03'], freq='M'), ['2025-02', '2025-01', '2025-03']),
    (pd.IntervalIndex.from_breaks([0, 1, 2, 3]), ['(0, 1]', '(1, 2]', '(2, 3]']),
])
def test_periods_and_intervals_are_categories_in_the_order_given(index, labels):
    counts = pd.Series([3, 1, 2], index=index, name='n')
    frame = counts.rename_axis('when').reset_index()
    for template in (bar, line):
        for chart in (template(counts), template(frame, x='when', y='n')):
            assert chart.options['xAxis']['type'] == 'category'
            assert [list(row.values()) for row in chart.options['dataset']['source']] == [*map(list, zip(labels, [3, 1, 2]))]
    assert [row['name'] for row in pie(counts).options['series'][0]['data']] == labels


def test_pies_label_their_slices_instead_of_a_legend():
    options = pie({'a': 2, 'b': 1}).options
    assert 'legend' not in options and options['series'][0]['label']['formatter'] == '{b} {d}%'
    own = pie({'a': 2}, options={'legend': {}, 'series': {'label': {'formatter': '{c}'}}}).options
    assert own['legend'] == {'type': 'scroll'} and own['series'][0]['label']['formatter'] == '{c}'
    assert pie({'a': 2}, options={'legend': {'type': 'plain'}}).options['legend']['type'] == 'plain'


def test_pies_warn_when_more_than_ten_slices_repeat_their_colours():
    sizes = pd.Series(range(1, 13), index=[f'Item {i}' for i in range(12)])
    with pytest.warns(UserWarning, match='12 slices, and its colours repeat past 10') as caught:
        chart = pie(sizes)
    assert len(caught) == 1 and len(chart.options['series'][0]['data']) == 12  # drawn as given
    example = str(caught[0].message).split(':\n')[1].split('Or give')[0]
    exec(textwrap.dedent(example), {'sizes': sizes, 'pie': pie})  # runs, without a warning
    with pytest.warns(UserWarning, match='past 6'):
        pie(sizes, theme='ink')
    with pytest.warns(UserWarning, match='past 3'):
        pie(sizes, palette=['red', 'green', 'blue'])
    for quiet in (dict(data=sizes[:10]), dict(data=sizes[:10], theme='ink'), dict(data=sizes, palette='Viridis'),
                  dict(data=sizes, options={'color': palette('Teal', 12)})):
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            pie(**quiet)


def test_pies_name_their_slices_by_the_label_or_the_index():
    rows = [{'name': 'a', 'value': 2}, {'name': 'b', 'value': 1}]
    for chart in (pie({'a': 2, 'b': 1}), pie(values={'a': 2, 'b': 1}), pie(pd.Series(list('aab')).value_counts()),
                  pie(pd.DataFrame({'n': [2, 1]}, index=['a', 'b']), values='n')):
        assert chart.options['series'][0]['data'] == rows
    # ECharts leaves a slice named true or false blank.
    assert [r['name'] for r in pie(pd.Series([True, True, False]).value_counts()).options['series'][0]['data']] == ['True', 'False']


@pytest.mark.parametrize('build', [
    lambda f: bar(f, x='day', y=['a', 'b']), lambda f: bar(f, x='day', y='a', group='day'), lambda f: line(f, x='a', y='b'),
    lambda f: line(f, x='a', y='b', group='day'), lambda f: scatter(f, x='a', y='b'), lambda f: histogram(f, x='a', bins=3),
    lambda f: histogram(f, x='a', bins=list(f['a'])[:3]), lambda f: boxplot(f, y=['a', 'b']), lambda f: boxplot(f, x='day', y='a'),
    lambda f: heatmap(f, x='day', y='day', value='a'), lambda f: heatmap(f[['a', 'b']]), lambda f: pie(f, names='day', values='a'),
    lambda f: pie(dict(zip('wxyz', f['a']))), lambda f: radar(f, axes=['a', 'b'], names='day', max=f['b'][1]),
])
@pytest.mark.parametrize('library', [pd, pl])
def test_decimals_draw_like_floats(build, library):
    values = {'day': list('mtwf'), 'a': ['0.10', '0.25', '1.50', '9.75'], 'b': ['-1.5', '2.5', '3.5', '4.25']}
    frames = [library.DataFrame({'day': values['day'], 'a': [*map(number, values['a'])], 'b': [*map(number, values['b'])]})
              for number in (Decimal, float)]
    assert to_js(build(frames[0]).options) == to_js(build(frames[1]).options)


def test_templates_leave_out_decimals_that_are_not_numbers():
    values = [Decimal('NaN'), Decimal('1'), Decimal('Infinity'), Decimal('3')]
    assert histogram(values, bins=1).options['series'][0]['data'] == [[1, 3, 2]]
    assert boxplot(values).options['series'][0]['data'] == [[1, 1.5, 2, 2.5, 3]]
    assert heatmap(x=list('abcd'), y=['r'] * 4, value=values).options['visualMap']['max'] == 3


NULLABLE = pd.DataFrame({'day': pd.Series(['Mon', 'Tue', 'Wed', pd.NA], dtype='string'),
                         'n': pd.Series([1, pd.NA, 3, 4], dtype='Int64'), 'f': pd.Series([0.5, 1.5, pd.NA, 2.5], dtype='Float64'),
                         'flag': pd.Series([True, False, pd.NA, True], dtype='boolean')})


@pytest.mark.parametrize('build', [
    lambda f: bar(f, x='day', y=['n', 'f']), lambda f: bar(f, x='day', y='n', group='flag'), lambda f: bar(f['n']),
    lambda f: line(f, x='n', y='f'), lambda f: line(f, x='day', y='n', group='flag'),
    lambda f: scatter(f, x='n', y='f', group='day'), lambda f: histogram(f, x='n', bins=2), lambda f: boxplot(f, x='flag', y='f'),
    lambda f: boxplot(f, y=['n', 'f']), lambda f: heatmap(f, x='day', y='flag', value='n'), lambda f: heatmap(f[['n', 'f']]),
    lambda f: pie(f, names='day', values='n'), lambda f: radar(f, axes=['n', 'f'], names='day'),
])
def test_nullable_columns_draw_like_columns_with_none(build):
    def drawn(frame):
        return to_js(build(frame).options).replace('<NA>', 'None').replace('\\u003cNA\\u003e', 'None')
    expected = NULLABLE.astype(object).mask(NULLABLE.isna(), None)
    assert drawn(NULLABLE) == drawn(expected)


@pytest.mark.parametrize('build, message', [
    (lambda: bar(FRAME, x='day'), r'bar\(\) needs y'), (lambda: line(), r'line\(\) needs y'),
    (lambda: line(FRAME, x='day', group='team'), r'line\(\) needs y'),
    (lambda: scatter(SALES), r'scatter\(\) needs x and y'), (lambda: scatter(FRAME, x='sales'), r'scatter\(\) needs y'),
    (lambda: histogram(FRAME), r'histogram\(\) needs x'), (lambda: boxplot(FRAME, x='day'), r'boxplot\(\) needs y'),
    (lambda: heatmap(), r'heatmap\(\) needs x and y and value'), (lambda: heatmap(FRAME, x='day', y='team'), 'needs value'),
    (lambda: pie(FRAME, names='day'), r'pie\(\) needs values'), (lambda: radar(), r'radar\(\) needs axes and values'),
    (lambda: radar(values={'A': [1]}), r'radar\(\) needs axes:'),
])
def test_a_missing_argument_is_named(build, message):
    with pytest.raises(TypeError, match=message):
        build()


TEXT = pd.DataFrame({'day': ['Mon', 'Tue'], 'sales': [1, 2], 'txt': ['a', 'b'], 'price': ['1,200', '300'],
                     'date': pd.to_datetime(['2024-01-01', '2024-01-02'])})


@pytest.mark.parametrize('build, message', [
    (lambda: line(TEXT, 'day', 'txt'), "line() draws numbers, but 'txt' holds text, such as 'a'"),
    (lambda: line(TEXT, 'day', ['sales', 'txt']), "'txt' holds text"),
    (lambda: bar(TEXT, 'day', 'price', group='txt'), "'price' holds text, such as '1,200'"),
    (lambda: bar(TEXT, 'day', 'txt', horizontal=True), 'options={"xAxis": {"type": "category"}}'),
    (lambda: line(TEXT, 'day', 'txt', facet='day'), "'txt' holds text"),
    (lambda: scatter(TEXT, 'day', 'sales'), "'day' holds text"),
    (lambda: scatter(TEXT, 'date', 'sales'), '\'date\' holds dates, such as \'2024-01-01T00:00:00\'. Give it numbers, or give '
                                             'the axis its type: options={"xAxis": {"type": "time"}}'),
    (lambda: histogram(TEXT, 'txt'), "histogram() draws numbers, but 'txt'"),
    (lambda: boxplot(TEXT, 'day', 'txt'), "'txt' holds text"),
    (lambda: boxplot(TEXT, y=['sales', 'txt']), "'txt' holds text"),
    (lambda: heatmap(TEXT, 'day', 'day', value='txt'), "'txt' holds text"),
    (lambda: pie(TEXT, 'day', 'txt'), "'txt' holds text"),
    (lambda: radar(TEXT[['sales', 'txt']]), 'holds text'),
])
def test_text_and_dates_where_numbers_are_drawn_are_rejected(build, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        build()


@pytest.mark.parametrize('y', [
    [Decimal('1.5'), None], [True, False], [None, None], ['1', '2.5'], [1, '-'], [np.float32(1), np.nan], [pd.NA, 1],
])
def test_what_echarts_draws_as_a_number_or_a_gap_is_taken(y):
    for build in (line, bar):
        build(x=['a', 'b'], y=y)
        build(x=['a', 'b'], y=y, group=['g', 'g'])


def test_an_axis_given_a_type_takes_text_and_dates():
    line(TEXT, 'day', 'txt', options={'yAxis': {'type': 'category'}})
    scatter(TEXT, 'day', 'sales', options={'xAxis': {'type': 'category'}})
    scatter(TEXT, 'date', 'sales', options={'xAxis': {'type': 'time'}})


@pytest.mark.parametrize('build', [
    lambda none: bar(none, 'day', 'sales'), lambda none: line(none, 'day', 'sales', facet='txt'), lambda none: line([]),
    lambda none: scatter(none, 'sales', 'sales', group='day'), lambda none: histogram(none, 'sales', facet='day'),
    lambda none: boxplot(none, 'day', 'sales'), lambda none: heatmap(none[['sales']]), lambda none: pie(none, 'day', 'sales'),
    lambda none: radar(none[['sales']]),
])
def test_data_without_rows_warns_where_the_chart_is_made(build):
    with pytest.warns(UserWarning, match='no rows') as caught:
        build(TEXT[:0])
    assert [warning.filename for warning in caught] == [__file__]


def test_group_makes_one_series_per_value():
    for chart in (line(LONG, x='epoch', y='loss', group='run'), scatter(LONG, x='epoch', y='loss', group='run')):
        assert [(s['name'], len(s['data'])) for s in chart.options['series']] == [('a', 4), ('b', 4)]


def test_line_axis_follows_the_data():
    def axis(x):
        return line(x=x, y=[1, 2]).options['xAxis']['type']
    assert axis([1, 2]) == 'value'
    assert axis([datetime.date(2024, 1, 1), datetime.date(2024, 1, 2)]) == 'time'
    assert axis(['Mon', 'Tue']) == 'category'
    for unit in ('ns', 'us', 'D'):
        dates = np.array(['2025-01-01', '2025-01-02'], dtype=f'datetime64[{unit}]')
        assert axis(dates) == axis(list(dates)) == 'time'


def test_only_lines_with_isolated_points_ask_for_their_dots():
    def shown(*args, **kwargs):
        return [s['symbol'].js.split('Set(')[1][:-2] if isinstance(s.get('symbol'), JS) else s.get('showSymbol')
                for s in line(*args, **kwargs).options['series']]

    nan = float('nan')
    for y, isolated in [([5], '[0]'), ([1, None, 3], '[0, 2]'), ([1, 2, nan, 4], '[3]'), ([None, 5, None, 1, 2], '[1]'),
                        (pd.Series([1, None, 3], dtype='Int64'), '[0, 2]')]:
        assert shown(y) == [isolated]
    for y in ([1, 2, 3], [None, 1, 2, None, 3, 4, None], [None, None]):
        assert shown(y) == [False]
    assert shown(x=pd.date_range('2025', periods=3), y={'a': [1, 2, 3], 'b': [1, None, 3]}) == [False, '[0, 2]']
    assert shown(x=pd.to_datetime(['2025-01-01', None, '2025-01-03']), y=[1, 2, 3]) == ['[0, 2]']  # a point without an x breaks the line too
    assert shown({'x': [1, 2, 3], 'y': [1, 2, 3], 'g': list('aab')}, x='x', y='y', group='g') == [False, '[0]']
    assert shown(x=list('abc'), y=[1, None, 3]) == [None]  # categories keep ECharts' dots
    assert shown([1, None, 3], options={'series': {'showSymbol': True}}) == [True]
    for own in ({'symbol': 'diamond'}, {'connectNulls': True}):  # the dots are the user's, or no gap is left
        assert shown([1, None, 3], options={'series': own}) == [False]


def test_horizontal_bars_put_categories_on_the_y_axis():
    options = bar(FRAME, x='day', y='sales', horizontal=True, stack=True).options
    assert options['yAxis'] == {'type': 'category', 'inverse': True}
    assert options['series'][0]['encode'] == {'x': 'sales', 'y': 'day'}
    assert options['series'][0]['stack'] == 'total'


def test_histogram_counts_and_skips_missing_values():
    data = histogram(x=[0, 1, 1, 2, 3, None, float('nan')], bins=3).options['series'][0]['data']
    assert data == [[0, 1, 1], [1, 2, 2], [2, 3, 2]]  # the top edge falls in the last bin
    data = histogram(x=[0.5, 1.5, 9], bins=[0, 1, 2]).options['series'][0]['data']
    assert data == [[0, 1, 1], [1, 2, 1]]


def test_histogram_rounds_its_outer_edge_labels():
    # The axis ends on the data's own edges, which ECharts would label as 0.23418876...
    axis = histogram(x=[0.2341887677, 0.4, 0.5905429764]).options['xAxis']
    assert axis['axisLabel']['formatter'] is _NUMBER and axis['axisLabel']['hideOverlap']


def test_templates_reclaim_the_bands_they_leave_empty():
    assert _fit_bands(line(x=[1, 2], y=[3, 4]).options)['grid'] == {'top': 40, 'bottom': 24}  # no title, no legend
    assert 'grid' not in _fit_bands(line(x=[1, 2], y={'a': [3, 4], 'b': [4, 5]}, title='T').options)
    assert _fit_bands(heatmap(x=['a', 'b'], y=['c', 'd'], value=[1, 2], title='T').options)['grid'] == {'bottom': 80}  # its key


@pytest.mark.parametrize('name', ['editorial', 'ink', 'ink-dark', 'studio'])
def test_a_legend_above_the_plot_sits_under_the_title_and_the_plot_under_what_shows(name):
    from notecharts.themes import look_of
    look, theme = look_of(name), THEMES[name]
    # The theme's legend sits under a one-line title, not a subtitle's height lower.
    assert theme['legend']['top'] - theme['title']['top'] - theme['title']['textStyle']['fontSize'] <= 20
    grouped = bar(FRAME, x='day', y=['sales', 'costs'], title='T', theme=name)
    assert _fit_bands(grouped.options, look) == grouped.options
    full = look.bands()
    untitled = _fit_bands(bar(FRAME, x='day', y=['sales', 'costs'], theme=name).options, look)
    assert untitled['legend']['top'] == look.head and untitled['grid'] == {'top': full['top'] - look.title}  # was over the plot
    single = _fit_bands(bar(FRAME, x='day', y='sales', title='T', theme=name).options, look)
    assert single['grid'] == {'top': full['top'] - look.legend}  # no legend row waits empty, and the bottom stays
    subtitled = _fit_bands(grouped.with_options({'title': {'subtext': 'S'}}).options, look)
    assert subtitled['legend']['top'] == full['legend'] + look.subtitle and subtitled['grid'] == {'top': full['top'] + look.subtitle}
    keyed = heatmap(x=['a', 'b'], y=['c', 'd'], value=[1, 2], theme=name).options  # the key sits beside the title
    assert _fit_bands(keyed, look)['grid'] == {'top': full['top'] - look.legend}


def test_a_title_and_the_legend_under_it_start_at_the_plots_edge():
    # ECharts pads both by 5 px; only the legend made up for it, so the title sat 4 to 6 px further in.
    from notecharts.themes import LOOKS
    for look in (look for look in LOOKS.values() if look.above):
        theme = look.theme()
        for part in (theme['title'], theme['legend']):
            assert part['left'] == theme['grid']['left'] and part['padding'] == [5, 0]


def test_academic_axis_names_take_room_only_when_given():
    theme = THEMES['academic']
    assert theme['grid']['outerBoundsContain'] == 'all' and theme['grid']['bottom'] < THEMES['light']['grid']['bottom']
    assert theme['grid']['top'] - theme['title']['top'] - theme['title']['textStyle']['fontSize'] <= 20


def test_boxplot_quartiles_and_outliers_match_numpy():
    values = list(np.random.default_rng(0).normal(size=200)) + [8.0]
    options = boxplot(y=values).options
    low, q1, median, q3, high = options['series'][0]['data'][0]
    assert np.allclose([q1, median, q3], np.percentile(values, [25, 50, 75]))
    assert ['value', 8.0] in options['series'][1]['data'] and high < 8.0


def test_boxplot_keeps_a_slot_for_a_group_without_values():
    grouped = boxplot(x=['a', 'a', 'b', 'b', 'c'], y=[None, float('nan'), 1, 3, 2]).options
    columns = boxplot({'a': [None, None], 'b': [1, 3]}, y=['a', 'b']).options
    for options, names in ((grouped, ['a', 'b', 'c']), (columns, ['a', 'b'])):
        assert options['xAxis']['data'] == names
        assert options['series'][0]['data'][:2] == [[None] * 5, [1, 1.5, 2.0, 2.5, 3]]
    assert boxplot([None]).options['series'][0]['data'] == [[None] * 5]


def test_heatmap_uses_a_centred_diverging_scale_only_across_zero():
    correlation = heatmap(FRAME[['sales', 'costs']].corr()).options['visualMap']
    counts = heatmap(x=['a', 'b'], y=['c', 'd'], value=[1, 5]).options['visualMap']
    assert (correlation['min'], correlation['max']) == (-1, 1)
    assert (counts['min'], counts['max']) == (1, 5)
    assert correlation['inRange']['color'] and 'inRange' not in counts  # the theme's gradientColor


@pytest.mark.parametrize('theme', ['light', 'dark', 'studio', {'backgroundColor': '#202020'}])
def test_heatmap_centres_its_diverging_scale_on_the_theme_surface(theme):
    # A pale middle glares on a dark card; the surface makes values near zero recede on any look.
    colors = heatmap(x=['a', 'b'], y=['c', 'd'], value=[-1, 1], theme=theme).options['visualMap']['inRange']['color']
    surface = theme['backgroundColor'] if isinstance(theme, dict) else THEMES[theme]['backgroundColor']
    assert len(colors) == 7 and colors[3] == surface


def test_heatmap_rotates_column_labels_only_when_they_cannot_fit():
    def rotation(columns):
        return heatmap(x=columns, y=['r'] * len(columns), value=[1] * len(columns)).options['xAxis']['axisLabel']['rotate']
    assert rotation([str(h) for h in range(24)]) == 0               # 24 hours fit side by side
    assert rotation(['bill_length', 'bill_depth', 'flipper']) == 0
    assert rotation([f'feature_{i}' for i in range(10)]) == 45


def test_numeric_line_axes_start_at_the_data_without_thousands_separators():
    axis = line(x=list(range(2010, 2025)), y=list(range(15))).options['xAxis']
    assert axis['scale'] is True
    # 2024 ends the axis between two ticks, three years apart, so it has no label
    assert axis['axisLabel']['formatter'].js == "function (v) { return [2024].includes(v) ? '' : String(v); }"
    assert axis['axisPointer']['label']['formatter'].js == 'function (p) { return String(p.value); }'


@pytest.mark.parametrize('years, ends', [
    (range(1880, 2024), [1880, 2023]), (range(-37, 48), [-37, 47]), (range(0, 101), []), ([0.1, 0.4, 0.9], [0.1, 0.9])])
def test_a_number_line_axis_ends_at_its_data(years, ends):
    axis = line(x=list(years), y=[1] * len(years)).options['xAxis']
    assert (axis['min'], axis['max']) == ('dataMin', 'dataMax')
    label = axis['axisLabel']['formatter'].js
    assert (json.loads(re.search(r'\[.*\]', label)[0]) if '[' in label else []) == ends


def test_a_number_line_axis_leaves_one_value_room_and_yields_to_options():
    assert 'min' not in line(x=[5], y=[1]).options['xAxis']
    axis = line(x=[1880, 2023], y=[1, 2], options={'xAxis': {'min': 1850}}).options['xAxis']
    assert (axis['min'], axis['max']) == (1850, 'dataMax')
    # An end the options state is labelled, even where the data ends too
    axis = line(x=[1880, 2023], y=[1, 2], options={'xAxis': {'min': 1880, 'interval': 30}}).options['xAxis']
    assert '[2023]' in axis['axisLabel']['formatter'].js


def test_number_line_panels_share_the_ends_of_all_the_data():
    df = pd.DataFrame({'x': [1950, 1880, 2023], 'y': [1, 2, 3], 'g': ['one', 'two', 'two']})
    for axis in line(df, 'x', 'y', facet='g').options['xAxis']:
        assert (axis['min'], axis['max']) == (1880, 2023)
        assert '[1880,2023]' in axis['axisLabel']['formatter'].js


@pytest.mark.parametrize('name', BUILDERS)
def test_legends_scroll_on_one_row(name):
    # ECharts takes a legend's subtype from the option, so the theme can't make it scroll.
    options = BUILDERS[name]().options
    assert 'legend' not in options or options['legend']['type'] == 'scroll'


def test_boxes_share_one_colour():
    chart = boxplot(LONG, x='run', y='loss', palette='Viridis')
    assert 'colorBy' not in chart.options['series'][0]
    assert len(chart.options['color']) == 1


def test_theme_grid_uses_echarts_6_outer_bounds():
    grid = THEMES['light']['grid']
    assert 'containLabel' not in grid  # deprecated in ECharts 6
    assert (grid['outerBoundsMode'], grid['outerBoundsContain']) == ('same', 'axisLabel')


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_left_align_titles(name):
    # A title reads first; left-aligned, it starts where the eye does and lines up with the source line.
    assert THEMES[name]['title']['left'] != 'center'


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_override_the_echarts_side_opposite_the_one_they_set(name):
    # ECharts 6's own positions. A theme merges over them without the clean-up an option gets, so a
    # theme's right beside the default left squeezes the component between the two.
    defaults = {'toolbox': {'left': 'right', 'top': 'top'}, 'legend': {'left': 'center', 'bottom': 8},
                'visualMap': {'left': 0, 'bottom': 0}}
    for component, default in defaults.items():
        style = THEMES[name].get(component, {})
        for side, opposite in [('left', 'right'), ('right', 'left'), ('top', 'bottom'), ('bottom', 'top')]:
            if side in style and opposite in default:
                assert opposite in style, f'{component} sets {side} but keeps ECharts\' {opposite}'


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_keep_text_at_least_12px(name):
    def sizes(node):
        if isinstance(node, dict):
            return [v for k, v in node.items() if k == 'fontSize'] + [s for v in node.values() for s in sizes(v)]
        return []
    assert min(sizes(THEMES[name])) >= 12


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_style_date_and_log_axes_like_the_others(name):
    # Four looks left dates to ECharts' dark grey: 2.5:1 on studio's background.
    assert THEMES[name]['timeAxis'] == THEMES[name]['categoryAxis']
    assert THEMES[name]['logAxis'] == THEMES[name]['valueAxis']


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_colour_the_toolbox_and_zoom_slider(name):
    # Every colour ECharts would otherwise draw in its own blue.
    paths = ['toolbox.iconStyle.borderColor', 'toolbox.emphasis.iconStyle.borderColor',
             'dataZoom.borderColor', 'dataZoom.fillerColor', 'dataZoom.textStyle.color',
             'dataZoom.handleStyle.color', 'dataZoom.handleStyle.borderColor', 'dataZoom.moveHandleStyle.color',
             'dataZoom.brushStyle.color', 'dataZoom.dataBackground.lineStyle.color',
             'dataZoom.dataBackground.areaStyle.color', 'dataZoom.selectedDataBackground.lineStyle.color',
             'dataZoom.selectedDataBackground.areaStyle.color', 'dataZoom.emphasis.handleStyle.borderColor',
             'dataZoom.emphasis.moveHandleStyle.color']

    def has(path):
        node = THEMES[name]
        for key in path.split('.'):
            if not isinstance(node, dict) or key not in node:
                return False
            node = node[key]
        return True
    assert [p for p in paths if not has(p)] == []


def _lab(color: str) -> tuple[float, float, float]:
    r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
               for x in (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    xyz = ((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b,
           (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883)
    fx, fy, fz = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _delta_e(a: str, b: str) -> float:
    """CIELAB ΔE76: rough, but enough to tell colours that run together from ones that don't."""
    return sum((x - y) ** 2 for x, y in zip(_lab(a), _lab(b))) ** 0.5


def _contrast(a: str, b: str) -> float:
    def luminance(color):
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_draw_gauge_text_readable_on_their_surface(name):
    # Unstyled, a gauge's value is ECharts' dark grey, which vanishes on a dark surface.
    theme = THEMES[name]
    gauge = theme.get('gauge', {})
    for part in ('detail', 'title', 'axisLabel'):
        assert _contrast(gauge.get(part, {}).get('color', '#464646'), theme['backgroundColor']) >= 4.5, part


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_keep_the_series_they_are_for_apart(name):
    # Paper is monochrome and meant for three series at most; its old mid and light greys ran together (ΔE 21).
    colors = THEMES[name]['color'][:3 if name.startswith('ink') else 4]
    assert min(_delta_e(a, b) for i, a in enumerate(colors) for b in colors[i + 1:]) >= 24


@pytest.mark.parametrize('name', ['ink', 'ink-dark'])
def test_ink_keeps_its_series_colours_grey(name):
    # Lightness ranks importance in ink; a coloured series reads as a highlight nobody asked for.
    chroma = [(a * a + b * b) ** 0.5 for _, a, b in map(_lab, THEMES[name]['color'])]
    assert max(chroma) <= 10


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'gradientColor' in theme])
def test_looks_run_their_sequential_scale_one_way_in_lightness(name):
    # Two stops of equal lightness read as categories, not as more or less.
    lightness = [_lab(c)[0] for c in THEMES[name]['gradientColor']]
    steps = [b - a for a, b in zip(lightness, lightness[1:])]
    assert all(d > 2 for d in steps) or all(d < -2 for d in steps)


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items()
                                  if isinstance(theme, dict) and isinstance(theme.get('legend', {}).get('top'), int)])
def test_looks_with_a_top_legend_keep_axis_names_clear_of_it(name):
    # A y-axis name sits nameGap above the plot; too close to the legend, it reads as a second legend row.
    theme = THEMES[name]
    legend = theme['legend']
    legend_bottom = legend['top'] + max(legend.get('itemHeight', 14), legend['textStyle'].get('fontSize', 12))
    name_top = theme['grid']['top'] - theme['valueAxis'].get('nameGap', 15) - 12
    assert name_top - legend_bottom >= 6


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict) and 'title' in theme])
def test_looks_that_outline_bars_keep_the_outline_off_legend_chips(name):
    # A legend chip inherits its series' border, which fills a thin chip and hides the series colour.
    theme = THEMES[name]
    if theme.get('bar', {}).get('itemStyle', {}).get('borderWidth'):
        assert theme['legend'].get('itemStyle', {}).get('borderWidth') == 0


@pytest.mark.parametrize('name', [name for name, theme in THEMES.items() if isinstance(theme, dict)])
def test_looks_leave_bar_widths_to_the_options(name):
    # ECharts lets barMaxWidth and barMinWidth beat barWidth, so a theme cap would clamp a docs example's barWidth.
    assert not {'barMaxWidth', 'barMinWidth'} & set(THEMES[name].get('bar', {}))


def test_line_reads_generators_once_for_both_rows_and_axis():
    chart = line(x=(i for i in range(4)), y=(v / 2 for v in range(4)))
    assert chart.options['xAxis']['type'] == 'value'
    assert chart.options['dataset']['source'] == [{'x': i, 'value': i / 2} for i in range(4)]


def test_polars_frames_build_the_same_charts_as_pandas():
    frame = FRAME.assign(date=pd.date_range('2024-01-01', periods=4), share=[0.5, np.nan, 0.25, 1.0])
    frames = {'pandas': (frame, LONG), 'polars': (pl.from_dict(frame.to_dict('list')), pl.from_dict(LONG.to_dict('list')))}
    builders = [
        lambda f, long: bar(f, x='day', y=['sales', 'costs']),
        lambda f, long: line(f, x='date', y='share'),
        lambda f, long: line(long, x='epoch', y='loss', group='run'),
        lambda f, long: scatter(long, x='epoch', y='loss', group='run'),
        lambda f, long: histogram(f, x='share', bins=2),
        lambda f, long: boxplot(long, x='run', y='loss'),
        lambda f, long: heatmap(f, x='day', y='team', value='sales'),
        lambda f, long: pie(f, names='day', values='sales'),
        lambda f, long: radar(f[['team', 'sales', 'costs']], names='team'),
    ]
    for build in builders:
        assert to_js(build(*frames['polars']).options) == to_js(build(*frames['pandas']).options)


@pytest.mark.parametrize('matrix', [
    np.array([[5, 1, 0], [2, 7, 3]]), [[5, 1, 0], [2, 7, 3]], ((5, 1, 0), (2, 7, 3)), [np.array([5, 1, 0]), [2, 7, 3]],
])
def test_heatmap_draws_an_array_or_rows_as_a_matrix(matrix):
    expected = heatmap(pd.DataFrame([[5, 1, 0], [2, 7, 3]]))
    assert to_js(heatmap(matrix).options) == to_js(expected.options)
    assert expected.options['xAxis']['data'] == ['0', '1', '2'] and expected.options['yAxis']['data'] == ['0', '1']


def test_heatmap_leaves_missing_cells_of_an_array_empty():
    assert heatmap(np.array([[1, np.nan]])).options['series'][0]['data'] == [['0', '0', 1], ['1', '0', None]]


@pytest.mark.parametrize('data', [
    np.array([1, 2]), [1, 2], [[1, 2], [3]], np.zeros((2, 2, 2)), [], pd.Series([1, 2]), {'a': [1], 'b': [2]}, [[1, 2], 'ab'],
], ids=['1D', 'list', 'ragged', '3D', 'empty', 'Series', 'dict', 'text'])
def test_heatmap_rejects_what_is_not_a_matrix(data):
    with pytest.raises(ValueError, match=r'heatmap\(\) needs x, y and value, or a matrix'):
        heatmap(data)


def test_heatmap_numbers_the_rows_of_a_matrix_without_an_index():
    matrix = pl.DataFrame({'a': [1.0, 0.5], 'b': [0.5, 1.0]})
    assert heatmap(matrix).options['yAxis']['data'] == ['0', '1']


def test_only_charts_that_zoom_keep_a_restore_button():
    for chart in (bar(FRAME, x='day', y='sales'), line(x=[1, 2], y=[3, 4])):
        assert chart.options['dataZoom']['type'] == 'inside'
        assert chart.options['toolbox']['feature'] == {'saveAsImage': {}, 'restore': {}}
    assert scatter(FRAME, x='sales', y='costs').options['toolbox']['feature'] == {'saveAsImage': {}}


def test_arguments_past_what_every_call_has_are_keyword_only():
    with pytest.raises(TypeError):
        scatter(None, [1], [2], [3])
    with pytest.raises(TypeError):
        heatmap(None, ['a'], ['b'], [1])
    with pytest.raises(TypeError):
        radar(FRAME, ['sales'])


@pytest.mark.parametrize('name', BUILDERS)
def test_options_given_later_build_the_same_chart_as_options_given_at_once(name):
    options = {'title': {'text': 'Later'}, 'yAxis': {'name': 'USD'}, 'series': {'label': {'show': True}}}
    at_once, later = BUILDERS[name](options=options), BUILDERS[name]().with_options(options)
    assert to_js(later.options) == to_js(at_once.options)  # JS values compare by identity


def test_a_title_added_later_gets_back_the_band_the_chart_gave_up():
    chart = line(x=[1, 2], y=[3, 4])
    assert _fit_bands(chart.options)['grid'] == {'top': 40, 'bottom': 24}
    titled = chart.with_options({'title': {'text': 'T'}})
    assert _fit_bands(titled.options)['grid'] == {'bottom': 24}
    assert _fit_bands(line(x=[1, 2], y=[3, 4], options={'title': {'text': 'T'}}).options)['grid'] == {'bottom': 24}
    shown = titled.with_options({'legend': {'show': True}})
    assert 'grid' not in _fit_bands(shown.options)
    assert _fit_bands(chart.options)['grid'] == {'top': 40, 'bottom': 24}  # the original is untouched


def test_grid_keys_the_user_gave_stay_theirs():
    chart = line(x=[1, 2], y=[3, 4], options={'grid': {'top': 10, 'left': 5}})
    assert _fit_bands(chart.options)['grid'] == {'top': 10, 'left': 5, 'bottom': 24}
    assert _fit_bands(chart.with_options({'title': {'text': 'T'}}).options)['grid'] == {'top': 10, 'left': 5, 'bottom': 24}
    assert _fit_bands(line(x=[1, 2], y=[3, 4], options={'grid': [{}, {}]}).with_options({'title': {}}).options)['grid'] == [{}, {}]


def test_heatmap_refuses_a_matrix_given_as_value():
    with pytest.raises(ValueError, match='Pass a matrix as data'):
        heatmap(x=['a', 'b'], y=['c', 'd'], value=[[1, 2], [3, 4]])
    with pytest.raises(ValueError, match='Pass a matrix as data'):
        heatmap(x=['a', 'b'], y=['c', 'd'], value=np.array([[1, 2], [3, 4]]))


def test_palette_names_reverse_with_r_in_templates():
    assert bar(FRAME, x='day', y=['sales', 'costs'], palette='Viridis_r').options['color'] == palette('Viridis', 2, reverse=True)


def test_histogram_groups_share_their_bins_and_overlap():
    exams = pd.DataFrame({'score': [0, 1, 2, 3, 10, 2], 'class': ['A'] * 5 + ['B']})
    chart = histogram(exams, x='score', group='class', bins=2)
    a, b = chart.options['series']
    assert (a['name'], b['name']) == ('A', 'B') and chart.options['legend']['show']
    assert [r[:2] for r in a['data']] == [r[:2] for r in b['data']] == [[0, 5], [5, 10]]
    assert [r[2] for r in a['data']] == [4, 1] and [r[2] for r in b['data']] == [1, 0]
    assert a['itemStyle']['opacity'] < 1
    assert 'itemStyle' not in histogram(exams, x='score', bins=2).options['series'][0]


def test_histogram_normalizes_to_shares_or_to_a_density_on_unequal_bins():
    shares = histogram(x=[0, 1, 2, 3], bins=2, normalize=True).options['series'][0]['data']
    assert [r[2] for r in shares] == [0.5, 0.5]
    density = histogram(x=[0, 1, 2, 9], bins=[0, 2, 10], normalize=True).options['series'][0]['data']
    assert [r[2] for r in density] == [0.5 / 2, 0.5 / 8]  # areas are the shares


SPLIT = pd.DataFrame({'week': [1, 2, 3, 4] * 3, 'units': [4, 6, 5, 9, 2, 3, 7, 1, 8, 8, 2, 6],
                      'region': ['n'] * 4 + ['s'] * 4 + ['e'] * 4, 'kind': ['a', 'b'] * 6})


def test_facet_lays_panels_out_in_matrix_cells_on_shared_axes():
    options = line(SPLIT, x='week', y='units', facet='region', title='T').options
    assert [g['coord'] for g in options['grid']] == [[0, 0], [1, 0], [2, 0]]
    assert all(g['coordinateSystem'] == 'matrix' for g in options['grid'])
    assert options['matrix']['body']['data'] == [{'coord': [i, 0], 'value': v} for i, v in enumerate('nse')]
    assert [a['gridIndex'] for a in options['xAxis']] == [0, 1, 2]
    assert {(a['min'], a['max'], a['interval']) for a in options['yAxis']} == {(0, 10, 2)}   # one scale, from all the rows
    assert {(a['min'], a['max']) for a in options['xAxis']} == {(1, 4)}
    assert [(s['xAxisIndex'], s['yAxisIndex'], s['datasetIndex']) for s in options['series']] == [(i, i, i) for i in range(3)]
    assert [len(d['source']) for d in options['dataset']] == [4, 4, 4]
    assert {s['name'] for s in options['series']} == {'units'} and options['legend']['show'] is False
    assert options['dataZoom']['xAxisIndex'] == [0, 1, 2]


def test_facet_takes_group_and_names_categories_once_for_every_panel():
    options = bar(SPLIT, x='week', y='units', facet='region').options
    assert all(a['data'] == [1, 2, 3, 4] for a in options['xAxis'])
    grouped = line(SPLIT, x='week', y='units', group='kind', facet='region').options
    assert [s['name'] for s in grouped['series']] == ['a', 'b'] * 3 and grouped['legend']['show'] is True
    assert grouped['matrix']['bottom'] > bar(SPLIT, x='week', y='units', facet='region').options['matrix']['bottom']


def test_facet_wraps_panels_and_scatter_shares_both_axes():
    many = pd.DataFrame({'a': range(10), 'b': range(10), 'f': list('abcde') * 2})
    matrix = scatter(many, x='a', y='b', facet='f').options['matrix']
    assert (matrix['x']['length'], matrix['y']['length']) == (3, 2)
    options = scatter(many, x='a', y='b', facet='f').options
    assert len({(a['min'], a['max']) for a in options['xAxis']}) == 1 and len({(a['min'], a['max']) for a in options['yAxis']}) == 1
    flat = bar(SPLIT, x='week', y='units', facet='region', horizontal=True).options
    assert flat['dataZoom']['yAxisIndex'] == [0, 1, 2] and flat['xAxis'][0]['max'] == 10 and flat['yAxis'][0]['inverse']


@pytest.mark.parametrize('call, message', [
    (lambda: bar(FRAME, x='day', y='sales', color='day'), r'bar\(\) has no color=. Use group='),
    (lambda: scatter(FRAME, x='sales', y='costs', hue='day'), r'scatter\(\) has no hue=. Use group='),
    (lambda: histogram(FRAME, x='sales', hue='day'), r'histogram\(\) has no hue=. Use group='),
    (lambda: pie(FRAME, names='day', values='sales', color='day'), r'pie\(\) has no color=. Use names= .* palette='),
    (lambda: heatmap(FRAME, x='day', y='day', color='sales'), r'heatmap\(\) has no color=. Use value= .* palette='),
    (lambda: boxplot(FRAME, x='day', y='sales', hue='day'), r'boxplot\(\) has no hue=. Use x= .* facet= .* palette='),
    (lambda: radar(FRAME, color='day'), r'radar\(\) has no color=. Use names= .* palette='),
    (lambda: bar(FRAME, x='day', y='sales', colour='day'), 'unexpected keyword argument'),
    (lambda: bar('sales.csv', 'day', 'sales'), r"data is 'sales.csv', not a table.*pd.read_csv"),
    (lambda: line(pathlib.Path('sales.csv')), r"data is 'sales.csv', not a table"),
    (lambda: pie('sales.csv', 'day', 'sales'), r"data is 'sales.csv', not a table")])
def test_habits_from_other_libraries_get_an_answer(call, message):
    with pytest.raises(TypeError, match=message):
        call()


def test_scatter_axes_are_named_after_their_columns():
    options = scatter(FRAME, x='sales', y='costs').options
    assert (options['xAxis']['name'], options['yAxis']['name']) == ('sales', 'costs')
    assert scatter(FRAME, x='sales', y='costs', options={'xAxis': {'name': 'USD'}}).options['xAxis']['name'] == 'USD'
    assert 'name' not in scatter(x=[1, 2], y=[3, 4]).options['xAxis']
    assert scatter(FRAME, x='sales', y='costs', z='sales').options['zAxis3D'] == {'name': 'sales'}


def test_facet_names_each_shared_axis_once():
    # Repeated under every panel, a long name ran into the next one.
    many = pd.DataFrame({'a': range(10), 'b': range(10), 'f': list('abcde') * 2})
    options = scatter(many, x='a', y='b', facet='f').options  # three panels over two
    assert [a.get('name') for a in options['xAxis']] == [None, None, None, None, 'a']
    assert [a.get('name') for a in options['yAxis']] == ['b', None, None, None, None]


def test_facet_labels_on_narrow_panels_keep_apart():
    # Three panels of 700 px gave each x axis five labels, 160 to 240, that ran together.
    penguins = pd.DataFrame({'flipper': [172, 231, 190, 210, 185, 220], 'mass': [3, 6, 4, 5, 3, 5], 'island': list('abcabc')})
    options = scatter(penguins, x='flipper', y='mass', facet='island').options
    assert {(a['min'], a['max'], a['interval']) for a in options['xAxis']} == {(160, 240, 40)}  # every other tick
    assert all(a['axisLabel']['hideOverlap'] for a in options['xAxis'] + options['yAxis'])  # at any width
    two = scatter(penguins, x='flipper', y='mass', facet=(None, 'island')).options
    assert {a['interval'] for a in scatter(penguins[penguins['island'] != 'c'], x='flipper', y='mass',
                                          facet='island').options['xAxis']} == {20}  # two panels have room
    assert two['xAxis'][0]['interval'] == 40


GRID = pd.DataFrame({'week': [1, 2] * 5, 'units': [4, 6, 5, 9, 2, 3, 7, 1, 8, 8],
                     'region': ['n'] * 6 + ['s'] * 4, 'year': [2024] * 2 + [2025] * 2 + [2026] * 2 + [2024] * 2 + [2025] * 2})


def test_facet_pair_is_a_grid_of_rows_and_columns_headed_by_values_with_empty_cells_left_out():
    options = line(GRID, x='week', y='units', facet=('region', 'year')).options
    assert options['matrix']['x']['data'] == ['2024', '2025', '2026'] and options['matrix']['y']['data'] == ['n', 's']
    assert options['matrix']['x']['show'] and 'body' not in options['matrix']
    assert [g['coord'] for g in options['grid']] == [[0, 0], [1, 0], [2, 0], [0, 1], [1, 1]]   # south 2026 has no rows
    assert [len(d['source']) for d in options['dataset']] == [2] * 5
    assert {(a['min'], a['max']) for a in options['yAxis']} == {(0, 10)}


def test_facet_with_none_on_a_side_keeps_one_row_or_one_column_and_a_name_alone_wraps():
    row = line(GRID, x='week', y='units', facet=(None, 'year')).options['matrix']
    assert (row['x']['length'], row['y']['length']) == (3, 1) and [b['value'] for b in row['body']['data']] == ['2024', '2025', '2026']
    column = line(GRID, x='week', y='units', facet=('region', None)).options['matrix']
    assert (column['x']['length'], column['y']['length']) == (1, 2)
    assert [b['coord'] for b in column['body']['data']] == [[0, 0], [0, 1]]
    assert to_js(line(GRID, x='week', y='units', facet=['year']).options) == to_js(line(GRID, x='week', y='units', facet='year').options)


def test_facet_pair_follows_first_appearance_and_takes_group():
    options = line(GRID.iloc[::-1], x='week', y='units', group='week', facet=('region', 'year')).options
    assert options['matrix']['y']['data'] == ['s', 'n'] and len(options['series']) == 2 * 5


def test_facet_refuses_a_malformed_pair():
    for bad in ((None, None), ('region', 'year', 'week'), ('region', 'region'), ()):
        with pytest.raises(ValueError, match='facet='):
            line(GRID, x='week', y='units', facet=bad)
    with pytest.raises(ValueError, match='no column'):
        line(GRID, x='week', y='units', facet=('region', 'nope'))


def test_facet_histogram_bins_every_panel_on_the_same_edges_and_height():
    wide = pd.DataFrame({'v': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 2, 2, 2, 3], 'f': ['a'] * 10 + ['b'] * 4})
    options = histogram(wide, x='v', facet='f', bins=3).options
    first, second = (s['data'] for s in options['series'])
    assert [r[:2] for r in first] == [r[:2] for r in second] and first[0][0] == 1 and first[-1][1] == 10   # edges from all values
    assert [r[2] for r in second] == [4, 0, 0] and [r[2] for r in first] == [3, 3, 4]
    assert {a['max'] for a in options['yAxis']} == {4} and {a['min'] for a in options['yAxis']} == {0}
    assert [a.get('name') for a in options['xAxis']] == ['v', None] and options['legend']['show'] is False
    shares = histogram(wide, x='v', group='f', facet='f', bins=3, normalize=True).options
    assert max(r[2] for s in shares['series'] for r in s['data']) == 1


def test_facet_boxplot_keeps_every_group_in_every_panel_and_one_scale():
    data = pd.DataFrame({'g': ['x', 'y'] * 4 + ['x'] * 4, 'v': [1, 2, 3, 4, 5, 6, 7, 8, 40, 41, 42, 43], 'f': ['a'] * 8 + ['b'] * 4})
    options = boxplot(data, x='g', y='v', facet='f').options
    assert [a['data'] for a in options['xAxis']] == [['x', 'y']] * 2
    assert options['series'][2]['data'][1] == [None] * 5   # panel b has no y: an empty slot, not a shift
    assert {(a['min'], a['max']) for a in options['yAxis']} == {(0, 50)}
    assert options['legend']['show'] is False
    several = boxplot(data.assign(w=data.v * 2), y=['v', 'w'], facet='f').options
    assert [a['data'] for a in several['xAxis']] == [['v', 'w']] * 2


def test_facet_in_a_look_with_the_legend_above_keeps_its_room_only_when_it_shows():
    quiet = line(SPLIT, x='week', y='units', facet='region', title='T', theme='ink').options['matrix']
    shown = line(SPLIT, x='week', y='units', group='kind', facet='region', title='T', theme='ink').options['matrix']
    assert quiet['top'] < shown['top'] and quiet['bottom'] == shown['bottom'] == 8


def test_facet_works_on_polars_and_dicts_and_date_axes():
    dated = SPLIT.assign(week=pd.date_range('2025-01-01', periods=4).tolist() * 3)
    for data in (pl.DataFrame(SPLIT.to_dict('list')), SPLIT.to_dict('list')):
        assert line(data, x='week', y='units', facet='region').options['matrix']['body']['data'][1]['value'] == 's'
    axis = line(dated, x='week', y='units', facet='region').options['xAxis'][0]
    assert (axis['type'], axis['min'], axis['max']) == ('time', '2025-01-01T00:00:00', '2025-01-04T00:00:00')


def test_facet_refuses_what_it_cannot_split_or_share():
    with pytest.raises(TypeError, match='needs data'):
        line(x=[1, 2], y=[1, 2], facet='f')
    with pytest.raises(TypeError, match='needs x'):
        line(SPLIT, y='units', facet='region')
    with pytest.raises(ValueError, match='no column'):
        line(SPLIT, x='week', y='units', facet='nope')
    with pytest.raises(ValueError, match="can't stack"):
        bar(SPLIT, x='week', y='units', facet='region', stack=True)
    with pytest.raises(ValueError, match="can't take z"):
        scatter(SPLIT, x='week', y='units', z='units', facet='region')


def test_facet_keeps_the_original_and_reads_back_as_code():
    before = SPLIT.copy()
    chart = bar(SPLIT, x='week', y='units', facet='region')
    assert SPLIT.equals(before)
    namespace = {}
    exec(chart.to_python(data=True), namespace)
    exec('drawn = ' + chart.to_python(data=True).split('\n\n', 1)[1], namespace)
    assert to_js(namespace['drawn'].options) == to_js(chart.options)
    assert chart.to_python().count('"coordinateSystem": "matrix"') == 3 and '# ...' not in chart.to_python()


def test_facet_renders_in_a_browser():
    image = line(SPLIT, x='week', y='units', facet='region', title='T').to_image('png')
    assert image[:4] == b'\x89PNG'


def test_table_resolves_references_to_columns_or_to_the_values_themselves():
    from notecharts.templates._data import Table
    table, y = Table.of(SPLIT, 'units')
    assert table.data is SPLIT and y == 'units' and table.name('units') == 'units' and table.is_column(0) and not table.is_column(('a', 'b'))
    assert table.series(['units', 'week']) == {'units': 'units', 'week': 'week'} and table.series({'u': 'units'}) == {'u': 'units'}
    bare, values = Table.of(pd.Series([3, 1], name='s'), None)
    assert bare.data is None and bare.name(values) == 's' and bare.series(values) == {'s': values}
    assert Table.of([1, 2], None)[0].data is None
    assert Table.index([values]).tolist() == [0, 1] and Table.index([[1]]) is None
    assert Table.rows({'a': [1, 2], 'b': [3, 4]}) == [{'a': 1, 'b': 3}, {'a': 2, 'b': 4}]
    assert table.take([1, 3]).data['units'].tolist() == [6, 9]
    assert Table({'a': [5, 6, 7]}).take([2, 0]).data == {'a': [7, 5]}
    with pytest.raises(ValueError, match="data has no column 'nope'"):
        table.resolve('nope')
    with pytest.raises(ValueError, match='no data to take it from'):
        Table().resolve('units')
    with pytest.raises(ValueError, match='differ in length'):
        Table().columns({'a': [1, 2], 'b': [1]})


def cloud(n):
    return pd.DataFrame({'x': np.arange(n) % 97, 'y': np.arange(n) % 89, 'g': np.where(np.arange(n) < 10, 'few', 'many')})


def test_a_large_scatter_shows_density_in_every_group():
    # ECharts drew 100,000 outlined dots 400 a frame, in 48 s, and large mode alone hid the dense part under outlines.
    assert 'large' not in scatter(cloud(5000), 'x', 'y').options['series'][0]
    for facet in (None, 'g'):
        options = scatter(cloud(20_000), 'x', 'y', group='g', facet=facet).options
        assert [(s['large'], s['largeThreshold'], s['symbolSize'], s['itemStyle']) for s in options['series']] == [
            (True, 0, 3, {'opacity': 0.2, 'borderWidth': 0})] * 2
        assert options['legend']['itemStyle'] == {'opacity': 1}  # or its colours fade with the dots
    assert scatter(cloud(10**6 // 4), 'x', 'y').options['series'][0]['itemStyle']['opacity'] == 0.15  # outliers stay visible


@pytest.mark.parametrize('options', [
    {'visualMap': {'min': 0, 'max': 9}}, {'series': {'symbolSize': JS('v => v[0]')}},
    {'series': {'itemStyle': {'color': JS('p => "red"')}}}])
def test_a_large_scatter_keeps_dots_that_are_styled_one_by_one(options):
    assert 'large' not in scatter(cloud(6000), 'x', 'y', options=options).options['series'][0]


def test_options_win_over_the_dots_of_a_large_scatter():
    series, = scatter(cloud(6000), 'x', 'y', options={'series': {'large': False, 'itemStyle': {'opacity': 1}}}).options['series']
    assert not series['large'] and series['itemStyle'] == {'opacity': 1, 'borderWidth': 0}


def test_zooming_a_large_scatter_keeps_its_points():
    zoom = {'type': 'inside'}
    given = {'dataZoom': [zoom, {'type': 'slider', 'filterMode': 'filter'}], 'toolbox': {'feature': {'dataZoom': {}}}}
    for facet in (None, 'g'):
        options = scatter(cloud(6000), 'x', 'y', facet=facet, options=given).options
        assert [z['filterMode'] for z in options['dataZoom']] == ['none', 'filter']  # a user's own mode stays
        assert options['toolbox']['feature']['dataZoom'] == {'filterMode': 'none'}
    assert scatter(cloud(6000), 'x', 'y', options={'dataZoom': zoom}).options['dataZoom']['filterMode'] == 'none'
    assert 'filterMode' not in scatter(cloud(100), 'x', 'y', options={'dataZoom': zoom}).options['dataZoom']
    assert zoom == {'type': 'inside'}


N = 6000
MINUTES = pd.date_range('2024-01-01', periods=N, freq='min')
WAVE = np.sin(np.arange(N))


def sampling(x, y=WAVE, **kwargs):
    return [s.get('sampling') for s in line(x=x, y=y, **kwargs).options['series']]


@pytest.mark.parametrize('x', [range(N), MINUTES, MINUTES.tz_localize('Asia/Karachi'), MINUTES + pd.Timedelta(1, 'ns'),
                               [f'c{i}' for i in range(N)]], ids=['numbers', 'times', 'zone', 'nanoseconds', 'names'])
def test_a_long_line_is_sampled(x):
    assert sampling(x) == ['minmax']


def test_a_long_line_is_sampled_by_the_points_of_the_whole_chart():
    frame = pd.DataFrame({'x': np.tile(np.arange(N // 2), 2), 'y': WAVE, 'g': np.repeat(['a', 'b'], N // 2)})
    for by in ({'group': 'g'}, {'facet': 'g'}):
        assert [s.get('sampling') for s in line(frame, 'x', 'y', **by).options['series']] == ['minmax'] * 2
    assert [s.get('sampling') for s in line(frame.head(N // 2), 'x', 'y').options['series']] == [None]


@pytest.mark.parametrize('kwargs', [
    {'y': np.where(np.arange(N) == 9, np.nan, WAVE)},  # sampling would bridge the gap
    {'x': np.r_[np.linspace(0, 1, N - 100), np.linspace(2, 400, 100)]},  # and cut most of the sparse end
    {'x': np.arange(N)[::-1]}, {'x': np.arange(N) % 100},
    {'options': {'series': {'stack': 'a', 'areaStyle': {}}}}, {'options': {'series': {'showSymbol': True}}},
    {'options': {'series': {'markLine': {'data': [{'type': 'average'}]}}}}, {'options': {'xAxis': {'type': 'log'}}},
], ids=['gap', 'uneven', 'backwards', 'zigzag', 'stack', 'dots', 'average', 'log'])
def test_a_long_line_that_sampling_would_change_draws_every_point(kwargs):
    assert sampling(**{'x': np.arange(N)} | kwargs) == [None]


def test_options_win_over_sampling():
    assert sampling(range(N), options={'series': {'sampling': 'none'}}) == ['none']
