"""Payload size and speed on varied charts: plain JSON, the columnar codec, deflate, zstd and their pairs.

    uv run --with zstandard python scripts/payload.py [part of a case's name ...]

Without a name it runs every case, which takes a few minutes, most of them for the flights tables.

Tables are loaded as a pandas user would and drawn from a ``dataset``; the other cases are charts whose
data takes another shape. All data is real but the three bars and the noise, the codec's worst case. Sizes are what the page
holds: the JSON itself, or base64 for the binary methods. Encoding is timed in Python, decoding in
Node with the decoder in _codec.js (Node ≥ 22.15 for zstd); every method must give back the same tree
as plain JSON. Downloads (49 MB, 44 of them the flights tables) are kept in the notecharts cache folder.
"""

import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from vega_datasets import data as vega

import notecharts
import notecharts.chart as chart_module
from notecharts import _codec
from notecharts._assets import cache_dir
from notecharts.js import to_js, to_json

try:
    from compression import zstd  # Python 3.14

    zstd_compress = zstd.compress
except ImportError:
    import zstandard

    zstd_compress = zstandard.ZstdCompressor(level=3).compress

RDATASETS = 'https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/'
FACEBOOK = 'https://snap.stanford.edu/data/facebook_combined.txt.gz'
VEGA = 'https://cdn.jsdelivr.net/npm/vega-datasets@2/data/'
HONG_KONG = 'https://cdn.jsdelivr.net/gh/apache/echarts-examples@gh-pages/public/data/asset/geo/HK.json'


def cached(url: str) -> Path:
    path = cache_dir() / 'benchmarks' / url.rsplit('/', 1)[1]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix('.part')  # so an interrupted download isn't taken for the file
        urllib.request.urlretrieve(url, part)
        part.replace(path)
    return path


def nyc(name: str) -> pd.DataFrame:
    return pd.read_csv(cached(RDATASETS + name), index_col=0, parse_dates=['time_hour'])


def vega_json(name: str):
    return json.loads(cached(VEGA + name).read_text(encoding='utf-8'))


def table(df: pd.DataFrame) -> notecharts.Chart:
    return notecharts.Chart({'dataset': {'source': df}, 'xAxis': {}, 'yAxis': {}, 'series': [{'type': 'scatter'}]})


def earthquakes() -> pd.DataFrame:
    quakes = vega_json('earthquakes.json')['features']
    df = pd.DataFrame([{key: quake['properties'][key] for key in ('time', 'mag', 'place')} for quake in quakes])
    df[['lon', 'lat', 'depth']] = [quake['geometry']['coordinates'] for quake in quakes]
    return df.assign(time=pd.to_datetime(df['time'], unit='ms'))


def commits() -> notecharts.Chart:
    df = pd.read_csv(cached(VEGA + 'github.csv'), parse_dates=['time'])
    return notecharts.Chart({'xAxis': {'type': 'category', 'data': df['time'].dt.tz_localize('UTC')}, 'yAxis': {},
                             'series': [{'type': 'bar', 'data': df['count']}]})


