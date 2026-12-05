import io
import re
import struct
import sys
import urllib.error

import pytest

from notecharts import Chart, JS, _assets, _export, scatter
from notecharts import chart as chart_module
from notecharts._assets import LIBRARIES

OPTIONS = {
    'title': {'text': 'Température'},
    'tooltip': {'formatter': JS('function (p) { return p.name; }')},
    'xAxis': {'type': 'category', 'data': list('abcde')},
    'yAxis': {},
    'series': [{'type': 'bar', 'data': [3, 1, 4, 1, 5]}],
}


def has_browser() -> bool:
    try:
        return bool(_export.find_browser())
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


def test_browsers_that_do_not_render_are_skipped(monkeypatch):
    monkeypatch.delenv('NOTECHARTS_BROWSER', raising=False)
    found = {'google-chrome': '/stub/chrome', 'chromium': '/real/chromium'}
    monkeypatch.setattr(_export.shutil, 'which', found.get)
    monkeypatch.setattr(_export, '_install_locations', lambda: [])

    class Browser:
        def __init__(self, path):
            if path == '/stub/chrome':  # a launcher stub exits at once and prints nothing
                raise RuntimeError(f'{path} did not start headless.')

        def load(self, url):
            return '<html><body><p>ok</p></body></html>'

        def close(self):
            pass

    monkeypatch.setattr(_export, '_Browser', Browser)
    _export._renders.cache_clear()
    assert _export.find_browser() == '/real/chromium'


def test_a_program_that_exits_at_once_is_not_a_browser():
    with pytest.raises(RuntimeError, match='did not start headless'):
        _export._Browser(sys.executable)  # rejects the headless flags and exits, like a launcher stub


@needs_browser
def test_exports_reuse_one_browser_until_it_has_been_idle(monkeypatch):
    monkeypatch.setattr(_export, '_IDLE_SECONDS', 0.5)
    Chart(OPTIONS).to_image()
    first = _export._shared
    Chart(OPTIONS).to_image()
    assert _export._shared is first and first.process.poll() is None
    _export._idle.join(timeout=10)
    assert _export._shared is None and first.process.poll() is not None


@needs_browser
def test_a_dead_browser_is_replaced(monkeypatch):
    Chart(OPTIONS).to_image()
    _export._shared.process.kill()
    _export._shared.process.wait()
    assert Chart(OPTIONS).to_image().startswith(b'\x89PNG')


def test_notebooks_load_libraries_from_cdn_and_exports_from_disk():
    chart = Chart(OPTIONS)
    assert LIBRARIES['echarts'] in chart.to_html()
    exported = chart._html(export='png')
    assert 'cdn.jsdelivr' not in exported and 'file://' in exported


def test_offline_charts_embed_the_libraries_and_fonts(monkeypatch, run_js):
    monkeypatch.setenv('NOTECHARTS_OFFLINE', '1')
    html = Chart(OPTIONS, theme='paper').to_html()
    assert 'https://' not in html and 'data:text/javascript;base64,' in html and 'data:text/css;base64,' in html
    assert run_js(Chart(OPTIONS))['error'] is None


def test_a_library_that_cannot_be_downloaded_says_where_it_is_cached(monkeypatch, tmp_path):
    monkeypatch.setattr(_assets, 'cache_dir', lambda: tmp_path)

    def offline(url):
        raise urllib.error.URLError('offline')

    monkeypatch.setattr(_assets, '_fetch', offline)
    with pytest.raises(OSError, match=f'Could not download .*echarts.min.js.* {re.escape(str(tmp_path))}'):
        Chart(OPTIONS)._html(source='inline')


@needs_browser
def test_saved_html_is_a_whole_page_that_needs_no_internet(tmp_path):
    path = tmp_path / 'chart.html'
    Chart(OPTIONS, theme='paper').save(path)
    page = path.read_text(encoding='utf-8')
    assert page.startswith('<!DOCTYPE html>') and 'https://' not in page
    dom = _export._with_browser(lambda browser: browser.load(path.as_uri()))
    assert '<canvas' in dom and '">notecharts: ' not in dom  # chart.js shows an error in the chart's place


@pytest.mark.parametrize('options, gl', [
    (OPTIONS, False),
    ({'series': [{'type': 'scatter', 'data': [{'type': 'surface'}]}]}, False),  # data is never an option
    ({'grid3D': {}, 'series': [{'type': 'scatter3D', 'data': [[1, 2, 3]]}]}, True),
    ({'globe': {}}, True),
    ({'series': [{'type': 'surface', 'data': [[0, 0, 1]]}]}, True),
    ({'baseOption': {'timeline': {}}, 'options': [{'series': [{'type': 'scatterGL'}]}]}, True),
])
def test_echarts_gl_loads_only_for_charts_that_use_it(options, gl):
    chart = Chart(options)
    assert (LIBRARIES['echarts-gl'] in chart.to_html()) is gl
    assert ('echarts-gl' in chart._html(export='png')) is gl


