"""Export a chart to PNG/JPEG/SVG by running its HTML in a local headless Chromium, which stays
open between exports and closes after a minute without one."""

from __future__ import annotations

import atexit
import base64
import functools
import glob
import html
import itertools
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse
from pathlib import Path
from typing import Any

import websocket

_TIMEOUT_SECONDS = 60
_IDLE_SECONDS = 60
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
        browser = _Browser(path)
    except (OSError, RuntimeError, websocket.WebSocketException):
        return False
    try:
        return '<p>ok</p>' in browser.load('data:text/html,<p>ok</p>')
    except (OSError, RuntimeError, websocket.WebSocketException):
        return False
    finally:
        browser.close()


def render_image(chart_html: str) -> bytes:
    """Run an export-mode chart fragment headless and return the image it publishes."""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp, 'chart.html')
        page.write_text(_PAGE.format(chart_html), encoding='utf-8')
        browser, dom = _with_browser(lambda browser: (browser.path, browser.load(page.as_uri())))
    if not (match := _RESULT.search(dom)):
        raise RuntimeError(f'{browser} did not render the chart.')
    kind, text = match[1], html.unescape(match[2])
    if kind == 'error':
        raise RuntimeError(f'The chart failed to render: {text}')
    header, data = text.split(',', 1)
    if header.endswith(';base64'):
        return base64.b64decode(data)
    return urllib.parse.unquote_to_bytes(data)  # SVG data URLs are percent-encoded


class _Browser:
    """A headless browser driven over the DevTools protocol."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.process = subprocess.Popen(
            [
                path, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                '--hide-scrollbars', *(['--no-sandbox'] if _is_root() else []),
                '--remote-debugging-port=0', 'about:blank',
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
        )
        address: queue.Queue[str | None] = queue.Queue()

        def drain() -> None:  # read stderr to the end, so a full pipe never blocks the browser
            for line in self.process.stderr:
                if match := re.search(r'DevTools listening on (ws://\S+)', line):
                    address.put(match[1])
            address.put(None)

        threading.Thread(target=drain, daemon=True).start()
        try:
            url = address.get(timeout=_TIMEOUT_SECONDS)
        except queue.Empty:
            url = None
        if url is None:
            self.process.kill()
            raise RuntimeError(f'{path} did not start headless.')
        self.socket = websocket.create_connection(url, timeout=_TIMEOUT_SECONDS, suppress_origin=True)
        self.ids = itertools.count(1)
        self.events: list[dict] = []

    def load(self, url: str) -> str:
        """The DOM after *url* has run on the virtual clock until the page is idle, as
        ``--virtual-time-budget`` does: waits cost no real time."""
        target = self.call('Target.createTarget', url='about:blank')['targetId']
        session = self.call('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
        try:
            self.call('Emulation.setVirtualTimePolicy', session, policy='pause')
            self.call('Page.navigate', session, url=url)
            self.call('Emulation.setVirtualTimePolicy', session, policy='pauseIfNetworkFetchesPending',
                      budget=_TIMEOUT_SECONDS * 1000)
            self.wait('Emulation.virtualTimeBudgetExpired', session)
            return self.call('Runtime.evaluate', session, expression='document.documentElement.outerHTML',
                             returnByValue=True)['result']['value']
        finally:
            self.call('Target.closeTarget', targetId=target)
            self.events.clear()

    def call(self, method: str, session: str | None = None, **params: Any) -> dict:
        id = next(self.ids)
        self.socket.send(json.dumps({'id': id, 'method': method, 'params': params,
                                     **({'sessionId': session} if session else {})}))
        while (message := json.loads(self.socket.recv())).get('id') != id:
            self.events.append(message)
        if 'error' in message:
            raise RuntimeError(f"{method} failed: {message['error'].get('message')}")
        return message.get('result', {})

    def wait(self, event: str, session: str) -> None:
        def matches(message: dict) -> bool:
            return message.get('method') == event and message.get('sessionId') == session

        if not any(map(matches, self.events)):
            while not matches(json.loads(self.socket.recv())):
                pass

    def close(self) -> None:
        if hasattr(self, 'socket'):
            self.socket.close()
        self.process.kill()
        self.process.wait()


_lock = threading.Lock()
_shared: _Browser | None = None
_idle: threading.Timer | None = None


def _with_browser(task):
    """Run *task* with the shared browser, starting one if needed (again once, if it died), and
    close it after ``_IDLE_SECONDS`` without another export."""
    global _shared, _idle
    with _lock:
        if _idle:
            _idle.cancel()
        for attempt in range(2):
            if _shared is None:
                _shared = _Browser(find_browser())
            try:
                result = task(_shared)
                break
            except (OSError, websocket.WebSocketException):
                _shared.close()
                _shared = None
                if attempt:
                    raise
        _idle = threading.Timer(_IDLE_SECONDS, _close_shared)
        _idle.daemon = True
        _idle.start()
        return result


@atexit.register
def _close_shared() -> None:
    global _shared
    with _lock:
        if _shared:
            _shared.close()
            _shared = None


def _is_root() -> bool:
    """Chromium refuses to start its sandbox as root (Colab, Docker)."""
    return hasattr(os, 'geteuid') and os.geteuid() == 0
