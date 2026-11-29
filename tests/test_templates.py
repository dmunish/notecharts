import pandas as pd
import pytest

from notecharts import bar, line, pie, radar, scatter

FRAME = pd.DataFrame({'day': ['Mon', 'Tue', 'Wed', 'Thu'], 'sales': [1, 2, 3, 4],
                      'costs': [4, 3, 2, 1], 'team': ['w', 'x', 'y', 'z']})

BUILDERS = {
    'bar': lambda **kw: bar(FRAME, x='day', y=['sales', 'costs'], **kw),
    'line': lambda **kw: line(x=['Mon', 'Tue'], y={'A': [1, 2], 'B': [3, 4]}, **kw),
    'scatter': lambda **kw: scatter(FRAME, x='sales', y='costs', **kw),
    'scatter3d': lambda **kw: scatter(x=[1, 2], y=[3, 4], z=[5, 6], **kw),
    'pie': lambda **kw: pie(FRAME, names='day', values='sales', **kw),
    'radar': lambda **kw: radar(FRAME[['team', 'sales', 'costs']], names='team', **kw),
}


@pytest.mark.parametrize('theme', ['notecharts', 'notecharts-dark'])
@pytest.mark.parametrize('name', BUILDERS)
def test_templates_render_with_style_keywords(run_js, name, theme):
    result = run_js(BUILDERS[name](title='T', palette={'palette': 'Viridis', 'reverse': True},
                                   font='Poppins', theme=theme, height=300))
    assert result['error'] is None
    assert result['options']['title'] == {'text': 'T'}
    assert result['options']['textStyle'] == {'fontFamily': 'Poppins'}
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
    assert chart.options['legend'] == {'top': 0}
    assert all(s['label'] == {'show': True} and s['type'] == 'bar' for s in chart.options['series'])


def test_radar_axis_maximums():
    chart = radar(axes=['speed', 'power', 'skill'], values={'A': [1, 2, 3]}, max=[10])
    assert chart.options['radar']['indicator'] == [{'name': 'speed', 'max': 10}, {'name': 'power'}, {'name': 'skill'}]
    chart = radar(axes=['speed', 'power'], values={'A': [1, 2]}, max={'power': 5})
    assert chart.options['radar']['indicator'] == [{'name': 'speed'}, {'name': 'power', 'max': 5}]


def test_columns_of_different_lengths_are_rejected():
    with pytest.raises(ValueError, match='differ in length'):
        line(x=['a', 'b', 'c'], y=[1, 2])
