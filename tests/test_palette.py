from typing import get_args

import pytest

from notecharts import browse_palettes, gradient, palette
from notecharts.palette import PaletteName, _browser
from notecharts.palette._catalog import PALETTES

SET2 = ['#66c2a5', '#fc8d62', '#8da0cb', '#e78ac3', '#a6d854', '#ffd92f', '#e5c494', '#b3b3b3']


def test_every_named_palette_loads_and_is_typed():
    assert set(get_args(PaletteName.__value__)) == set(PALETTES)
    for name in PALETTES:
        assert len(palette(name, 3)) == 3


def test_qualitative_palettes_give_their_own_colours_in_order():
    assert palette('set2', 3) == SET2[:3]
    assert palette('Set2', 10) == SET2 + SET2[:2]
    assert palette('Set2', 2, reverse=True) == SET2[::-1][:2]


def test_custom_colours_are_blended():
    assert palette(['#000000', '#ffffff'], 3) == ['#000000', '#808080', '#ffffff']
    assert palette(['#000', '#fff'], 3, reverse=True) == ['#ffffff', '#808080', '#000000']


def test_adjustments():
    assert palette('#ff0000', 1, lighten=-0.5) == ['#800000']
    assert palette('#ff0000', 1, saturate=-1) == ['#ffffff']
    assert palette('rgb(255, 0, 0)', 1, alpha=0.5) == ['rgba(255, 0, 0, 0.5)']


def test_saturating_greys_is_deterministic():
    # Interpolated greys carry float noise; without snapping their hue is arbitrary.
    for color in palette(['#000000', '#ffffff'], 9, saturate=0.5, lighten=0.2):
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        assert r >= g == b


def test_gradient_is_an_echarts_linear_gradient():
    vertical = gradient(['#000000', '#ffffff'])
    assert (vertical['type'], vertical['x2'], vertical['y2']) == ('linear', 0, 1)
    assert [s['offset'] for s in vertical['colorStops']] == [0, 0.25, 0.5, 0.75, 1]
    assert gradient('Viridis', horizontal=True)['x2'] == 1


@pytest.mark.parametrize('args, kwargs', [
    (('NotAPalette', 3), {}), (('Viridis', 0), {}), (('rgb(300, 0, 0)', 1), {}), (('rgba(0, 0, 0, 2)', 1), {}), (('Viridis', 2), {'lighten': 2}),
])
def test_invalid_input_raises(args, kwargs):
    with pytest.raises(ValueError):
        palette(*args, **kwargs)


def test_browser_shows_names_and_custom_colours(monkeypatch):
    shown = []
    monkeypatch.setattr(_browser, 'display', lambda html: shown.append(html.data))
    browse_palettes(['viridis', 'Magma'])
    browse_palettes(['#003566', '#ffc300'], mode='gradient')
    assert 'Viridis' in shown[0] and 'Magma' in shown[0]
    assert all(html.count('onclick') == 1 for html in shown)  # one a swatch made 410 KB of all 185
    assert 'Custom Palette' in shown[1] and 'linear-gradient' in shown[1]


def test_colours_keep_their_own_opacity():
    # A fade to transparent is the commonest gradient; dropping input alpha made it impossible.
    assert palette(['#4e79a7', '#4e79a700'], 3) == ['#4e79a7', 'rgba(78, 121, 167, 0.5)', 'rgba(78, 121, 167, 0)']
    assert palette('rgba(255, 0, 0, 0.5)', 1, alpha=0.5) == ['rgba(255, 0, 0, 0.25)']
    assert palette('#f008', 1, lighten=-0.5) == ['rgba(128, 0, 0, 0.533)']
    stops = gradient(['#4e79a7', '#4e79a700'], alpha=0.4)['colorStops']
    assert (stops[0]['color'], stops[-1]['color']) == ('rgba(78, 121, 167, 0.4)', 'rgba(78, 121, 167, 0)')


def test_n_defaults_to_a_palettes_own_colours_and_scales_ask_for_it():
    assert palette('Set2') == SET2
    assert palette(['#000', '#fff']) == ['#000000', '#ffffff'] and palette('#f00') == ['#ff0000']
    with pytest.raises(ValueError, match=r"say how many: palette\('Viridis', 5\)"):
        palette('Viridis')


def test_r_names_run_a_palette_backwards_everywhere():
    assert palette('Viridis_r', 4) == palette('Viridis', 4, reverse=True) == palette('viridis_R', 4)
    assert palette('Set2_r') == SET2[::-1]
    assert palette('Viridis_r', 4, reverse=True) == palette('Viridis', 4)
    assert gradient('Teal_r') == gradient('Teal', reverse=True)


def test_browser_filters_by_kind(monkeypatch):
    shown = []
    monkeypatch.setattr(_browser, 'display', lambda html: shown.append(html.data))
    browse_palettes(type='diverging')
    assert 'RdBu' in shown[0] and 'Viridis' not in shown[0] and 'Set2' not in shown[0]
    with pytest.raises(ValueError):
        browse_palettes(type='cyclic')
