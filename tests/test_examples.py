"""The logo's notebook, which the README's banner is drawn from."""

import json
import re
import sys
from pathlib import Path

root = Path(__file__).parents[1]
sys.path.insert(0, str(root / 'scripts'))
import brand  # noqa: E402


def test_the_logo_is_in_the_brands_colours():
    """The notebook runs alone, so it can't import them."""
    cells = json.loads((root / 'examples' / 'ammonite-logo.ipynb').read_text(encoding='utf-8'))['cells']
    scope = {}
    exec('\n'.join(''.join(c['source']) for c in cells if c['cell_type'] == 'code'), scope)
    assert (scope['BLUE'], scope['WHITE']) == (brand.LIGHT['blue'], brand.WHITE)
    drawn = set(re.findall(r' fill="(#\w+)"', (root / 'assets' / 'logo.svg').read_text(encoding='utf-8')))
    assert drawn == {brand.LIGHT['blue'], brand.WHITE}, 'run scripts/make_gallery.py'
