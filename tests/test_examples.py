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
    *cells, _ = [''.join(c['source']) for c in cells if c['cell_type'] == 'code']  # the last one exports
    exec('\n'.join(cells), scope)
    assert (scope['BLUE'], scope['WHITE']) == (brand.LIGHT['blue'], brand.WHITE)
    svg = (root / 'assets' / 'logo.svg').read_text(encoding='utf-8')
    assert set(re.findall(r' fill="(#\w+)"', svg)) == {brand.LIGHT['blue'], brand.WHITE}, 'run scripts/make_gallery.py'
    assert svg.count('class="slice"') == scope['SLICES'], "ECharts' class for the slices has changed"
