"""A headless browser driven over the DevTools protocol, and the one that exports share, which closes
after a minute without one."""

from __future__ import annotations

import atexit
import base64
import collections
import contextlib
import functools
import itertools
import json
import mimetypes
import os
import queue
import re
import subprocess
import threading
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import websocket

_TIMEOUT_SECONDS = 60
_IDLE_SECONDS = 60
_PAGE_URL = 'file:///notecharts/chart.html'  # served from memory, never written to disk


class Browser:
    """A headless browser driven over the DevTools protocol."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.process = subprocess.Popen(
            [
                path, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                '--hide-scrollbars',
                '--enable-unsafe-swiftshader',  # WebGL without a GPU, for 3D; "unsafe" only for untrusted pages
                *(['--no-sandbox'] if is_root() else []),
                '--remote-debugging-port=0', 'about:blank',
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
        )
        address: queue.Queue[str | None] = queue.Queue()
        self.log: collections.deque[str] = collections.deque(maxlen=10)

        def drain() -> None:  # read stderr to the end, so a full pipe never blocks the browser
            for line in self.process.stderr:
                self.log.append(line.rstrip())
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
            raise RuntimeError(f'{path} did not start headless.{self.output()}')
        # websocket-client checks UTF-8 in a Python loop over each byte, 1.5 ms per KB: most of a
        # video frame's time. The browser is local and json.loads rejects malformed text anyway.
        self.socket = websocket.create_connection(url, timeout=_TIMEOUT_SECONDS, suppress_origin=True,
                                                  skip_utf8_validation=True)
        self.ids = itertools.count(1)
        self.events: list[dict] = []

    @contextlib.contextmanager
    def tab(self, page: str) -> Iterator[str]:
        """A tab's session after *page* has run on the virtual clock until it is idle, as
        ``--virtual-time-budget`` does: waits cost no real time."""
        target = self.call('Target.createTarget', url='about:blank')['targetId']
        session = self.call('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
        self.page = page
        try:
            self.call('Fetch.enable', session, patterns=[{'urlPattern': 'file://*'}])
            self.call('Emulation.setVirtualTimePolicy', session, policy='pause')
            self.call('Page.navigate', session, url=_PAGE_URL)
            self.call('Emulation.setVirtualTimePolicy', session, policy='pauseIfNetworkFetchesPending',
                      budget=_TIMEOUT_SECONDS * 1000)
            self.wait('Emulation.virtualTimeBudgetExpired', session)
            yield session
        finally:
            self.call('Target.closeTarget', targetId=target)
            self.events.clear()

    def load(self, page: str) -> str:
        """The DOM after *page* has run until it is idle."""
        with self.tab(page) as session:
            return self.evaluate(session, 'document.documentElement.outerHTML')

    def evaluate(self, session: str, expression: str) -> Any:
        result = self.call('Runtime.evaluate', session, expression=expression, returnByValue=True)
        if 'exceptionDetails' in result:
            raise RuntimeError(f"{self.path} did not render the chart: {result['result'].get('description')}")
        return result['result'].get('value')

    def call(self, method: str, session: str | None = None, **params: Any) -> dict:
        id = self.send(method, session, **params)
        while (message := self.receive()).get('id') != id:
            self.events.append(message)
        if 'error' in message:
            raise RuntimeError(f"{method} failed: {message['error'].get('message')}")
        return message.get('result', {})

    def send(self, method: str, session: str | None = None, **params: Any) -> int:
        id = next(self.ids)
        self.socket.send(json.dumps({'id': id, 'method': method, 'params': params,
                                     **({'sessionId': session} if session else {})}))
        return id

    def receive(self) -> dict:
        """The next message, after answering any file the page asked for: Python reads the files,
        because a sandboxed browser (Snap, Flatpak) can't see the cache or a temporary folder."""
        message = json.loads(self.socket.recv())
        if message.get('method') == 'Fetch.requestPaused':
            request, url = message['params']['requestId'], message['params']['request']['url']
            try:
                body = base64.b64encode(self.page.encode()).decode() if url == _PAGE_URL else _file(url)
            except OSError:
                self.send('Fetch.failRequest', message['sessionId'], requestId=request, errorReason='Failed')
            else:
                mime = mimetypes.guess_type(url)[0] or 'application/octet-stream'
                self.send('Fetch.fulfillRequest', message['sessionId'], requestId=request, responseCode=200,
                          responseHeaders=[{'name': 'Content-Type', 'value': mime}], body=body)
        return message

    def wait(self, event: str, session: str) -> None:
        def matches(message: dict) -> bool:
            return message.get('method') == event and message.get('sessionId') == session

        if not any(map(matches, self.events)):
            while not matches(self.receive()):
                pass

    def output(self) -> str:
        """The browser's last lines on stderr, for an error message."""
        lines = [line for line in self.log if line and 'DevTools listening' not in line]
        return ''.join(f'\n  {line}' for line in lines)

    def close(self) -> None:
        if hasattr(self, 'socket'):
            self.socket.close()
        self.process.kill()
        self.process.wait()


_lock = threading.Lock()
_shared: Browser | None = None
_idle: threading.Timer | None = None


def with_browser(find: Callable[[], str], task):
    """Run *task* with the shared browser, starting the one *find* names if needed (again once, if
    it died), and close it after ``_IDLE_SECONDS`` without another export."""
    global _shared, _idle
    with _lock:
        if _idle:
            _idle.cancel()
        for attempt in range(2):
            if _shared is None:
                _shared = Browser(find())
            try:
                result = task(_shared)
                break
            except (OSError, websocket.WebSocketException):
                _shared.close()
                _shared = None
                if attempt:
                    raise
        _idle = threading.Timer(_IDLE_SECONDS, close_shared)
        _idle.daemon = True
        _idle.start()
        return result


@atexit.register
def close_shared() -> None:
    global _shared
    with _lock:
        if _shared:
            _shared.close()
            _shared = None


def _file(url: str) -> str:
    """A ``file://`` URL's content in base64, encoded again only when the file changes."""
    path = Path(urllib.request.url2pathname(urllib.parse.urlparse(url).path))
    stat = path.stat()
    return _encoded(path, stat.st_mtime_ns, stat.st_size)


@functools.lru_cache(maxsize=16)
def _encoded(path: Path, mtime: int, size: int) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def is_root() -> bool:
    """Chromium refuses to start its sandbox as root (Colab, Docker)."""
    return hasattr(os, 'geteuid') and os.geteuid() == 0
