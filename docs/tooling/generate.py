"""Generate everything the site reads from the library: run before every build.

    bun run gen

Builds the wheel and the bytecode the playground loads, writes the reference from the docstrings, runs every example and example file, and draws
the landing page's charts. Everything it writes is git-ignored.
"""

import subprocess
import time
from pathlib import Path

import examples
import options
import playground
import reference
import releases
import showcase
import snippets
import why

DOCS = Path(__file__).parents[1]


def wheel() -> str:
    """Build the wheel from the working tree, so the playground runs the code the reference describes."""
    out = DOCS / 'public' / 'wheels'
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.whl'):
        old.unlink()
    subprocess.run(['uv', 'build', '--wheel', '-q', '-o', str(out), str(DOCS.parent)], check=True)
    return next(out.glob('*.whl')).name


if __name__ == '__main__':
    start = time.perf_counter()
    name = wheel()
    print(f'wheel: {name}; playground: {len(playground.write(name)["prefetch"])} files')
    print(f'reference: {len(reference.write())} pages')
    print(f'options reference: {options.write()} pages')
    print(f'releases: {releases.write()} found')
    print(f'snippets: {snippets.write()} blocks run')
    print(f'examples: {examples.write()} built')
    print(f'showcase: {showcase.write()} charts')
    print(f'why: {why.write()} measurements')
    print(f'done in {time.perf_counter() - start:.1f} s')
