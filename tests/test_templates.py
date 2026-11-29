import json

import pandas as pd
import pytest

from notecharts import Bar, Line, Pie, Radar, Scatter
from notecharts.templates import _style

FRAME = pd.DataFrame({'day': ['Mon', 'Tue', 'Wed', 'Thu'], 'a': [1, 2, 3, 4], 'b': [4, 3, 2, 1]})

BUILDERS = {
    'bar': lambda **kw: Bar('day', {'A': 'a', 'B': 'b'}, dataframe=FRAME, **kw),
    'line': lambda **kw: Line(['Mon', 'Tue'], {'A': [1, 2], 'B': [3, 4]}, **kw),
    'scatter': lambda **kw: Scatter('a', 'b', dataframe=FRAME, **kw),
    'scatter3d': lambda **kw: Scatter([1, 2], [3, 4], [5, 6], **kw),
    'pie': lambda **kw: Pie(FRAME, name='day', value='a', **kw),
    'radar': lambda **kw: Radar(FRAME, series_col='day', **kw),
}


@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('name', BUILDERS)
def test_templates_render_with_palette_title_and_font(run_js, name, theme):
    result = run_js(BUILDERS[name](title='T', palette={'palette': 'Viridis', 'reverse': True},
                                   font='Poppins', theme=theme))
    assert result['error'] is None
    assert result['options']['title']['text'] == 'T'
    assert result['options']['textStyle'] == {'fontFamily': 'Poppins'}


def test_overrides_deep_merge_and_series_dict_applies_to_every_series():
    before = json.dumps([_style.LEGEND, _style.TOOLTIP])
    chart = Bar(['a', 'b'], {'A': [1, 2], 'B': [3, 4]},
                options={'legend': {'itemGap': 5}, 'series': {'label': {'show': True}}})
    assert chart.options['legend'] == {**_style.LEGEND, 'itemGap': 5}
    assert all(s['label'] == {'show': True} and s['type'] == 'bar' for s in chart.options['series'])
    assert json.dumps([_style.LEGEND, _style.TOOLTIP]) == before  # shared tokens untouched


def test_radar_axis_names_cannot_break_its_tooltip(run_js):
    chart = Radar({"It's": [1, 2], '</script>"': [3, 4]}, axes=["O'Neil", 'B "x"'])
    result = run_js(chart)
    assert result['error'] is None
    assert [s['name'] for s in result['options']['series']] == ["It's", '</script>"']
    assert result['options']['tooltip']['formatter'] == '[function]'
