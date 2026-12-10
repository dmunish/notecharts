"""Export a chart to PNG/JPEG/SVG, or record a video's frames, by running its HTML in a local
headless Chromium, which stays open between exports and closes after a minute without one."""

from __future__ import annotations

import atexit
import base64
import collections
import contextlib
import functools
import glob
import html
import io
import itertools
import json
import mimetypes
import os
import platform
import queue
import re
import shutil
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import websocket

from ._assets import HEADLESS_SHELL_INDEX, _fetch, cache_dir

_TIMEOUT_SECONDS = 60
_IDLE_SECONDS = 60
_HOLD_SECONDS = 1  # a finished video holds its last frame, so a looping GIF can be read
_LONGEST_SECONDS = 60  # a video without a duration stops here if the chart never finishes
_PAGE_URL = 'file:///notecharts/chart.html'  # served from memory, never written to disk
_RESULT = re.compile(r'<pre id="notecharts-(image|error)">(.*?)</pre>', re.S)  # written by chart.js

_EXECUTABLES = (
    'chrome-headless-shell', 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome',
    'microsoft-edge', 'microsoft-edge-stable', 'msedge', 'brave-browser', 'brave',
    'google-chrome-beta', 'google-chrome-unstable', 'microsoft-edge-beta', 'microsoft-edge-dev',
    'brave-browser-beta', 'brave-browser-nightly', 'ungoogled-chromium', 'chromium-freeworld',
    'vivaldi', 'vivaldi-stable', 'opera', 'thorium-browser', 'yandex-browser',
)

# Usually symlinked onto PATH, but missing from it when Jupyter is started by a service.
_LINUX_LOCATIONS = (
    '/snap/bin/chromium', '/snap/bin/brave', '/snap/bin/vivaldi', '/snap/bin/opera',
    '/opt/google/chrome/chrome', '/opt/microsoft/msedge/msedge', '/opt/brave.com/brave/brave',
    '/opt/vivaldi/vivaldi', '/usr/lib/chromium/chromium',
)
# The libraries the Linux headless shell links to (`readelf -d`, Chrome 158), beyond glibc and libgcc,
# and the Debian/Ubuntu package of each. The deb.deps it ships lists full Chrome's (GTK, CUPS), not these.
_SHELL_LIBRARIES = {
    'libglib-2.0.so.0': 'libglib2.0-0', 'libgobject-2.0.so.0': 'libglib2.0-0', 'libgio-2.0.so.0': 'libglib2.0-0',
    'libnspr4.so': 'libnspr4', 'libnss3.so': 'libnss3', 'libnssutil3.so': 'libnss3',
    'libatk-1.0.so.0': 'libatk1.0-0', 'libatk-bridge-2.0.so.0': 'libatk-bridge2.0-0',
    'libatspi.so.0': 'libatspi2.0-0', 'libdbus-1.so.3': 'libdbus-1-3', 'libexpat.so.1': 'libexpat1',
    'libX11.so.6': 'libx11-6', 'libxcb.so.1': 'libxcb1', 'libXcomposite.so.1': 'libxcomposite1',
    'libXdamage.so.1': 'libxdamage1', 'libXext.so.6': 'libxext6', 'libXfixes.so.3': 'libxfixes3',
    'libXrandr.so.2': 'libxrandr2', 'libxkbcommon.so.0': 'libxkbcommon0', 'libgbm.so.1': 'libgbm1',
    'libudev.so.1': 'libudev1', 'libasound.so.2': 'libasound2',
}
_FLATPAKS = (
    'com.google.Chrome', 'org.chromium.Chromium', 'io.github.ungoogled_software.ungoogled_chromium',
    'com.microsoft.Edge', 'com.brave.Browser', 'com.vivaldi.Vivaldi', 'com.opera.Opera',
    'com.google.ChromeDev',
)


