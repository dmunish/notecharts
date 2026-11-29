from typing import get_args

import pytest

from notecharts import Palette, PaletteBrowser
from notecharts.palette import PaletteName, _browser
from notecharts.palette._catalog import PALETTES


def test_every_named_palette_loads_and_is_typed():
    assert set(get_args(PaletteName)) == set(PALETTES)
    for name in PALETTES:
        assert len(Palette(name, 3)) == 3


def test_interpolates_custom_colours_end_to_end():
    assert Palette(['#000000', '#ffffff'], 3) == ['#000000', '#808080', '#ffffff']
    assert Palette(['#000', '#fff'], 3, reverse=True) == ['#ffffff', '#808080', '#000000']


@pytest.mark.parametrize('fmt, alpha, expected', [
    ('hex', 1, '#ff0000'), ('hex', 0.5, '#ff000080'),
    ('rgb', 1, 'rgb(255, 0, 0)'), ('rgba', 0.5, 'rgba(255, 0, 0, 0.50)'),
    ('hsv', 1, 'hsv(0.0, 100.0, 100.0)'),
])
def test_formats(fmt, alpha, expected):
    assert Palette('rgb(255, 0, 0)', 1, format=fmt, alpha=alpha) == [expected]


def test_value_and_saturation_set_or_shift():
    assert Palette('#ff0000', 1, value=0.5) == Palette('#ff0000', 1, value='-0.5') == ['#800000']
    assert Palette('#ff0000', 1, saturation=0) == ['#ffffff']


def test_saturating_greys_is_deterministic():
    # Interpolated greys carry float noise; without snapping their hue is arbitrary.
    for color in Palette(['#000000', '#ffffff'], 9, saturation=0.5, value=1.0):
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        assert r >= g == b


@pytest.mark.parametrize('args', [('NotAPalette', 3), ('Viridis', 0), ('#ff0000', 1, 'cmyk'), ('rgb(300, 0, 0)', 1)])
def test_invalid_input_raises(args):
    with pytest.raises(ValueError):
        Palette(*args)


def test_browser_shows_names_and_custom_colours(monkeypatch):
    shown = []
    monkeypatch.setattr(_browser, 'display', lambda html: shown.append(html.data))
    PaletteBrowser(['viridis', 'Magma'])
    PaletteBrowser(['#003566', '#ffc300'], mode='gradient')
    assert 'Viridis' in shown[0] and 'Magma' in shown[0]
    assert 'Custom Palette' in shown[1] and 'linear-gradient' in shown[1]
