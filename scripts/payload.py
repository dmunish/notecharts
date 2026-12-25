"""Payload size and speed on real datasets: plain JSON, the columnar codec, deflate, zstd and their pairs.

    uv run --with zstandard python scripts/payload.py

Each dataset is loaded as a pandas user would and drawn from a ``dataset``. Sizes are what the page
holds: the JSON itself, or base64 for the binary methods. Encoding is timed in Python, decoding in
Node with the decoder in _codec.js (Node ≥ 22.15 for zstd); every method must give back the same tree
as plain JSON. The NYC tables (35 MB) are downloaded once into the notecharts cache folder.
"""

import base64
import json
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib
from pathlib import Path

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


DATASETS = {
    'nyc flights': lambda: nyc('flights.csv'),
    'nyc weather': lambda: nyc('weather.csv'),
    'vega flights-200k': lambda: pd.read_json(cached(vega.flights_200k.url)),
    'vega sf-temps': vega.sf_temps,
    'vega seattle-weather': vega.seattle_weather,
    'vega airports': vega.airports,
    'vega stocks': vega.stocks,
}


def text(tree) -> tuple[int, str]:
    """The codec's text kind and the tree as JSON, or JavaScript when it holds JS values."""
    try:
        return _codec._JSON, to_json(tree)
    except TypeError:
        return _codec._JAVASCRIPT, to_js(tree)


def pack(tree) -> bytes:
    """_codec.compress without its deflate and base64."""
    tables: list[bytes] = []
    kind, source = text(_codec._extract_tables(tree, tables, set()))
    encoded = source.encode()
    packed = bytearray(struct.pack('<BI', kind, len(encoded)) + encoded)
    _codec._write_uvarint(packed, len(tables))
    for table in tables:
        packed += table
    return bytes(packed)


def deflate(raw: bytes) -> bytes:
    compressor = zlib.compressobj(_codec._DEFLATE_LEVEL, zlib.DEFLATED, -15)
    return compressor.compress(raw) + compressor.flush()


def b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode('ascii')


METHODS = {
    'json': lambda tree: text(tree)[1],
    'codec': lambda tree: b64(pack(tree)),
    'deflate': lambda tree: b64(deflate(text(tree)[1].encode())),
    'zstd': lambda tree: b64(zstd_compress(text(tree)[1].encode())),
    'codec+deflate': lambda tree: b64(deflate(pack(tree))),
    'codec+zstd': lambda tree: b64(zstd_compress(pack(tree))),
}


def payload_tree(df: pd.DataFrame):
    """The tree a Chart compresses: {options, maps}, after to_plain."""
    trees = []
    compress, chart_module.compress = chart_module.compress, lambda tree: trees.append(tree) or ('""', set())
    try:
        notecharts.Chart({'dataset': {'source': df}, 'xAxis': {}, 'yAxis': {}, 'series': [{'type': 'scatter'}]})._bundle()
    finally:
        chart_module.compress = compress
    return trees[0]


def best_ms(fn, arg, budget: float = 1.0, most: int = 10) -> float:
    times: list[float] = []
    while len(times) < 3 or sum(times) < budget and len(times) < most:
        start = time.perf_counter()
        fn(arg)
        times.append(time.perf_counter() - start)
    return min(times) * 1000


def main() -> None:
    results, jobs = {}, []
    with tempfile.TemporaryDirectory() as folder:
        for name, load in DATASETS.items():
            df = load()
            label = f'{name}, {len(df):,}×{df.shape[1]}'
            tree = payload_tree(df)
            for method, fn in METHODS.items():
                path = Path(folder) / f'{len(jobs)}.txt'
                path.write_text(fn(tree), encoding='utf-8')
                results[label, method] = {'bytes': path.stat().st_size, 'encode': best_ms(fn, tree)}
                jobs.append({'label': label, 'method': method, 'file': str(path),
                             'javascript': text(tree)[0] == _codec._JAVASCRIPT})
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

    def table(title, value):
        rows = [f'### {title}', '', '| dataset | ' + ' | '.join(methods) + ' |', '|---|' + '---:|' * len(methods)]
        rows += [f'| {label} | ' + ' | '.join(value(label, m) for m in methods) + ' |' for label in labels]
        return '\n'.join(rows)

    def size(n):
        return f'{n / 1e6:.2f} MB' if n >= 1e6 else f'{n / 1e3:.1f} KB' if n >= 1e3 else f'{n} B'

    def ms(v):
        return f'{v:.2f}' if v < 10 else f'{v:.0f}'

    return '\n\n'.join([
        table('Size in the page', lambda label, m: size(results[label, m]['bytes'])),
        table('Ratio (JSON size ÷ size)', lambda label, m: f"{results[label, 'json']['bytes'] / results[label, m]['bytes']:.1f}×"),
        table('Encode, Python (ms)', lambda label, m: ms(results[label, m]['encode'])),
        table('Decode, Node (ms)', lambda label, m: ms(results[label, m]['decode'])),
    ])


if __name__ == '__main__':
    main()
