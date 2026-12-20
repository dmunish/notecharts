"""The browser libraries and fonts a chart needs: CDN URLs for notebooks, cached
copies for exports and offline pages."""

from __future__ import annotations

import base64
import hashlib
import html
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

# Errors a reader can fix end with their entry on this page; tests/test_site.py checks each anchor.
TROUBLESHOOTING = 'https://dmunish.github.io/notecharts/docs/troubleshooting#'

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
    try:
        return _url(*_font_stylesheet(families), source, 'text/css', _inline_fonts)
    except OSError:
        return None


def embed_fonts(svg: bytes, families: list[str]) -> bytes:
    """*svg* with the ``@font-face`` rules its text needs from the cached stylesheet of *families*, so
    it shows in them where they aren't installed. Only the faces of the weights and scripts its text
    uses go in: Google Sans in every script is 1.5 MB, its Latin at one weight 40 KB."""
    try:
        css = _cached(*_font_stylesheet(families), _inline_fonts).read_text(encoding='utf-8')
    except OSError:
        return svg
    used: dict[tuple[str, int], set[int]] = {}
    for style, text in re.findall(r'<text[^>]*?style="([^"]*)"[^>]*>([^<]*)', svg.decode()):
        props = dict(re.findall(r'([\w-]+):([^;]*)', html.unescape(style)))
        names = [name.strip().strip('\'"') for name in props.get('font-family', '').split(',')]
        if family := next((name for name in names if name in families), None):
            weight = props.get('font-weight', '').strip()
            weight = int(weight) if weight.isdigit() else 700 if weight in ('bold', 'bolder') else 400
            used.setdefault((family, weight), set()).update(map(ord, html.unescape(text)))
    faces = []
    for face in re.findall(r'@font-face \{.*?\}', css, re.S):
        low, high = map(int, re.search(r'font-weight: (\d+) (\d+);', face).groups())
        ranges = re.search(r'unicode-range:([^;}]*)', face)
        faces.append((re.search(r"font-family: '?([^';]+)", face)[1], low, high, face, [
            (int(a, 16), int(b or a, 16)) for a, b in re.findall(r'U\+([0-9A-F]+)(?:-([0-9A-F]+))?', ranges[1])
        ] if ranges else None))
    kept: dict[str, None] = {}
    for (family, weight), characters in used.items():
        own = [face for face in faces if face[0] == family]
        if not own:
            continue
        # As a browser does, a missing weight is drawn in the nearest one the family has.
        nearest = min(own, key=lambda face: abs(weight - min(max(weight, face[1]), face[2])))[1:3]
        kept.update(dict.fromkeys(face for name, low, high, face, ranges in own if (low, high) == nearest and (
            ranges is None or any(a <= c <= b for c in characters for a, b in ranges))))
    if not kept:
        return svg
    return re.sub(rb'<svg[^>]*>', lambda m: m[0] + b'<style>' + '\n'.join(kept).encode() + b'</style>', svg, count=1)


def cache_dir() -> Path:
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', Path.home()))
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Caches'
    else:
        base = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
    return base / 'notecharts'


def _font_stylesheet(families: list[str]) -> tuple[str, str]:
    """The Google Fonts stylesheet's URL for *families*, and the name of its cached copy."""
    weights = ';'.join(map(str, FONT_WEIGHTS))
    url = 'https://fonts.googleapis.com/css2?display=swap&' + '&'.join(
        f'family={urllib.parse.quote(family)}:wght@{weights}' for family in families)
    return url, f'fonts_{hashlib.sha1(url.encode()).hexdigest()[:16]}.woff2.css'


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
                          f'been downloaded: {error.reason}. See {TROUBLESHOOTING}oserror-could-not-download') from error
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix('.part')
        partial.write_bytes(data)
        partial.replace(path)
    return path


def _fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={'User-Agent': _USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()
