import json

import pytest

pytest.importorskip('anywidget')

from notecharts import Chart  # noqa: E402

OPTIONS = {'xAxis': {'type': 'category', 'data': list('abcd')}, 'yAxis': {},
           'series': [{'type': 'bar', 'data': [3, 1, 4, 1]}]}


def test_widget_carries_the_chart():
    chart = Chart(OPTIONS, theme='ink', height=300)
    widget = chart.widget()
    assert widget.payload == json.loads(chart._bundle()[1])
    assert 'theme' not in widget.config and widget.height == '300px'  # the theme travels in the payload
    assert widget.payload != json.loads(Chart(OPTIONS, height=300)._bundle()[1])
    assert widget.clicked is None


def test_a_size_given_later_reaches_the_widget():
    chart = Chart(OPTIONS).with_options(width=600)
    widget = chart.widget()
    assert widget.width == '600px'
    widget.update(OPTIONS)
    assert widget.width == '600px'


def test_updating_with_options_keeps_the_size_and_theme():
    widget = Chart(OPTIONS, theme='ink', height=300).widget()
    new = {**OPTIONS, 'series': [{'type': 'line', 'data': [1, 2, 3, 4]}]}
    widget.update(new)
    assert widget.payload == json.loads(Chart(new, theme='ink')._bundle()[1])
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
