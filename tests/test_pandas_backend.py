import pandas as pd
import pytest

from notecharts import bar, boxplot, histogram, line, pie, scatter
from notecharts.js import to_js

FRAME = pd.DataFrame({'sales': [1, 2, 3, 4], 'costs': [4, 3, 2, 1], 'team': list('abab')},
                     index=pd.Index(['Mon', 'Tue', 'Wed', 'Thu'], name='day'))
ROWS = FRAME.reset_index()


def same(chart, expected):
    assert to_js(chart.options) == to_js(expected.options)


def test_each_kind_builds_its_template():
    plot = FRAME.plot
    same(plot(backend='notecharts'), line(ROWS, x='day', y=['sales', 'costs']))
    same(plot.bar(backend='notecharts', stacked=True), bar(ROWS, x='day', y=['sales', 'costs'], stack=True))
    same(plot.barh(backend='notecharts', y='sales'), bar(ROWS, x='day', y=['sales'], horizontal=True))
    same(plot.scatter(backend='notecharts', x='sales', y='costs'), scatter(FRAME, x='sales', y='costs'))
    same(plot.pie(backend='notecharts', y='sales'), pie(ROWS, names='day', values='sales'))
    same(plot.hist(backend='notecharts', y='sales', bins=3), histogram(FRAME, x='sales', bins=3))
    same(plot.box(backend='notecharts'), boxplot(FRAME, y=['sales', 'costs']))
    same(plot.box(backend='notecharts', by='team', y='sales'), boxplot(FRAME, x='team', y='sales'))


def test_areas_stack_unless_told_not_to():
    stacked = FRAME.plot.area(backend='notecharts').options['series']
    assert all(s['areaStyle'] == {} and s['stack'] == 'total' for s in stacked)
    assert 'stack' not in FRAME.plot.area(backend='notecharts', stacked=False).options['series'][0]


def test_a_series_plots_its_values_over_its_index():
    same(FRAME['sales'].plot(backend='notecharts'), line(ROWS, x='day', y=['sales']))
    same(FRAME['sales'].plot.pie(backend='notecharts'), pie(ROWS, names='day', values='sales'))
    unnamed = pd.Series([3, 1]).plot.bar(backend='notecharts')  # columns named as reset_index names them
    same(unnamed, bar(pd.DataFrame({'index': [0, 1], 'value': [3, 1]}), x='index', y=['value']))


def test_a_multiindex_labels_bars_with_every_level():
    totals = pd.DataFrame({'a': ['x', 'x'], 'b': [1, 2], 'n': [3, 4]}).groupby(['a', 'b']).sum()
    assert [row['index'] for row in totals.plot.bar(backend='notecharts').options['dataset']['source']] == [['x', 1], ['x', 2]]


def test_column_names_that_are_not_strings_still_name_columns():
    frame = pd.DataFrame({2023: [1, 2], 2024: [3, 4]}, index=pd.Index(['a', 'b'], name='k'))
    chart = frame.plot.bar(backend='notecharts')
    assert chart.options['dataset']['source'] == [{'k': 'a', '2023': 1, '2024': 3}, {'k': 'b', '2023': 2, '2024': 4}]
    colored = frame.plot.bar(backend='notecharts', y=[2024, 2023], color={2023: 'red', 2024: 'blue'})
    assert colored.options['color'] == ['blue', 'red']


def test_pandas_keywords_translate_and_template_keywords_pass_through():
    chart = FRAME.plot.barh(backend='notecharts', title='T', color={'costs': 'red', 'sales': 'blue'}, legend=False,
                            xlabel='Day', ylabel='USD', theme='paper', options={'legend': {'top': 0}})
    assert chart.options['title'] == {'text': 'T'}
    assert chart.options['color'] == ['blue', 'red']
    assert chart.options['legend'] == {'show': False, 'type': 'scroll', 'top': 0}
    assert chart.options['yAxis']['name'] == 'Day' and chart.options['xAxis']['name'] == 'USD'
    assert chart.theme == 'paper'


def test_hist_and_boxplot_methods_accept_pandas_defaults():
    same(FRAME.hist(backend='notecharts', column='sales'), histogram(FRAME, x='sales', bins=10))
    same(FRAME['sales'].hist(backend='notecharts'), histogram(FRAME, x='sales', bins=10))
    same(FRAME.boxplot(backend='notecharts', column=['sales']), boxplot(FRAME, y=['sales']))


@pytest.mark.parametrize('call, error', [
    (lambda: FRAME.plot(backend='notecharts', figsize=(4, 3)), TypeError),
    (lambda: FRAME.plot.line(backend='notecharts', by='team'), TypeError),
    (lambda: FRAME.hist(backend='notecharts', grid=False), TypeError),
    (lambda: FRAME.plot.kde(backend='notecharts'), NotImplementedError),
    (lambda: FRAME.plot.hist(backend='notecharts'), ValueError),
    (lambda: FRAME.plot.hist(backend='notecharts', y='sales', by='team'), ValueError),
])
def test_what_notecharts_cannot_draw_raises(call, error):
    with pytest.raises(error):
        call()
