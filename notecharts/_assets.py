"""The browser libraries and fonts a chart needs: CDN URLs for notebooks, cached copies for exports."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

LIBRARIES = {
    'echarts': 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js',
    'echarts-gl': 'https://cdn.jsdelivr.net/npm/echarts-gl@2.1.0/dist/echarts-gl.min.js',
    'fzstd': 'https://cdn.jsdelivr.net/npm/fzstd@0.1.1/umd/index.js',
}

# Google serves the weights a family has from this list and ignores the rest.
FONT_WEIGHTS = (300, 400, 500, 600, 700, 800)


def local_libraries(names: list[str]) -> dict[str, str]:
    """``file://`` URLs of the named libraries, downloading each version once."""
    return {name: _cached(LIBRARIES[name], LIBRARIES[name].split('/npm/', 1)[1].replace('/', '_')).as_uri()
            for name in names}


def font_stylesheet(families: list[str]) -> str:
    """The Google Fonts stylesheet for *families* in every weight of ``FONT_WEIGHTS``."""
    weights = ';'.join(map(str, FONT_WEIGHTS))
    return 'https://fonts.googleapis.com/css2?display=swap&' + '&'.join(
        f'family={urllib.parse.quote(family)}:wght@{weights}' for family in families)


def local_font_stylesheet(families: list[str]) -> str | None:
    """A cached copy of ``font_stylesheet(families)`` with the fonts inlined, or ``None`` when
    it can't be downloaded (the fonts may still be installed locally)."""
    url = font_stylesheet(families)
    try:
        return _cached(url, f'fonts_{hashlib.sha1(url.encode()).hexdigest()[:16]}.css', _inline_fonts).as_uri()
    except OSError:
        return None


def cache_dir() -> Path:
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', Path.home()))
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Caches'
    else:
        base = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
    return base / 'notecharts'


def _inline_fonts(css: bytes) -> bytes:
    """Chromium refuses fonts from ``file://`` URLs (CORS), so a cached stylesheet embeds them."""
    return re.sub(rb'url\((https://[^)]+)\)',
                  lambda m: b'url(data:font/ttf;base64,' + base64.b64encode(_fetch(m[1].decode())) + b')', css)


def _cached(url: str, name: str, transform=lambda data: data) -> Path:
    path = cache_dir() / name
    if not path.exists():
        data = transform(_fetch(url))
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix('.part')
        partial.write_bytes(data)
        partial.replace(path)
    return path


def _fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()
