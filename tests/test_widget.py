import json

import pytest

pytest.importorskip('anywidget')

from notecharts import Chart  # noqa: E402
from notecharts.themes import THEMES  # noqa: E402

OPTIONS = {'xAxis': {'type': 'category', 'data': list('abcd')}, 'yAxis': {},
           'series': [{'type': 'bar', 'data': [3, 1, 4, 1]}]}


def test_widget_carries_the_chart():
    chart = Chart(OPTIONS, theme='paper', height=300)
    widget = chart.widget()
    assert widget.payload == json.loads(chart._arguments()[1])
    assert widget.config['theme'] == THEMES['paper'] and widget.height == '300px'
    assert widget.clicked is None


def test_a_size_set_later_reaches_the_widget():
    chart = Chart(OPTIONS)
    chart.width = 600
    widget = chart.widget()
    assert widget.width == '600px'
    widget.update(OPTIONS)
    assert widget.width == '600px'


def test_updating_with_options_keeps_the_size_and_theme():
    widget = Chart(OPTIONS, theme='paper', height=300).widget()
    new = {**OPTIONS, 'series': [{'type': 'line', 'data': [1, 2, 3, 4]}]}
    widget.update(new)
    assert widget.payload == json.loads(Chart(new)._arguments()[1])
    assert widget.chart.theme == 'paper' and widget.height == '300px'
