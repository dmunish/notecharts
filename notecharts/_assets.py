"""The browser libraries a chart needs: CDN URLs for notebooks, cached copies for exports."""

from __future__ import annotations

import os
import sys
import urllib.request
from pathlib import Path

LIBRARIES = {
    'echarts': 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js',
    'echarts-gl': 'https://cdn.jsdelivr.net/npm/echarts-gl@2.1.0/dist/echarts-gl.min.js',
    'fzstd': 'https://cdn.jsdelivr.net/npm/fzstd@0.1.1/umd/index.js',
}


def local_libraries() -> dict[str, str]:
    """``file://`` URLs of the libraries, downloading each version once."""
    return {name: _cached(url).as_uri() for name, url in LIBRARIES.items()}


def cache_dir() -> Path:
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', Path.home()))
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Caches'
    else:
        base = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
    return base / 'notecharts'


def _cached(url: str) -> Path:
    path = cache_dir() / url.split('/npm/', 1)[1].replace('/', '_')  # versioned name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as response:
            partial = path.with_suffix('.part')
            partial.write_bytes(response.read())
        partial.replace(path)
    return path