def volcano() -> notecharts.Chart:
    grid = vega_json('volcano.json')
    cells = [[i % grid['width'], i // grid['width'], height] for i, height in enumerate(grid['values'])]
    return notecharts.Chart({'xAxis3D': {}, 'yAxis3D': {}, 'zAxis3D': {}, 'grid3D': {},
                             'series': [{'type': 'surface', 'data': cells}]})


def friendships() -> notecharts.Chart:
    links = pd.read_csv(cached(FACEBOOK), sep=' ', names=['source', 'target'])
    friends = pd.concat([links['source'], links['target']]).value_counts().sort_index()
    return notecharts.Chart({'series': [{'type': 'graph', 'layout': 'force', 'links': links, 'data': pd.DataFrame(
        {'name': friends.index.astype(str), 'value': friends.to_numpy()})}]})


def hong_kong() -> notecharts.Chart:
    districts = json.loads(cached(HONG_KONG).read_text(encoding='utf-8'))
    return notecharts.Chart({'series': [{'type': 'map', 'map': districts}]})


def penguins() -> notecharts.Chart:
    return notecharts.scatter(pd.DataFrame(vega_json('penguins.json')), 'Beak Length (mm)', 'Beak Depth (mm)',
                              group='Species', facet='Island')


CASES = {
    # Tables of dates, numbers and repeated text
    'nyc flights': lambda: table(nyc('flights.csv')),
    'nyc weather': lambda: table(nyc('weather.csv')),
    'vega flights-200k': lambda: table(pd.read_json(cached(vega.flights_200k.url))),
    'vega sf-temps': lambda: table(vega.sf_temps()),
    'vega seattle-weather': lambda: table(vega.seattle_weather()),
    'vega airports': lambda: table(vega.airports()),
    'vega stocks': lambda: table(vega.stocks()),
    # Columns that are harder to pack
    'earthquakes (milliseconds, places)': lambda: table(earthquakes()),
    'noise (full-precision floats)': lambda: table(
        pd.DataFrame(np.random.default_rng(0).normal(size=(20_000, 2)), columns=['x', 'y'])),
    # One column the codec leaves as JSON
    'seattle-weather with a boolean': lambda: table(
        vega.seattle_weather().assign(wet=lambda df: df['precipitation'] > 0)),
    # Data outside a dataset
    'commits (flat arrays, UTC)': commits,
    'volcano (rows of a 3D surface)': volcano,
    'penguins (facets, many small series)': penguins,
    'facebook (graph, 88,234 links)': friendships,
    'hong kong (GeoJSON)': hong_kong,
    # A payload that is mostly options
    'three bars': lambda: notecharts.bar({'x': ['a', 'b', 'c'], 'y': [3, 5, 4]}, 'x', 'y'),
}


def text(tree) -> tuple[int, str]:
    """The codec's text kind and the tree as JSON, or JavaScript when it holds JS values."""
    try:
        return _codec._JSON, to_json(tree)
    except TypeError:
        return _codec._JAVASCRIPT, to_js(tree)


def deflate(raw: bytes) -> bytes:
    compressor = zlib.compressobj(_codec._DEFLATE_LEVEL, zlib.DEFLATED, -15)
    return compressor.compress(raw) + compressor.flush()


def b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode('ascii')


METHODS = {
    'json': lambda tree: text(tree)[1],
    'codec': lambda tree: b64(_codec.pack(tree)[0]),
    'deflate': lambda tree: b64(deflate(text(tree)[1].encode())),
    'zstd': lambda tree: b64(zstd_compress(text(tree)[1].encode())),
    'codec+deflate': lambda tree: b64(deflate(_codec.pack(tree)[0])),
    'codec+zstd': lambda tree: b64(zstd_compress(_codec.pack(tree)[0])),
}


def payload_tree(chart: notecharts.Chart):
    """The tree *chart* compresses: {options, maps, theme}, after to_plain."""
    trees = []
    compress, chart_module.compress = chart_module.compress, lambda tree: trees.append(tree) or ('""', set())
    try:
        chart._bundle()
    finally:
        chart_module.compress = compress
    return trees[0]


def timed(fn, arg, budget: float = 0.3, most: int = 10) -> tuple[float, str]:
    """The best time of *fn* in ms, and its result."""
    times: list[float] = []
    result = ''
    while len(times) < 3 or sum(times) < budget and len(times) < most:
        start = time.perf_counter()
        result = fn(arg)
        times.append(time.perf_counter() - start)
    return min(times) * 1000, result


def main(parts: list[str]) -> None:
    cases = {name: load for name, load in CASES.items() if not parts or any(part in name for part in parts)}
    if not cases:
        sys.exit(f'No case matches. The cases are: {", ".join(CASES)}')
    results, jobs = {}, []
    with tempfile.TemporaryDirectory() as folder:
        for label, load in cases.items():
            tree = payload_tree(load())
            javascript = text(tree)[0] == _codec._JAVASCRIPT
            for method, fn in METHODS.items():
                path = Path(folder) / f'{len(jobs)}.txt'
                encode, payload = timed(fn, tree)
                path.write_text(payload, encoding='utf-8')
                results[label, method] = {'bytes': path.stat().st_size, 'encode': encode}
                jobs.append({'label': label, 'method': method, 'file': str(path),
                             'javascript': javascript})
            print(f'encoded {label}', file=sys.stderr, flush=True)
        manifest = Path(folder) / 'manifest.json'
        manifest.write_text(json.dumps(jobs), encoding='utf-8')
        decoded = subprocess.run(['node', str(Path(__file__).with_name('decode.js')), str(manifest),
                                  str(Path(_codec.__file__).with_name('_codec.js'))],
                                 capture_output=True, text=True, encoding='utf-8', check=True).stdout
    for job, ms in zip(jobs, json.loads(decoded)):
        results[job['label'], job['method']]['decode'] = ms
    print(report(results))


def report(results: dict) -> str:
    labels, methods = list(dict.fromkeys(label for label, _ in results)), list(METHODS)

    def section(title, value):
        rows = [f'### {title}', '', '| case | ' + ' | '.join(methods) + ' |', '|---|' + '---:|' * len(methods)]
        rows += [f'| {label} | ' + ' | '.join(value(label, m) for m in methods) + ' |' for label in labels]
        return '\n'.join(rows)

    def size(n):
        return f'{n / 1e6:.2f} MB' if n >= 1e6 else f'{n / 1e3:.1f} KB' if n >= 1e3 else f'{n} B'

    def ms(v):
        return f'{v:.2f}' if v < 10 else f'{v:.0f}'

    return '\n\n'.join([
        section('Size in the page', lambda label, m: size(results[label, m]['bytes'])),
        section('Ratio (JSON size ÷ size)', lambda label, m: f"{results[label, 'json']['bytes'] / results[label, m]['bytes']:.1f}×"),
        section('Encode, Python (ms)', lambda label, m: ms(results[label, m]['encode'])),
        section('Decode, Node (ms)', lambda label, m: ms(results[label, m]['decode'])),
    ])


if __name__ == '__main__':
    main(sys.argv[1:])
