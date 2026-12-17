"""Prepare what the playground loads, so starting it costs downloads rather than compiling.

Pyodide's wheels hold Python source only, so the browser compiled pandas on every visit: 5 of the 6 s that
"import pandas" took. Here CPython of Pyodide's minor version compiles every module the playground can import, as
checked-hash pycs: Python checks each against its source's hash, so a source that differs is compiled again, never run
stale.

Writes public/wheels/ (the wheels Pyodide lacks, and bytecode.zip) and public/nc/playground.json, which the worker
and the prefetch on every page read; its paths are relative to it.
"""

import io
import json
import re
import subprocess
import tempfile
import urllib.request
import zipfile
from importlib.metadata import version
from pathlib import Path

DOCS = Path(__file__).parents[1]
WHEELS = DOCS / 'public' / 'wheels'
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


def pypi_wheel(name: str) -> str:
    """The pure-Python wheel of *name* at the version installed here, copied into public/wheels."""
    release = json.loads(fetch(f'https://pypi.org/pypi/{name}/{version(name)}/json'))
    url = next(f['url'] for f in release['urls'] if f['filename'].endswith('-none-any.whl'))
    (WHEELS / url.rsplit('/', 1)[-1]).write_bytes(fetch(url))
    return url.rsplit('/', 1)[-1]


def bytecode(wheels: list[bytes], python: str, site: str) -> bytes:
    """A zip of the __pycache__ folders for every importable module in *wheels* but tests, compiled by CPython *python*.

    Importable: a top-level module, or inside a top-level package. Some wheels also carry their build, docs and tests.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for wheel in wheels:
            with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
                names = set(archive.namelist())
                for name in names:
                    top = name.split('/')[0]
                    if (name.endswith('.py') and '/tests/' not in name
                            and (top == name or f'{top}/__init__.py' in names)):
                        archive.extract(name, root)
        subprocess.run(['uv', 'run', '--no-project', '--python', python, 'python', '-m', 'compileall', '-q', '-j', '0',
                        '--invalidation-mode', 'checked-hash', '-s', str(root), '-p', site, str(root)], check=True)
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
            for pyc in root.rglob('*.pyc'):
                archive.write(pyc, pyc.relative_to(root).as_posix())
        return out.getvalue()


def write(notecharts_wheel: str) -> dict:
    lock = json.loads(fetch(PYODIDE + 'pyodide-lock.json'))
    python = '.'.join(lock['info']['python'].split('.')[:2])
    site = f'/lib/python{python}/site-packages'
    packages = with_dependencies(lock, PACKAGES)
    ours = [pypi_wheel(name) for name in FROM_PYPI] + [notecharts_wheel]
    compiled = [fetch(PYODIDE + lock['packages'][name]['file_name']) for name in packages]
    compiled += [(WHEELS / name).read_bytes() for name in ours]
    (WHEELS / 'bytecode.zip').write_bytes(bytecode(compiled, python, site))
    files = {
        'pyodide': PYODIDE, 'site': site, 'packages': packages, 'wheels': ours, 'bytecode': 'bytecode.zip',
        'prefetch': [PYODIDE + name for name in CORE] + [PYODIDE + lock['packages'][name]['file_name'] for name in packages]
                    + [f'../wheels/{name}' for name in ours + ['bytecode.zip']],  # from this file
    }
    (DOCS / 'public' / 'nc' / 'playground.json').write_text(json.dumps(files, indent=1), encoding='utf-8')
    return files