def test_exports_load_fonts_from_disk_with_the_fonts_inlined(monkeypatch, tmp_path):
    monkeypatch.setattr(_assets, 'cache_dir', lambda: tmp_path)
    css = b"@font-face { font-family: 'Inter'; font-weight: 400; src: url(https://fonts.gstatic.com/inter.woff2); }"
    monkeypatch.setattr(_assets, '_fetch', lambda url: css if 'googleapis' in url else b'font bytes')
    exported = Chart(OPTIONS, theme='paper')._html(export='png')
    assert 'fonts.googleapis' not in exported and 'fonts.gstatic' not in exported
    [cached] = tmp_path.glob('fonts_*.css')
    assert cached.as_uri() in exported
    assert b'url(data:font/woff2;base64,Zm9udCBieXRlcw==)' in cached.read_bytes()


def test_a_variable_font_is_embedded_once_for_all_its_weights(monkeypatch):
    def face(weight, file):
        return b"@font-face { font-family: 'Inter'; font-weight: %d; src: url(https://fonts.gstatic.com/%b); }" % (weight, file)

    fetched = []
    monkeypatch.setattr(_assets, '_fetch', lambda url: fetched.append(url) or b'font')
    css = _assets._inline_fonts(face(300, b'v.woff2') + face(400, b'v.woff2') + face(800, b'v.woff2') + face(400, b's.woff2'))
    assert css.count(b'@font-face') == 2 and len(fetched) == 2
    assert b'font-weight: 300 800;' in css and b'font-weight: 400 400;' in css


def test_offline_exports_still_use_installed_fonts(monkeypatch, tmp_path, run_js):
    monkeypatch.setattr(_assets, 'cache_dir', lambda: tmp_path)
    monkeypatch.setattr(chart_module, 'library_urls', lambda names, source: {})  # stubbed in Node

    def offline(url):
        raise urllib.error.URLError('offline')

    monkeypatch.setattr(_assets, '_fetch', offline)
    received = run_js(Chart(OPTIONS, theme='paper'), export='png')
    assert received['error'] is None and received['fonts'] == []


@needs_browser
def test_exported_text_uses_the_named_font():
    def title(font):
        return Chart({'title': {'text': 'Hamburgefonstiv', 'textStyle': {'fontFamily': font, 'fontSize': 40}}},
                     width=600, height=100).to_image()
    assert title('Josefin Sans') != title('sans-serif')


@needs_browser
def test_exported_text_uses_each_weight_of_a_font():
    def title(weight):
        return Chart({'title': {'text': 'Hamburgefonstiv', 'textStyle': {'fontFamily': 'Inter', 'fontSize': 40,
                                                                          'fontWeight': weight}}},
                     width=600, height=100).to_image()
    assert len({title(300), title(500), title(800)}) == 3


@needs_browser
@pytest.mark.parametrize('fmt, magic', [('png', b'\x89PNG'), ('jpeg', b'\xff\xd8\xff'), ('svg', b'<svg')])
def test_every_format_exports_and_displays(fmt, magic):
    image = Chart(OPTIONS, width=400, height=300).to_image(fmt)
    assert image.startswith(magic)
    shown = {'png': image._repr_png_, 'jpeg': image._repr_jpeg_, 'svg': image._repr_svg_}[fmt]()
    assert shown is not None


@needs_browser
def test_saved_png_is_scaled_by_pixel_ratio(tmp_path):
    path = tmp_path / 'chart.png'
    Chart(OPTIONS, width=400, height=300, pixel_ratio=2).save(path)
    assert struct.unpack('>II', path.read_bytes()[16:24]) == (800, 600)  # IHDR width, height


@needs_browser
def test_browser_errors_reach_python():
    broken = {'series': JS('(function () { throw new Error("boom"); })()')}
    with pytest.raises(RuntimeError, match='failed to render: boom'):
        Chart(broken).to_image()


@needs_browser
def test_3d_charts_export_after_echarts_gl_has_drawn():
    pil = pytest.importorskip('PIL.Image')
    chart = scatter(x=[0, 1, 2], y=[0, 2, 1], z=[1, 0, 2], width=400, height=400, theme='light')
    image = pil.open(io.BytesIO(chart.to_image())).convert('L')
    assert image.crop((0, 0, 400, 40)).getextrema()[0] > 240  # a blank band above the box, not a close-up
