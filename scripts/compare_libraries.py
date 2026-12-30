"""Run docs/compare/*.py, the same chart in other libraries, for the docs site's Features page.

    uv run --no-project --with-requirements docs/compare/requirements.txt --with . python scripts/compare_libraries.py

Writes docs/public/compare/<library>.avif, each library's picture of its own chart, and docs/compare/measured.json: the
versions, and the bytes a notebook keeps for that chart and for one of 100,000 points. By hand, not in the site's
build, which would need all four libraries; run it again when a new version of one matters.
"""

import base64
import datetime
import importlib.metadata
import io
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from notecharts import scatter
from notecharts._browser import find_browser
from notecharts._cdp import with_browser

DOCS = Path(__file__).resolve().parent.parent / 'docs'
SOURCE, OUT = DOCS / 'compare', DOCS / 'public' / 'compare'
WIDTH, HEIGHT, SCALE = 700, 440, 2
ROWS = 100_000


def screenshot(html: str) -> bytes:
    """A page as a browser shows it, once its scripts have come from their CDN and drawn."""
    def shoot(browser) -> bytes:
        target = browser.call('Target.createTarget', url='about:blank')['targetId']
        session = browser.call('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
        browser.call('Emulation.setDeviceMetricsOverride', session, width=WIDTH, height=HEIGHT,
                     deviceScaleFactor=SCALE, mobile=False)
        frame = browser.call('Page.getFrameTree', session)['frameTree']['frame']['id']
        browser.call('Page.setDocumentContent', session, frameId=frame, html=html)
        time.sleep(6)
        return base64.b64decode(browser.call('Page.captureScreenshot', session, format='png')['data'])
    return with_browser(find_browser, shoot)


def stored(bundle: dict) -> int:
    """The bytes of an output in an .ipynb, where all is JSON."""
    return len(json.dumps(bundle, ensure_ascii=False).encode())


# Each library: its picture as PNG, and what a notebook keeps, for the object its script ends with.
def matplotlib_png(fig, dpi) -> bytes:
    file = io.BytesIO()
    fig.savefig(file, format='png', dpi=dpi, **({} if dpi > 150 else {'bbox_inches': 'tight'}))  # as Jupyter does
    return file.getvalue()


def of_matplotlib(scope):
    fig = scope['fig']
    kept = stored({'image/png': base64.b64encode(matplotlib_png(fig, 100)).decode()})
    fig.set_size_inches(WIDTH / 100, HEIGHT / 100)
    return matplotlib_png(fig, 100 * SCALE), kept


def of_plotly(scope):
    fig = scope['fig']  # its own MIME type, the smallest of the forms it can keep
    kept = stored({'application/vnd.plotly.v1+json': json.loads(fig.to_json())})
    return screenshot(fig.update_layout(width=WIDTH, height=HEIGHT).to_html(
        include_plotlyjs='cdn', config={'displayModeBar': False}).replace('<body>', '<body style="margin:0">')), kept


def of_altair(scope):
    chart = scope['chart']
    kept = stored(chart._repr_mimebundle_())
    file = io.BytesIO()
    chart.properties(width=WIDTH - 150, height=HEIGHT - 80).save(file, format='png', scale_factor=SCALE)
    return file.getvalue(), kept


def of_pyecharts(scope):
    chart = scope['chart']
    kept = stored({'text/html': chart.render_notebook().data})
    chart.width, chart.height = f'{WIDTH}px', f'{HEIGHT}px'
    # Its own CDN isn't reachable from everywhere; jsDelivr has the same ECharts.
    page = re.sub(r'https://assets\.pyecharts\.org/assets/v(\d+)/', r'https://cdn.jsdelivr.net/npm/echarts@\1/dist/',
                  chart.render_embed())
    return screenshot(page.replace('<body', '<body style="margin:0;background:white"')), kept


def large() -> dict:
    """What a notebook keeps for one scatter of 100,000 points, in each library's own plain way."""
    import altair as alt
    import matplotlib.pyplot as plt
    import plotly.express as px
    from pyecharts.charts import Scatter
    values = np.random.default_rng(7).normal(size=(2, ROWS)).round(3)
    frame = pd.DataFrame({'x': values[0], 'y': values[1]})
    alt.data_transformers.disable_max_rows()
    fig, ax = plt.subplots()
    ax.scatter(frame['x'], frame['y'])
    chart = Scatter().add_xaxis(frame['x'].tolist()).add_yaxis('y', frame['y'].tolist())
    return {
        'notecharts': stored({'text/html': scatter(frame, 'x', 'y').to_html()}),
        'matplotlib': stored({'image/png': base64.b64encode(matplotlib_png(fig, 100)).decode()}),
        'plotly': stored({'application/vnd.plotly.v1+json': json.loads(px.scatter(frame, x='x', y='y').to_json())}),
        'altair': stored(alt.Chart(frame).mark_circle().encode(x='x', y='y')._repr_mimebundle_()),
        'pyecharts': stored({'text/html': chart.render_notebook().data}),
    }


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    penguins = pd.read_json('https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json')
    small = {'notecharts': stored({'text/html': scatter(
        penguins, x='Flipper Length (mm)', y='Body Mass (g)', group='Species',
        title='Flipper length and body mass of 342 penguins').to_html()})}
    for name, of in [('matplotlib', of_matplotlib), ('plotly', of_plotly), ('altair', of_altair), ('pyecharts', of_pyecharts)]:
        scope = {}
        exec((SOURCE / f'{name}.py').read_text(encoding='utf-8'), scope)
        png, small[name] = of(scope)
        picture = Image.open(io.BytesIO(png)).convert('RGB')
        picture.save(OUT / f'{name}.avif', quality=70)
        print(name, picture.size, (OUT / f'{name}.avif').stat().st_size)
    found = {'date': datetime.date.today().isoformat(), 'rows': ROWS,
             'versions': {name: importlib.metadata.version(name) for name in small}, 'small': small, 'large': large()}
    (SOURCE / 'measured.json').write_text(json.dumps(found, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(found))
