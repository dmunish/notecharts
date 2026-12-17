"""Generate everything the site reads from the library: run before every build.

    npm run gen

Builds the wheel the playground installs, writes the reference from the docstrings, runs every example, and draws
the landing page's charts. Everything it writes is git-ignored.
"""

import subprocess
import time
from pathlib import Path

import reference
import showcase
import snippets

DOCS = Path(__file__).parents[1]


def wheel() -> str:
    """Build the wheel from the working tree, so the playground runs the code the reference describes."""
    out = DOCS / 'public' / 'wheels'
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.whl'):
        old.unlink()
    subprocess.run(['uv', 'build', '--wheel', '-q', '-o', str(out), str(DOCS.parent)], check=True)
    name = next(out.glob('*.whl')).name
    (DOCS / '.env').write_text(f'PUBLIC_NOTECHARTS_WHEEL={name}\n', encoding='utf-8')
    return name


if __name__ == '__main__':
    start = time.perf_counter()
    print(f'wheel: {wheel()}')
    print(f'reference: {len(reference.write())} pages')
    print(f'snippets: {snippets.write()} blocks run')
    print(f'showcase: {showcase.write()} charts')
    print(f'done in {time.perf_counter() - start:.1f} s')
