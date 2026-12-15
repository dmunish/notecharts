import json

import pytest

pytest.importorskip('anywidget')

from notecharts import Chart  # noqa: E402
from notecharts.themes import THEMES  # noqa: E402

OPTIONS = {'xAxis': {'type': 'category', 'data': list('abcd')}, 'yAxis': {},
           'series': [{'type': 'bar', 'data': [3, 1, 4, 1]}]}


def test_widget_carries_the_chart():
    chart = Chart(OPTIONS, theme='ink', height=300)
    widget = chart.widget()
    assert widget.payload == json.loads(chart._arguments()[1])
    assert widget.config['theme'] == THEMES['ink'] and widget.height == '300px'
    assert widget.clicked is None


def test_a_size_set_later_reaches_the_widget():
    chart = Chart(OPTIONS)
    chart.width = 600
    widget = chart.widget()
    assert widget.width == '600px'
    widget.update(OPTIONS)
    assert widget.width == '600px'


def test_updating_with_options_keeps_the_size_and_theme():
    widget = Chart(OPTIONS, theme='ink', height=300).widget()
    new = {**OPTIONS, 'series': [{'type': 'line', 'data': [1, 2, 3, 4]}]}
    widget.update(new)
    assert widget.payload == json.loads(Chart(new)._arguments()[1])
    assert widget.chart.theme == 'ink' and widget.height == '300px'


def test_every_click_calls_back_the_same_item_twice_included():
    widget = Chart(OPTIONS).widget()
    calls, callback = [], lambda click: calls.append(click['name'])
    widget.on_click(callback)
    click = {'seriesIndex': 0, 'seriesName': None, 'name': 'b', 'dataIndex': 1, 'value': 1}
    for count in (1, 2):  # as the browser sends it: the same click, and the counter
        widget.set_state({'clicked': click, '_clicks': count})
    assert calls == ['b', 'b']
    widget.on_click(callback, remove=True)
    widget.set_state({'_clicks': 3})
    assert calls == ['b', 'b']
