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
}

# Chrome for Testing's index of its latest builds, with a download per platform.
HEADLESS_SHELL_INDEX = 'https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json'

# Google serves the weights a family has from this list and ignores the rest.
FONT_WEIGHTS = (300, 400, 500, 600, 700, 800)

# Google Fonts serves compressed woff2 files, a ninth the size of its default TTF, only to browsers.
_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'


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
        return _url(url, f'fonts_{hashlib.sha1(url.encode()).hexdigest()[:16]}.woff2.css', source, 'text/css',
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
    """Chromium refuses fonts from ``file://`` URLs (CORS), so a cached stylesheet embeds them.
    Google lists a variable font's file once per weight, so faces sharing a file become one face
    spanning those weights, and each file is embedded once."""
    faces: dict[bytes, list[int]] = {}
    for face in re.findall(rb'@font-face \{(.*?)\}', css, re.S):
        weights = faces.setdefault(re.sub(rb'\s*font-weight: \d+;', b'', face), [])
        weights += map(int, re.findall(rb'font-weight: (\d+);', face))
    return b''.join(b'@font-face {font-weight: %d %d;%b}\n' % (min(weights), max(weights), re.sub(
        rb'url\((https://[^)]+)\)',
        lambda m: b'url(data:font/woff2;base64,' + base64.b64encode(_fetch(m[1].decode())) + b')', face))
        for face, weights in faces.items())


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
    request = urllib.request.Request(url, headers={'User-Agent': _USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()
