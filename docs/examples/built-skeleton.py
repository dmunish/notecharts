# title: The parts of a chart's options
# data: none
# guide: /docs/how-a-chart-is-built
from notecharts import Chart

Chart({
    "title": {"text": "Visits by day"},
    "legend": {},
    "tooltip": {"trigger": "axis"},
    "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed", "Thu", "Fri"]},
    "yAxis": {"type": "value"},
    "series": [
        {"type": "bar", "name": "Visits", "data": [820, 932, 901, 934, 1290]},
        {"type": "line", "name": "Orders × 10", "data": [520, 610, 580, 700, 1010]},
    ],
})
