"""The browser libraries and fonts a chart needs: CDN URLs for notebooks, cached
copies for exports and offline pages."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Literal

Source = Literal['cdn', 'cache', 'inline']

LIBRARIES = {
    'echarts': 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js',
    'echarts-gl': 'https://cdn.jsdelivr.net/npm/echarts-gl@2.1.0/dist/echarts-gl.min.js',
    'fzstd': 'https://cdn.jsdelivr.net/npm/fzstd@0.1.1/umd/index.js',
}

# Google serves the weights a family has from this list and ignores the rest.
FONT_WEIGHTS = (300, 400, 500, 600, 700, 800)


def library_urls(names: list[str], source: Source = 'cdn') -> dict[str, str]:
    """URLs of the named libraries on the CDN, or of local copies (``'cache'``: ``file://``,
    ``'inline'``: ``data:``) downloaded once per version."""
    return {name: _url(LIBRARIES[name], LIBRARIES[name].split('/npm/', 1)[1].replace('/', '_'), source,
                       'text/javascript') for name in names}


def font_stylesheet(families: list[str], source: Source = 'cdn') -> str | None:
    """The Google Fonts stylesheet for *families* in every weight of ``FONT_WEIGHTS``. A local copy
    has the fonts inlined, and is ``None`` when it can't be downloaded (the fonts may still be
    installed locally)."""
    weights = ';'.join(map(str, FONT_WEIGHTS))
    url = 'https://fonts.googleapis.com/css2?display=swap&' + '&'.join(
        f'family={urllib.parse.quote(family)}:wght@{weights}' for family in families)
    try:
        return _url(url, f'fonts_{hashlib.sha1(url.encode()).hexdigest()[:16]}.css', source, 'text/css',
                    _inline_fonts)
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


def _url(url: str, name: str, source: Source, mime: str, transform=lambda data: data) -> str:
    if source == 'cdn':
        return url
    path = _cached(url, name, transform)
    return path.as_uri() if source == 'cache' else f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


def _cached(url: str, name: str, transform=lambda data: data) -> Path:
    path = cache_dir() / name
    if not path.exists():
        try:
            data = transform(_fetch(url))
        except urllib.error.URLError as error:
            raise OSError(f'Could not download {url}, which notecharts keeps in {path.parent} once it has '
                          f'been downloaded: {error.reason}') from error
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix('.part')
        partial.write_bytes(data)
        partial.replace(path)
    return path


def _fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()
