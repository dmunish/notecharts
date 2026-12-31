"""Find a Chromium-based browser for exporting, or download one: where they are installed, which one
renders a page headless, and the system libraries the downloaded headless shell needs on Linux."""

import functools
import glob
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import websocket

from ._assets import HEADLESS_SHELL_INDEX, TROUBLESHOOTING, _fetch, cache_dir
from ._cdp import Browser, close_shared, is_root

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
        f'Exporting to PNG/JPEG/SVG/PDF needs a Chromium-based browser that runs headless, and none was found. '
        f'Run {install}. You can also install Chrome, Edge, Brave or Chromium, or set NOTECHARTS_BROWSER '
        f'to a browser\'s path.' + ('\n\nTried:\n' + '\n'.join(problems) if problems else '')
        + f'\n\nSee {TROUBLESHOOTING}no-browser-was-found')


def install_browser(with_deps: bool = False) -> str:
    """Download a browser for exporting images and videos, where there is none.

    ```python
    install_browser(with_deps=True)
    ```

    Exports draw the chart in a headless Chromium-based browser. They use,
    in order: the one named by the environment variable NOTECHARTS_BROWSER,
    the one this function downloaded, then an installed Chrome, Edge, Brave
    or Chromium. Where there is none, as on Colab, in Docker or on a server,
    this downloads Google's Chrome headless shell into notecharts' cache:
    about 120 MB, 290 MB unpacked. Run it again to update it.

    Guide: https://dmunish.github.io/notecharts/docs/images#check-for-a-browser

    Args:
        with_deps: On Linux, first install the system libraries it needs.
            They are the ones the machine lacks, installed with apt-get. It
            works as root, or through sudo without a password, as on Colab
            and in Docker. Elsewhere it does nothing.

    Returns:
        The path to the browser.

    Raises:
        RuntimeError: on Linux, system libraries are missing. The message has
            the apt-get command that installs them: use with_deps=True, or
            run it in a terminal when sudo needs a password.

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
        close_shared()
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
    sudo = () if is_root() else sudo
    return [[*sudo, 'apt-get', 'update'], [*sudo, 'apt-get', 'install', '-y', *packages]]


def _yourself(packages: list[str]) -> str:
    """How to install *packages* by hand. A notebook cell can run it only as root: ``sudo`` there
    has no terminal to ask for a password in."""
    command = ' && '.join(map(' '.join, _apt(packages, 'sudo')))
    where = 'in a notebook cell, start it with !' if is_root() else 'run it in a terminal'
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
        browser = Browser(path)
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
