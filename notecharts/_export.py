"""Export a chart to PNG/JPEG/SVG by running its HTML in a local headless Chromium."""

from __future__ import annotations

import base64
import functools
import glob
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

_TIMEOUT_SECONDS = 60
_PAGE = '<!doctype html><meta charset="utf-8"><body>{}</body>'
_RESULT = re.compile(r'<pre id="notecharts-(image|error)">(.*?)</pre>', re.S)  # written by chart.js

_EXECUTABLES = (
    'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome',
    'microsoft-edge', 'msedge', 'brave-browser', 'brave',
)


def _install_locations() -> list[str]:
    """Glob patterns for browsers that are usually not on PATH; newer versions are tried first."""
    home = Path.home()
    if sys.platform == 'win32':
        roots = [os.environ.get(v, '') for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA')]
        apps = (
            'Microsoft/EdgeWebView/Application/*/msedge.exe',  # WebView2 runtime, ships with Windows
            'Microsoft/EdgeCore/*/msedge.exe',
            'Google/Chrome/Application/chrome.exe',
            'Microsoft/Edge/Application/msedge.exe',
            'Chromium/Application/chrome.exe',
            'BraveSoftware/Brave-Browser/Application/brave.exe',
        )
        playwright = Path(os.environ.get('LOCALAPPDATA', home), 'ms-playwright')
        return [f'{root}/{app}' for app in apps for root in roots if root] + [
            f'{playwright}/chromium-*/chrome-win*/chrome.exe',
        ]
    if sys.platform == 'darwin':
        apps = ('Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Chromium')
        return [f'/Applications/{app}.app/Contents/MacOS/{app}' for app in apps] + [
            f'{home}/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium',
        ]
    cache = os.environ.get('XDG_CACHE_HOME', home / '.cache')
    return [f'{cache}/ms-playwright/chromium-*/chrome-linux*/chrome']


def find_browser() -> str:
    """``$NOTECHARTS_BROWSER``, else the first Chromium-based browser on PATH or in a known
    location that renders a page headless."""
    if configured := os.environ.get('NOTECHARTS_BROWSER'):
        return configured
    candidates = [path for name in _EXECUTABLES if (path := shutil.which(name))]
    candidates += [str(Path(match)) for pattern in _install_locations()
                   for match in sorted(glob.glob(pattern), reverse=True)]
    for path in candidates:
        if _renders(path):
            return path
    raise RuntimeError(
        'Exporting to PNG/JPEG/SVG needs a Chromium-based browser (Chrome, Edge, Brave or '
        'Chromium) that runs headless, and none was found. Install one or set NOTECHARTS_BROWSER '
        'to its path. On Colab or a bare Linux machine: '
        '`pip install playwright && playwright install --with-deps chromium`.'
    )


@functools.cache
def _renders(path: str) -> bool:
    try:
        result = _run(path, 'data:text/html,<p>ok</p>')
    except (OSError, subprocess.TimeoutExpired):
        return False
    return '<p>ok</p>' in result.stdout


def _run(browser: str, url: str) -> subprocess.CompletedProcess:
    """Load *url* headless on the virtual clock and capture the final DOM."""
    return subprocess.run(
        [
            browser, '--headless', '--disable-gpu', '--no-first-run',
            '--no-default-browser-check', '--hide-scrollbars',
            *(['--no-sandbox'] if _is_root() else []),
            f'--virtual-time-budget={_TIMEOUT_SECONDS * 1000}',
            '--dump-dom', url,
        ],
        capture_output=True, text=True, encoding='utf-8', timeout=_TIMEOUT_SECONDS,
    )


def render_image(chart_html: str) -> bytes:
    """Run an export-mode chart fragment headless and return the image it publishes."""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp, 'chart.html')
        page.write_text(_PAGE.format(chart_html), encoding='utf-8')
        browser = find_browser()
        result = _run(browser, page.as_uri())
    if not (match := _RESULT.search(result.stdout)):
        raise RuntimeError(f'{browser} did not render the chart.\n{result.stderr[-2000:]}')
    kind, text = match[1], html.unescape(match[2])
    if kind == 'error':
        raise RuntimeError(f'The chart failed to render: {text}')
    header, data = text.split(',', 1)
    if header.endswith(';base64'):
        return base64.b64decode(data)
    return urllib.parse.unquote_to_bytes(data)  # SVG data URLs are percent-encoded


def _is_root() -> bool:
    """Chromium refuses to start its sandbox as root (Colab, Docker)."""
    return hasattr(os, 'geteuid') and os.geteuid() == 0