def _install_locations() -> list[str]:
    """Glob patterns for browsers that are usually not on PATH; newer versions are tried first."""
    home = Path.home()
    puppeteer = home / '.cache' / 'puppeteer'
    if sys.platform == 'win32':
        roots = [os.environ.get(v, '') for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA')]
        apps = (
            'Microsoft/EdgeWebView/Application/*/msedge.exe',  # WebView2 runtime, ships with Windows
            'Microsoft/EdgeCore/*/msedge.exe',
            'Google/Chrome/Application/chrome.exe',
            'Microsoft/Edge/Application/msedge.exe',
            'Chromium/Application/chrome.exe',
            'BraveSoftware/Brave-Browser/Application/brave.exe',
            *(f'Google/Chrome {c}/Application/chrome.exe' for c in ('Beta', 'Dev', 'SxS')),
            *(f'Microsoft/Edge {c}/Application/msedge.exe' for c in ('Beta', 'Dev', 'SxS')),
            *(f'BraveSoftware/Brave-Browser-{c}/Application/brave.exe' for c in ('Beta', 'Nightly')),
            'Vivaldi/Application/vivaldi.exe',
            'Thorium/Application/thorium.exe',
            'Yandex/YandexBrowser/Application/browser.exe',
            'Programs/Opera/opera.exe',
            'Programs/Opera GX/opera.exe',
        )
        playwright = Path(os.environ.get('LOCALAPPDATA', home), 'ms-playwright')
        return [f'{root}/{app}' for app in apps for root in roots if root] + [
            f'{playwright}/chromium-*/chrome-win*/chrome.exe',
            f'{puppeteer}/chrome-headless-shell/win*/chrome-headless-shell-win*/chrome-headless-shell.exe',
            f'{puppeteer}/chrome/win*/chrome-win*/chrome.exe',
        ]
    if sys.platform == 'darwin':
        apps = (
            'Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Chromium',
            'Google Chrome Beta', 'Google Chrome Dev', 'Google Chrome Canary',
            'Microsoft Edge Beta', 'Microsoft Edge Dev', 'Microsoft Edge Canary',
            'Brave Browser Beta', 'Brave Browser Nightly', 'Vivaldi', 'Opera', 'Thorium', 'Yandex', 'Arc',
        )
        return [f'{root}/{app}.app/Contents/MacOS/{app}' for app in apps for root in ('/Applications', f'{home}/Applications')] + [
            f'{home}/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium',
            f'{puppeteer}/chrome-headless-shell/mac*/chrome-headless-shell-mac*/chrome-headless-shell',
            f'{puppeteer}/chrome/mac*/chrome-mac*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
        ]
    cache = os.environ.get('XDG_CACHE_HOME', home / '.cache')
    flatpak = ('/var/lib/flatpak', f'{home}/.local/share/flatpak')
    return [*_LINUX_LOCATIONS, *(f'{root}/exports/bin/{app}' for app in _FLATPAKS for root in flatpak),
            f'{cache}/ms-playwright/chromium-*/chrome-linux*/chrome',
            f'{puppeteer}/chrome-headless-shell/linux*/chrome-headless-shell-linux*/chrome-headless-shell',
            f'{puppeteer}/chrome/linux*/chrome-linux*/chrome']


def find_browser() -> str:
    """``$NOTECHARTS_BROWSER``, else the headless shell ``install_browser()`` downloaded, else the
    first Chromium-based browser on PATH or in a known location that renders a page headless."""
    if configured := os.environ.get('NOTECHARTS_BROWSER'):
        return configured

    def matches(patterns: list[str]) -> list[str]:
        return [str(Path(match)) for pattern in patterns for match in sorted(glob.glob(pattern), reverse=True)]

    candidates = [*matches([_shell_location('*')]), *filter(None, map(shutil.which, _EXECUTABLES)),
                  *matches(_install_locations())]
    problems = []
    for path in candidates:
        if not (problem := _problem(path)):
            return path
        problems.append(problem)
    install = ('`notecharts.install_browser(with_deps=True)` once to download one (about 120 MB) with the '
               'system libraries it needs' if sys.platform == 'linux' else
               '`notecharts.install_browser()` once to download one (about 120 MB)')
    raise RuntimeError(
        f'Exporting to PNG/JPEG/SVG needs a Chromium-based browser that runs headless, and none was found. '
        f'Run {install}. You can also install Chrome, Edge, Brave or Chromium, or set NOTECHARTS_BROWSER '
        f'to a browser\'s path.' + ('\n\nTried:\n' + '\n'.join(problems) if problems else ''))


def install_browser(with_deps: bool = False) -> str:
    """Download a browser for exporting images and videos, on a machine that has none.

    Exports draw the chart in a headless Chromium-based browser, and use an installed Chrome,
    Edge, Brave or Chromium when there is one. Where there is none, as on Colab, in Docker or
    on a server, this downloads Google's Chrome headless shell, a browser made for drawing
    pages without a window, into notecharts' cache: about 120 MB, 290 MB unpacked. Exports use
    it from then on, ahead of installed browsers. Run it again to update it to the latest
    stable version.

    Args:
        with_deps: On Linux, first install the system libraries the browser needs and the
            machine lacks, with apt-get. It works as root, or through sudo without a password,
            as on Colab and in Docker. Elsewhere it does nothing.

    Returns:
        The path to the browser.

    Raises:
        RuntimeError: on Linux, system libraries are missing; the message has the apt-get
            command that installs them. Use with_deps=True, or run the command in a terminal
            when sudo needs a password.
        OSError: the download failed.

    Examples:
        On Colab:

        >>> install_browser(with_deps=True)
    """
    if with_deps:
        _install_packages()
    stable = json.loads(_fetch(HEADLESS_SHELL_INDEX))['channels']['Stable']
    path = Path(_shell_location(stable['version']))
    folder, versions = path.parents[1], path.parents[2]
    if not path.exists():
        url = next(d['url'] for d in stable['downloads']['chrome-headless-shell'] if d['platform'] == _shell_platform())
        print(f'Downloading Chrome headless shell {stable["version"]} into {folder}...')
        partial = versions.with_name(versions.name + '.part')
        shutil.rmtree(partial, ignore_errors=True)
        with zipfile.ZipFile(io.BytesIO(_fetch(url))) as archive:
            for member in archive.infolist():
                archive.extract(member, partial)
                if mode := member.external_attr >> 16:  # zipfile drops the executable bit
                    os.chmod(partial / member.filename, mode)
        _close_shared()
        shutil.rmtree(versions, ignore_errors=True)
        versions.mkdir(parents=True, exist_ok=True)
        partial.replace(folder)
    _problem.cache_clear()
    if problem := _problem(str(path)):
        if packages := _missing_packages():
            problem = ('The headless shell needs system libraries this machine lacks. Run '
                       f'`notecharts.install_browser(with_deps=True)`, or {_yourself(packages)}')
        raise RuntimeError(problem)
    return str(path)


def _install_packages() -> None:
    if not (packages := _missing_packages()):
        return
    if not shutil.which('apt-get'):
        raise RuntimeError('with_deps=True installs with apt-get, which this system lacks. Install your '
                           f'distribution\'s equivalents of these Debian packages, then run '
                           f'`notecharts.install_browser()` again: {" ".join(packages)}.')
    print(f'Installing system libraries: {" ".join(packages)}...')
    for command in _apt(packages, 'sudo', '-n'):  # -n: fail rather than wait for a password nobody can type
        result = subprocess.run(command, capture_output=True, text=True,
                                env={**os.environ, 'DEBIAN_FRONTEND': 'noninteractive'})
        if result.returncode:
            output = (result.stderr or result.stdout).strip().splitlines()[-5:]
            raise RuntimeError(f'{" ".join(command)} failed:' + ''.join(f'\n  {line}' for line in output)
                               + f'\n\nOr {_yourself(packages)}')


def _missing_packages() -> list[str]:
    """The Debian/Ubuntu packages providing the libraries the Linux headless shell links to that
    the system lacks. Ubuntu 24.04 renamed some with a ``t64`` suffix, and apt can't always map
    the old name (``libasound2`` has two providers), so the new name is used wherever apt knows it."""
    if sys.platform != 'linux':
        return []
    installed = set(re.findall(r'^\s*(\S+) \(', _run('/sbin/ldconfig', '-p'), re.M))
    if not installed:
        return []  # no ldconfig cache to ask, so nothing can be said
    known = set(_run('apt-cache', 'pkgnames').split())
    packages = dict.fromkeys(package for library, package in _SHELL_LIBRARIES.items() if library not in installed)
    return [f'{package}t64' if f'{package}t64' in known else package for package in packages]


def _apt(packages: list[str], *sudo: str) -> list[list[str]]:
    sudo = () if _is_root() else sudo
    return [[*sudo, 'apt-get', 'update'], [*sudo, 'apt-get', 'install', '-y', *packages]]


def _yourself(packages: list[str]) -> str:
    """How to install *packages* by hand. A notebook cell can run it only as root: ``sudo`` there
    has no terminal to ask for a password in."""
    command = ' && '.join(map(' '.join, _apt(packages, 'sudo')))
    where = 'in a notebook cell, start it with !' if _is_root() else 'run it in a terminal'
    return (f'install them yourself ({where}), then run `notecharts.install_browser()` again:'
            f'\n\n    {command}')


def _run(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True).stdout
    except OSError:
        return ''


def _shell_platform() -> str:
    arm = platform.machine().lower() in ('arm64', 'aarch64')
    if sys.platform == 'win32':
        return 'win64' if sys.maxsize > 2**32 else 'win32'
    if sys.platform == 'darwin':
        return 'mac-arm64' if arm else 'mac-x64'
    return 'linux-arm64' if arm else 'linux64'


def _shell_location(version: str) -> str:
    folder = f'chrome-headless-shell-{_shell_platform()}'
    exe = '.exe' if sys.platform == 'win32' else ''
    return str(cache_dir() / 'chrome-headless-shell' / version / folder / f'chrome-headless-shell{exe}')


@functools.cache
def _problem(path: str) -> str | None:
    """Why *path* can't render a page headless, with the browser's own last words, or ``None``."""
    try:
        browser = _Browser(path)
    except (OSError, RuntimeError, websocket.WebSocketException) as error:
        return str(error) if path in str(error) else f'{path}: {error}'
    try:
        if '<p>ok</p>' not in browser.load('<p>ok</p>'):
            return f'{path} did not render a page.{browser.output()}'
    except (OSError, RuntimeError, websocket.WebSocketException) as error:
        return f'{path} failed: {error}{browser.output()}'
    finally:
        browser.close()
    return None


def render_image(page: str) -> bytes:
    """Run a page holding an export-mode chart headless and return the image it publishes."""
    browser, dom = _with_browser(lambda browser: (browser.path, browser.load(page)))
    if not (match := _RESULT.search(dom)):
        raise RuntimeError(f'{browser} did not render the chart.')
    kind, text = match[1], html.unescape(match[2])
    if kind == 'error':
        raise RuntimeError(f'The chart failed to render: {text}')
    header, data = text.split(',', 1)
    if header.endswith(';base64'):
        return base64.b64decode(data)
    return urllib.parse.unquote_to_bytes(data)  # SVG data URLs are percent-encoded


def render_video(page: str, fps: float, duration: float | None) -> list[bytes]:
    """Run a page holding a video-export chart, stepping its clock one frame at a time, and return
    the frames, PNGs: for *duration* seconds, or until the chart has finished and then for
    ``_HOLD_SECONDS`` more."""
    def record(browser: _Browser) -> list[bytes]:
        with browser.tab(page) as session:
            error = browser.evaluate(session, "document.getElementById('notecharts-error')?.textContent")
            if error is not None:
                raise RuntimeError(f'The chart failed to render: {error}')
            frames: list[bytes] = []
            for i in range(max(1, round((duration or _LONGEST_SECONDS) * fps))):
                frame = browser.evaluate(session, f'__notechartsFrame({1000 / fps if i else 0})')
                # null when nothing was drawn since the last frame
                frames.append(base64.b64decode(frame['image'].split(',', 1)[1]) if frame['image'] else frames[-1])
                if duration is None and frame['done']:
                    return frames + frames[-1:] * round(_HOLD_SECONDS * fps)
            if duration is None:
                raise RuntimeError(f'The chart was still animating after {_LONGEST_SECONDS} s, as endless motion '
                                   '(a ripple, autoRotate) is: pass duration= in seconds.')
            return frames

    return _with_browser(record)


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


def _file(url: str) -> str:
    """A ``file://`` URL's content in base64, encoded again only when the file changes."""
    path = Path(urllib.request.url2pathname(urllib.parse.urlparse(url).path))
    stat = path.stat()
    return _encoded(path, stat.st_mtime_ns, stat.st_size)


@functools.lru_cache(maxsize=16)
def _encoded(path: Path, mtime: int, size: int) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def _is_root() -> bool:
    """Chromium refuses to start its sandbox as root (Colab, Docker)."""
    return hasattr(os, 'geteuid') and os.geteuid() == 0
