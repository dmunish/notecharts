import struct

import pytest

from notecharts import Chart, JSCode, _export
from notecharts._assets import LIBRARIES

OPTIONS = {
    'title': {'text': 'Température'},
    'tooltip': {'formatter': JSCode('function (p) { return p.name; }')},
    'xAxis': {'type': 'category', 'data': list('abcde')},
    'yAxis': {},
    'series': [{'type': 'bar', 'data': [3, 1, 4, 1, 5]}],
}


def has_browser() -> bool:
    try:
        _export.find_browser()
        return True
    except RuntimeError:
        return False


needs_browser = pytest.mark.skipif(not has_browser(), reason='no Chromium-based browser installed')


def test_browser_from_environment(monkeypatch):
    monkeypatch.setenv('NOTECHARTS_BROWSER', '/opt/custom/chrome')
    assert _export.find_browser() == '/opt/custom/chrome'


def test_missing_browser_explains_how_to_install(monkeypatch):
    monkeypatch.delenv('NOTECHARTS_BROWSER', raising=False)
    monkeypatch.setattr(_export.shutil, 'which', lambda name: None)
    monkeypatch.setattr(_export, '_install_locations', lambda: [])
    with pytest.raises(RuntimeError, match='NOTECHARTS_BROWSER'):
        _export.find_browser()


def test_notebook_html_loads_from_cdn_and_export_html_from_disk():
    chart = Chart(OPTIONS)
    assert LIBRARIES['echarts'] in chart._make_chart_html()
    exported = chart._make_chart_html(export='png')
    assert 'cdn.jsdelivr' not in exported and 'file://' in exported


@needs_browser
@pytest.mark.parametrize('fmt, magic', [('png', b'\x89PNG'), ('jpeg', b'\xff\xd8\xff'), ('svg', b'<svg')])
def test_export_formats_including_jscode(fmt, magic):
    assert Chart(OPTIONS, width=400, height=300).save(fmt).startswith(magic)


@needs_browser
def test_png_is_scaled_by_device_pixel_ratio(tmp_path):
    path = tmp_path / 'chart.png'
    Chart(OPTIONS, width=400, height=300, devicePixelRatio=2).save(path=path)
    width, height = struct.unpack('>II', path.read_bytes()[16:24])  # IHDR
    assert (width, height) == (800, 600)
