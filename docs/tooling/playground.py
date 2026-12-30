"""Prepare what the playground loads, so starting it costs downloads rather than compiling.

Pyodide's wheels hold Python source only, so the browser compiled pandas on every visit: 5 of the 6 s that
"import pandas" took. Here CPython of Pyodide's minor version compiles every module the playground can import, as
checked-hash pycs: Python checks each against its source's hash, so a source that differs is compiled again, never run
stale.

Writes public/python/, two archives to unpack into site-packages and a snapshot to start from, and
public/nc/playground.json, which the worker and ahead.ts read; its paths are relative to it. Each file is named by what went into it, so a browser
that kept it never needs it again: GitHub Pages lets a file be cached for ten minutes and changes its ETag with every
deploy. notecharts is an archive of its own, 0.6 MB, so a new version leaves the other 6 MB where they are.
"""

import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from importlib.metadata import version
from pathlib import Path

from notecharts._browser import find_browser
from notecharts._cdp import with_browser

DOCS = Path(__file__).parents[1]
WHEELS = DOCS / '.cache' / 'wheel'
OUT = DOCS / 'public' / 'python'
CACHE = DOCS / '.cache'
PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/'
CORE = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
PACKAGES = ['numpy', 'pandas', 'typing-extensions']  # from Pyodide, with what they depend on
FROM_PYPI = ['palettable', 'websocket-client']  # the rest of the wheel's dependencies; runtime.py stubs IPython


def fetch(url: str) -> bytes:
    """*url*'s bytes, kept in .cache: the URLs are versioned, so a copy never goes stale."""
    path = CACHE / re.sub(r'\W+', '-', url.split('//', 1)[1])
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as response:
            path.write_bytes(response.read())
    return path.read_bytes()


def with_dependencies(lock: dict, names: list[str]) -> list[str]:
    found: list[str] = []
    for name in names:
        for each in with_dependencies(lock, lock['packages'][name]['depends']) + [name]:
            if each not in found:
                found.append(each)
    return found


def pypi_wheel(name: str) -> bytes:
    """The pure-Python wheel of *name* at the version installed here."""
    release = json.loads(fetch(f'https://pypi.org/pypi/{name}/{version(name)}/json'))
    url = next(f['url'] for f in release['urls'] if f['filename'].endswith('-none-any.whl'))
    return fetch(url)


def named(name: str, *parts: bytes) -> str:
    """A file's name, from what goes into it: CPython doesn't write the same bytecode twice."""
    digest = hashlib.sha256(Path(__file__).read_bytes().replace(b'\r\n', b'\n'))
    for part in parts:
        digest.update(hashlib.sha256(part).digest())
    return f'{name}-{digest.hexdigest()[:12]}'


def archive(compiled: list[bytes], whole: list[bytes], python: str, site: str) -> bytes:
    """A zip of the wheels *whole*, and of the __pycache__ folders for every importable module but tests in them and in
    the wheels *compiled*, which Pyodide installs itself.

    Importable: a top-level module, or inside a top-level package. Some wheels also carry their build, docs and tests.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for wheel in compiled + whole:
            with zipfile.ZipFile(io.BytesIO(wheel)) as packed:
                names = set(packed.namelist())
                for name in names:
                    top = name.split('/')[0]
                    if (name.endswith('.py') and '/tests/' not in name
                            and (top == name or f'{top}/__init__.py' in names)):
                        packed.extract(name, root)
        subprocess.run(['uv', 'run', '--no-project', '--python', python, 'python', '-m', 'compileall', '-q', '-j', '0',
                        '--invalidation-mode', 'checked-hash', '-s', str(root), '-p', site, str(root)], check=True)
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as made:
            for wheel in whole:
                with zipfile.ZipFile(io.BytesIO(wheel)) as packed:
                    for name in packed.namelist():
                        made.writestr(name, packed.read(name))
            for pyc in root.rglob('*.pyc'):
                made.write(pyc, pyc.relative_to(root).as_posix())
        return out.getvalue()


def snapshot(files: dict) -> tuple[list[str], bytes]:
    """The standard modules a full start imports, and the memory of a Python that has them, gzipped (snapshot.js)."""
    source = Path(__file__).with_name('snapshot.js').read_text(encoding='utf-8')
    task = {**files, 'archives': [base64.b64encode((DOCS / 'public' / 'nc' / name).read_bytes()).decode()
                                  for name in files['archives']],
            'runtime': (DOCS / 'components' / 'playground' / 'runtime.py').read_text(encoding='utf-8')}
    script = f"""new Promise((resolve) => {{
        const worker = new Worker(URL.createObjectURL(new Blob([{json.dumps(source)}], {{ type: 'text/javascript' }})),
                                  {{ type: 'module' }});
        worker.onmessage = ({{ data }}) => {{ worker.terminate(); resolve(data); }};
        worker.onerror = () => resolve({{ error: 'its worker did not start' }});
        worker.postMessage({json.dumps(task)});
    }})"""

    def make(browser) -> dict:
        # A page of the CDN's own, since a blank one has no origin to start a module worker from.
        target = browser.call('Target.createTarget', url='about:blank')['targetId']
        try:
            session = browser.call('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
            browser.call('Page.enable', session)
            browser.call('Page.navigate', session, url=PYODIDE + 'pyodide-lock.json')
            browser.wait('Page.loadEventFired', session)
            return browser.call('Runtime.evaluate', session, expression=script, awaitPromise=True,
                                returnByValue=True)['result']['value']
        finally:
            browser.call('Target.closeTarget', targetId=target)

    made = with_browser(find_browser, make)
    if 'error' in made:
        raise RuntimeError(made['error'])
    return made['modules'], base64.b64decode(made['snapshot'])


def write(notecharts_wheel: str) -> dict:
    lock = json.loads(fetch(PYODIDE + 'pyodide-lock.json'))
    python = '.'.join(lock['info']['python'].split('.')[:2])
    site = f'/lib/python{python}/site-packages'
    packages = with_dependencies(lock, PACKAGES)
    pyodides = [fetch(PYODIDE + lock['packages'][name]['file_name']) for name in packages]
    pypi = [pypi_wheel(name) for name in FROM_PYPI]
    wheel = (WHEELS / notecharts_wheel).read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        old.unlink()
    archives = []
    for name, compiled, whole in (('libraries', pyodides, pypi), ('notecharts', [], [wheel])):
        archives.append(f'{named(name, *compiled, *whole)}.zip')
        (OUT / archives[-1]).write_bytes(archive(compiled, whole, python, site))
    files = {
        'pyodide': PYODIDE, 'site': site, 'packages': packages, 'archives': [f'../python/{name}' for name in archives],
        'prefetch': [PYODIDE + name for name in CORE] + [PYODIDE + lock['packages'][name]['file_name'] for name in packages],
    }
    try:
        modules, memory = snapshot(files)
        # .bin, so that no server takes it for a compressed response and unpacks it.
        name = f"{named('snapshot', PYODIDE.encode(), *(m.encode() for m in modules))}.bin"
        (OUT / name).write_bytes(memory)
        files['snapshot'] = f'../python/{name}'
    except (OSError, RuntimeError) as error:
        print(f'  warning: no snapshot, so Python starts in twice the time: {error}', file=sys.stderr)
    (DOCS / 'public' / 'nc' / 'playground.json').write_text(json.dumps(files, indent=1), encoding='utf-8')
    return files
