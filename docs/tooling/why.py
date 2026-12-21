"""Measure what the Why page claims, at build, so a number on it was measured by the build that shipped it.

Writes generated/why.json: the sizes of an encoded payload, a notebook cell and an SVG, the cost of the typo
check, the time of an export, the warning's text and the count of option keys, with the date and the machine.
An export the build's browser can't make leaves its number out, and the page leaves its sentence out.
"""

import datetime
import json
import platform
import time
import warnings

import numpy as np
import pandas as pd

import notecharts
from notecharts import Chart, bar, line
from notecharts import _typos
from notecharts.js import to_plain, to_json

from notecharts.themes import THEMES
from snippets import DOCS

OUT = DOCS / 'generated' / 'why.json'
KEYS = DOCS.parent / 'notecharts' / '_option_keys.json'


def payload_sizes() -> dict:
    """100,000 timestamps with a value each: as JSON, and as notecharts sends them."""
    rows = 100_000
    frame = pd.DataFrame({'time': pd.date_range('2026-01-01', periods=rows, freq='s'),
                          'value': np.random.default_rng(7).normal(size=rows).round(3)})
    options = {'dataset': {'source': frame}, 'xAxis': {'type': 'time'}, 'yAxis': {},
               'series': [{'type': 'line', 'encode': {'x': 'time', 'y': 'value'}}]}
    chart = Chart(options)
    return {'rows': rows, 'json': len(to_json(to_plain(options))), 'sent': len(chart._bundle()[1])}


def cell_size() -> int:
    """A three-bar chart's output in a notebook, in bytes."""
    return len(bar({'day': ['Mon', 'Tue', 'Wed'], 'sales': [3, 1, 2]}, 'day', 'sales').to_html())


def typo_check() -> dict:
    options = line({'x': list(range(50)), 'y': list(range(50))}, 'x', 'y').options
    start = time.perf_counter()
    for _ in range(200):
        _typos.check(options)
    cost = (time.perf_counter() - start) / 200 * 1000
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        Chart({'series': [{'type': 'bar', 'itemstyle': {}}]})
    return {'ms': round(cost, 2), 'message': str(caught[0].message) if caught else ''}


def exports() -> dict:
    chart = line({'x': [1, 2, 3], 'y': [2, 3, 1]}, 'x', 'y', title='Export')
    try:
        chart.to_image()  # the first export starts the browser
        start = time.perf_counter()
        chart.to_image()
        seconds = time.perf_counter() - start
        svg = len(chart.to_image('svg'))
    except (RuntimeError, OSError) as error:
        print(f'  warning: why: no export numbers: {error}')
        return {}
    return {'seconds': round(seconds, 2), 'svg': svg}


def write() -> int:
    keys = json.loads(KEYS.read_text(encoding='utf-8'))
    found = {
        'date': datetime.date.today().isoformat(),
        'machine': f'{platform.system()}, Python {platform.python_version()}',
        'version': notecharts.__version__,
        'option_keys': sum(len(node[0]) for node in keys['nodes'] if node),
        'colors': THEMES['light']['color'][:6], 'looks': list(THEMES),
        'payload': payload_sizes(), 'cell': cell_size(), 'typos': typo_check(), 'export': exports(),
    }
    OUT.write_text(json.dumps(found), encoding='utf-8')
    return len(found)
