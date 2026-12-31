import functools
import html
import io
import json
import os
import re
import struct
import subprocess
import sys
import urllib.error
import zipfile
from pathlib import Path
from typing import get_args

import pandas as pd
import pytest

from notecharts import Chart, JS, _assets, _browser, _cdp, _export, _html, _video, bar, heatmap, line, pie, scatter
from notecharts import chart as chart_module
from notecharts._assets import LIBRARIES
from notecharts._html import page as _page
from notecharts.themes import ThemeName

OPTIONS = {
    'title': {'text': 'Température'},
    'tooltip': {'formatter': JS('function (p) { return p.name; }')},
    'xAxis': {'type': 'category', 'data': list('abcde')},
    'yAxis': {},
    'series': [{'type': 'bar', 'data': [3, 1, 4, 1, 5]}],
}


def has_browser() -> bool:
    try:
        return bool(_browser.find_browser())
    except RuntimeError:
        return False


needs_browser = pytest.mark.skipif(not has_browser(), reason='no Chromium-based browser installed')
slow = pytest.mark.slow


def test_browser_from_environment(monkeypatch):
    monkeypatch.setenv('NOTECHARTS_BROWSER', '/opt/custom/chrome')
    assert _browser.find_browser() == '/opt/custom/chrome'


def test_missing_browser_explains_how_to_install(monkeypatch, tmp_path):
    monkeypatch.delenv('NOTECHARTS_BROWSER', raising=False)
    monkeypatch.setattr(_browser, 'cache_dir', lambda: tmp_path)
    monkeypatch.setattr(_browser.shutil, 'which', lambda name: None)
    monkeypatch.setattr(_browser, '_install_locations', lambda: [])
    for platform, install in [('win32', 'install_browser()'), ('darwin', 'install_browser()'),
                              ('linux', 'install_browser(with_deps=True)')]:
        monkeypatch.setattr(_browser.sys, 'platform', platform)
        with pytest.raises(RuntimeError) as error:
            _browser.find_browser()
        message = str(error.value)
        assert f'`notecharts.{install}`' in message and 'NOTECHARTS_BROWSER' in message
        assert 'apt-get' not in message and 'Tried' not in message  # the command is install_browser()'s


def test_browsers_that_do_not_render_are_skipped(monkeypatch, tmp_path):
    monkeypatch.delenv('NOTECHARTS_BROWSER', raising=False)
    monkeypatch.setattr(_browser, 'cache_dir', lambda: tmp_path)
    found = {'google-chrome': '/stub/chrome', 'chromium': '/real/chromium'}
    monkeypatch.setattr(_browser.shutil, 'which', found.get)
    monkeypatch.setattr(_browser, '_install_locations', lambda: [])

    class Browser:
        def __init__(self, path):
            if path == '/stub/chrome':  # a launcher stub exits at once and prints nothing
                raise RuntimeError(f'{path} did not start headless.')

        def load(self, url):
            return '<html><body><p>ok</p></body></html>'

        def close(self):
            pass

    monkeypatch.setattr(_browser, 'Browser', Browser)
    _browser._problem.cache_clear()
    assert _browser.find_browser() == '/real/chromium'
    monkeypatch.setattr(_browser.shutil, 'which', {'google-chrome': '/stub/chrome'}.get)
    with pytest.raises(RuntimeError, match='\n\nTried:\n/stub/chrome did not start headless'):  # says why
        _browser.find_browser()


def fake_shell_download(monkeypatch, tmp_path, version):
    """Point install_browser at a fake index and a zip holding a stand-in executable."""
    platform = _browser._shell_platform()
    folder = f'chrome-headless-shell-{platform}'
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w') as zf:
        info = zipfile.ZipInfo(f'{folder}/{Path(_browser._shell_location(version)).name}')
        info.external_attr = 0o100755 << 16
        zf.writestr(info, 'stand-in')
    index = {'channels': {'Stable': {'version': version, 'downloads': {'chrome-headless-shell': [
        {'platform': platform, 'url': f'https://example.test/{version}/{folder}.zip'}]}}}}
    fetched = []

    def fetch(url):
        fetched.append(url)
        return archive.getvalue() if url.endswith('.zip') else json.dumps(index).encode()

    monkeypatch.setattr(_browser, 'cache_dir', lambda: tmp_path)
    monkeypatch.setattr(_browser, '_fetch', fetch)
    monkeypatch.setattr(_browser, '_problem', functools.cache(lambda path: None))
    return fetched


def test_install_browser_unpacks_the_headless_shell_into_the_cache(monkeypatch, tmp_path):
    fetch = fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    path = Path(_browser.install_browser())
    assert path == Path(_browser._shell_location('1.0.0.1')) and path.is_relative_to(tmp_path)
    assert path.read_text() == 'stand-in'
    if sys.platform != 'win32':
        assert os.access(path, os.X_OK)
    assert not list(tmp_path.glob('*.part'))
    fetch.clear()
    assert _browser.install_browser() == str(path)
    assert not any(url.endswith('.zip') for url in fetch)  # already the latest: nothing downloaded


def test_install_browser_replaces_older_versions(monkeypatch, tmp_path):
    fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    old = Path(_browser.install_browser())
    fake_shell_download(monkeypatch, tmp_path, '2.0.0.1')
    new = Path(_browser.install_browser())
    assert new.exists() and not old.exists()


def test_install_browser_explains_a_shell_that_does_not_start(monkeypatch, tmp_path):
    fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    monkeypatch.setattr(_browser, '_problem', functools.cache(lambda path: f'{path} failed: GPU process crashed'))
    monkeypatch.setattr(_browser, '_missing_packages', lambda: [])
    with pytest.raises(RuntimeError, match='GPU process crashed'):  # the browser's own reason
        _browser.install_browser()
    monkeypatch.setattr(_browser, '_missing_packages', lambda: ['libgbm1'])
    monkeypatch.setattr(_browser, 'is_root', lambda: False)  # sudo can't ask for a password in a notebook
    with pytest.raises(RuntimeError, match=r'with_deps=True\)`, or install them yourself \(run it in a '
                       r'terminal\)[\s\S]*\n    sudo apt-get update && sudo apt-get install -y libgbm1$'):
        _browser.install_browser()
    monkeypatch.setattr(_browser, 'is_root', lambda: True)  # Colab
    with pytest.raises(RuntimeError, match=r'\(in a notebook cell, start it with !\)[\s\S]*'
                                           r'\n    apt-get update && apt-get install -y libgbm1$'):
        _browser.install_browser()


def test_with_deps_installs_the_missing_packages_first(monkeypatch, tmp_path):
    fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    ran = []

    def run(command, **kwargs):
        ran.append(command)
        return subprocess.CompletedProcess(command, 0, '', '')

    monkeypatch.setattr(_browser.subprocess, 'run', run)
    monkeypatch.setattr(_browser.shutil, 'which', lambda name: f'/usr/bin/{name}')
    monkeypatch.setattr(_browser, '_missing_packages', lambda: ['libatk1.0-0', 'libxcomposite1'])
    monkeypatch.setattr(_browser, 'is_root', lambda: True)  # Colab, Docker
    _browser.install_browser(with_deps=True)
    assert ran == [['apt-get', 'update'], ['apt-get', 'install', '-y', 'libatk1.0-0', 'libxcomposite1']]

    ran.clear()
    monkeypatch.setattr(_browser, 'is_root', lambda: False)  # never waits for a password nobody can type
    _browser.install_browser(with_deps=True)
    assert ran == [['sudo', '-n', 'apt-get', 'update'],
                   ['sudo', '-n', 'apt-get', 'install', '-y', 'libatk1.0-0', 'libxcomposite1']]

    ran.clear()
    monkeypatch.setattr(_browser, '_missing_packages', lambda: [])
    _browser.install_browser(with_deps=True)
    _browser.install_browser()
    assert ran == []  # nothing missing, or not asked: nothing installed


def test_with_deps_explains_a_failed_install(monkeypatch, tmp_path):
    fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    monkeypatch.setattr(_browser, '_missing_packages', lambda: ['libgbm1'])
    monkeypatch.setattr(_browser, 'is_root', lambda: False)
    monkeypatch.setattr(_browser.shutil, 'which', lambda name: f'/usr/bin/{name}')
    monkeypatch.setattr(_browser.subprocess, 'run', lambda command, **kwargs: subprocess.CompletedProcess(
        command, 1, '', 'sudo: a password is required\n'))
    with pytest.raises(RuntimeError, match=r'^sudo -n apt-get update failed:\n  sudo: a password is required\n\n'
                                           r'Or install them yourself \(run it in a terminal\)[\s\S]*'
                                           r'\n    sudo apt-get update && sudo apt-get install -y libgbm1$'):
        _browser.install_browser(with_deps=True)
    monkeypatch.setattr(_browser.shutil, 'which', lambda name: None)  # not Debian or Ubuntu
    with pytest.raises(RuntimeError, match='lacks. Install .* libgbm1'):
        _browser.install_browser(with_deps=True)


def test_missing_packages_are_named_for_this_release(monkeypatch):
    libraries = list(_browser._SHELL_LIBRARIES)
    lacking = [library for library in libraries if _browser._SHELL_LIBRARIES[library] in ('libatk1.0-0', 'libnss3')]
    cache = ''.join(f'\t{library} (libc6,x86-64) => /lib/x86_64-linux-gnu/{library}\n'
                    for library in libraries if library not in lacking)
    outputs = {'/sbin/ldconfig': f'{len(libraries)} libs found in cache\n{cache}',
               'apt-cache': 'libnss3\nlibatk1.0-0\nlibatk1.0-0t64\n'}  # Ubuntu 24.04 renamed atk, not nss
    monkeypatch.setattr(_browser.sys, 'platform', 'linux')
    monkeypatch.setattr(_browser, '_run', lambda command, *args: outputs[command])
    assert sorted(_browser._missing_packages()) == ['libatk1.0-0t64', 'libnss3']
    outputs['apt-cache'] = ''  # not Debian: the plain names
    assert sorted(_browser._missing_packages()) == ['libatk1.0-0', 'libnss3']
    outputs['/sbin/ldconfig'] = ''  # no ldconfig: nothing can be said
    assert _browser._missing_packages() == []


def test_the_installed_shell_comes_before_other_browsers(monkeypatch, tmp_path):
    monkeypatch.delenv('NOTECHARTS_BROWSER', raising=False)
    fake_shell_download(monkeypatch, tmp_path, '1.0.0.1')
    installed = _browser.install_browser()
    monkeypatch.setattr(_browser.shutil, 'which', {'google-chrome': '/usr/bin/google-chrome'}.get)
    monkeypatch.setattr(_browser, '_install_locations', lambda: [])
    assert _browser.find_browser() == installed


def test_a_program_that_exits_at_once_is_not_a_browser():
    with pytest.raises(RuntimeError, match='did not start headless') as error:
        _cdp.Browser(sys.executable)  # rejects the headless flags and exits, like a launcher stub
    assert '--headless' in str(error.value)  # what the program printed explains why


@needs_browser
@slow
def test_exports_reuse_one_browser_until_it_has_been_idle(monkeypatch):
    monkeypatch.setattr(_cdp, '_IDLE_SECONDS', 0.5)
    Chart(OPTIONS).to_image()
    first = _cdp._shared
    Chart(OPTIONS).to_image()
    assert _cdp._shared is first and first.process.poll() is None
    _cdp._idle.join(timeout=10)
    assert _cdp._shared is None and first.process.poll() is not None


@needs_browser
@slow
def test_exports_skip_websocket_clients_utf8_check(monkeypatch):
    import websocket._abnf
    _cdp.close_shared()  # the setting is fixed when the browser's socket opens

    def slow(data):
        raise AssertionError('validated UTF-8 in Python, byte by byte')

    monkeypatch.setattr(websocket._abnf, 'validate_utf8', slow)
    assert Chart(OPTIONS).to_image().startswith(b'\x89PNG')


@needs_browser
@slow
def test_a_dead_browser_is_replaced(monkeypatch):
    Chart(OPTIONS).to_image()
    _cdp._shared.process.kill()
    _cdp._shared.process.wait()
    assert Chart(OPTIONS).to_image().startswith(b'\x89PNG')


def test_notebooks_load_libraries_from_cdn_and_exports_from_disk():
    chart = Chart(OPTIONS)
    assert LIBRARIES['echarts'] in chart.to_html()
    exported = chart._html(export='png')
    assert 'cdn.jsdelivr' not in exported and 'file://' in exported


def test_offline_charts_embed_the_libraries_and_fonts(monkeypatch, run_js):
    monkeypatch.setenv('NOTECHARTS_OFFLINE', '1')
    html = Chart(OPTIONS, theme='ink').to_html()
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
    Chart(OPTIONS, theme='ink').save(path)
    page = path.read_text(encoding='utf-8')
    assert page.startswith('<!DOCTYPE html>') and 'https://' not in page
    dom = _export._with_browser(lambda browser: browser.load(page))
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
    exported = Chart(OPTIONS, theme='ink')._html(export='png')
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


def test_an_svg_embeds_the_faces_its_text_uses(monkeypatch, tmp_path):
    def face(weight, latin, file):
        return (b"@font-face { font-family: 'Inter'; font-weight: %d; src: url(https://fonts.gstatic.com/%b); "
                b"unicode-range: %b; }" % (weight, file, b'U+0000-00FF' if latin else b'U+0400-045F, U+0490-0491'))

    css = face(400, True, b'regular') + face(400, False, b'cyrillic') + face(700, True, b'bold') + face(800, True, b'heavy')
    monkeypatch.setattr(_assets, 'cache_dir', lambda: tmp_path)
    monkeypatch.setattr(_assets, '_fetch', lambda url: css if 'googleapis' in url else url.rsplit('/', 1)[1].encode())
    text = '<text style="font-family:Inter, sans-serif;font-weight:{};">{}</text>'.format
    svg = ('<svg width="9" height="9">' + text(400, 'Mon &amp; Tue') + text('bold', 'A') + text(600, 'b')
           + text(400, '') + '<text style="font-family:Georgia;">Д</text></svg>').encode()
    embedded = _assets.embed_fonts(svg, ['Inter'])
    assert embedded.startswith(b'<svg width="9" height="9"><style>@font-face') and embedded.endswith(svg[26:])
    # 600 is drawn in the nearest weight, 700; no text is Cyrillic in Inter, and none is 800
    assert re.findall(rb'base64,(\w+)', embedded) == [b'cmVndWxhcg', b'Ym9sZA']
    assert _assets.embed_fonts(svg, ['Lato']) == svg


@needs_browser
def test_an_exported_svg_carries_its_fonts():
    svg = Chart({'title': {'text': 'Hamburgefonstiv', 'textStyle': {'fontFamily': 'Lobster'}}}, width=400,
                height=100).to_image('svg')
    assert b"font-family: 'Lobster';" in svg and b'url(data:font/woff2;base64,' in svg


def texts(chart) -> list[str]:
    """The lines of text an SVG of *chart* shows."""
    return [html.unescape(text).strip() for text in re.findall(r'<text[^>]*>([^<]*)</text>', chart.to_image('svg').decode())]


def luminance(rgb: str) -> float:
    return sum(w * (v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4)
               for w, v in zip((0.2126, 0.7152, 0.0722), map(int, re.findall(r'\d+', rgb))))


@needs_browser
@pytest.mark.parametrize('look', get_args(ThemeName))
def test_every_cell_s_label_stands_out_from_its_colour(look):
    steps = range(100, 140)
    svg = heatmap(x=[*steps], y=['a'] * 40, value=[*steps], theme=look, width=1600).to_image('svg').decode()
    cells = [cell for cell in re.findall(r'<path[^>]*fill="(rgb\([^"]+\))"', svg) if cell != 'rgb(0,0,0)'][:40]
    labels = re.findall(r'<text[^>]*fill="#(000|fff)"[^>]*>1\d\d</text>', svg)
    assert len(cells) == len(labels) == 40
    for cell, label in zip(cells, labels):
        contrast = 1.05 / (luminance(cell) + 0.05) if label == 'fff' else (luminance(cell) + 0.05) / 0.05
        assert contrast >= 4.5, (cell, label)


@needs_browser
def test_a_label_colour_the_options_give_stays():
    chart = heatmap([[1, 2], [3, 4]]).with_options({'series': {'label': {'color': '#ff0000'}}})
    assert chart.to_image('svg').count(b'fill="#ff0000"') == 4


@needs_browser
def test_a_chart_describes_itself_to_screen_readers():
    def described(chart) -> str:
        dom = _export._with_browser(lambda browser: browser.load(_page(chart._html(export='png'))))
        return re.search(r'<div id="notecharts-[^>]*>', dom)[0]

    def says(chart) -> str:
        return html.unescape(re.search('aria-label="([^"]*)"', described(chart))[1])

    chart = bar({'day': ['Mon', 'Tue'], 'sales': [120, None]}, 'day', 'sales', title='Net {b|revenue}')
    assert 'role="img"' in described(chart) and says(chart) == 'Net revenue. Bar chart. sales: Mon 120, Tue no value'
    assert says(chart.with_options({'aria': {'label': {'description': 'Mine'}}})) == 'Mine'
    assert 'aria-label' not in described(chart.with_options({'aria': {'enabled': False}}))
    days = pd.DataFrame({'date': pd.date_range('2024-01-01', periods=30), 'high': range(30)})
    assert says(line(days, 'date', 'high')) == 'Line chart. high: 30 values, date 2024-01-01 to 2024-01-30, high 0 to 29'
    assert says(line(days[:2], 'date', 'high')) == 'Line chart. high: 2024-01-01 0, 2024-01-02 1'
    stacked = {'q': ['Q1', 'Q1'], 'v': [1, 2.5], 'r': ['North', 'South']}
    assert says(bar(stacked, 'q', 'v', group='r', stack=True)) == 'Bar chart. North: Q1 1. South: Q1 2.5'
    assert says(bar(stacked, 'q', 'v', facet='r')) == 'Bar chart. North, v: Q1 1. South, v: Q1 2.5'
    assert says(heatmap([[1, None]])) == 'Heat map. 0 0 1, 1 0 no value'
    assert says(bar(x=[], y=[])) == 'Bar chart. value: no values'


@needs_browser
def test_a_pie_s_tooltip_and_labels_read_its_amounts():
    # {c} was "[object Object]": a whole row, when the slices came from a dataset.
    chart = pie({'a': 2, 'b': 1}, options={'series': {'label': {'formatter': '{b} is {c}'}}})
    assert {'a is 2', 'b is 1'} <= set(texts(chart))
    with_tooltip = """(() => {
        const element = document.querySelector('[id^=notecharts-]'), chart = echarts.getInstanceByDom(element);
        chart.dispatchAction({ type: 'showTip', seriesIndex: 0, dataIndex: 0 });
        __notechartsFrame(500);
        return element.innerText;
    })()"""

    def tooltip(browser) -> str:
        with browser.tab(_page(chart._html(export='video'))) as session:
            return browser.evaluate(session, with_tooltip)
    assert _export._with_browser(tooltip) == 'a: 2 (66.7%)'


@needs_browser
@pytest.mark.parametrize('width', [700, 375, 320])
def test_every_slice_of_a_pie_is_named_beside_it(width):
    # Without a legend, a label ECharts cuts or hides leaves its slice nameless.
    def named(sizes, **style) -> str:
        return ' '.join(texts(pie(sizes, width=width, height=400, **style)))

    assert named({'Yes': 5, 'No': 0, 'Later': 3}) == 'Yes 62.5% No 0% Later 37.5%'
    fuels = {'Fossil Fuels': 52, 'Renewables': 39, 'Nuclear Energy': 9}
    assert named(fuels) == 'Fossil Fuels 52% Renewables 39% Nuclear Energy 9%'
    assert named(fuels, options={'series': {'radius': ['45%', '70%']}}) == named(fuels)
    # Kerning made "Waste 1%" wrap where it fitted, and hid its neighbours.
    small = {'Coal': 60, 'Gas': 25, 'Wind': 5, 'Solar': 3, 'Hydro': 2, 'Biomass': 2, 'Oil': 1, 'Waste': 1, 'Tidal': 1}
    assert named(small) == ' '.join(f'{name} {share}%' for name, share in small.items())


TEAMS = ['Customer success', 'Engineering', 'Marketing', 'Operations', 'Sales', 'Human resources', 'Finance', 'Legal']


@needs_browser
def test_every_category_keeps_its_name_while_there_is_room():
    chart = bar(x=TEAMS, y=range(8))
    assert {'Customer', 'success', *TEAMS[1:5], 'Human', 'resources', *TEAMS[6:]} <= set(texts(chart))  # on two lines
    assert set(TEAMS) <= set(texts(chart.with_options(width=375)))  # slanted
    assert set(TEAMS) <= set(texts(chart.with_options(width=1100)))  # on one
    own = chart.with_options({'xAxis': {'axisLabel': {'interval': 6}}})
    assert set(TEAMS) & set(texts(own)) == {'Customer success', 'Legal'}
    assert len(texts(bar(x=[f'Item {i}' for i in range(60)], y=range(60)))) < 30


@needs_browser
def test_numbers_along_the_bottom_never_touch_and_stay_evenly_spaced():
    # On a phone, 0 5,000 10,000 ... 30,000 ran together under horizontal bars.
    chart = bar(x=['Nuclear Energy', 'Fossil Fuels'], y=[5214, 29329], horizontal=True, height=200)
    def numbers(chart, width, options=None):
        return [int(t.replace(',', '')) for t in texts(chart.with_options(options, width=width)) if t[:1].isdigit()]
    every = list(range(0, 30001, 5000))
    assert numbers(chart, 700) == every
    assert numbers(chart, 375) == numbers(chart, 320) == [0, 10000, 20000, 30000]
    assert numbers(chart, 375, {'xAxis': {'inverse': True}}) == [0, 10000, 20000, 30000]
    assert numbers(chart, 375, {'xAxis': {'interval': 5000}})[:6] == every[:6]  # the options' own ticks stay
    panels = scatter({'x': [0, 590000] * 2, 'y': [1, 2] * 2, 'k': ['A', 'A', 'B', 'B']}, 'x', 'y', facet='k', height=200)
    assert [t for t in texts(panels.with_options(width=375)) if t == '0' or ',' in t] == ['0', '400,000'] * 2


@needs_browser
def test_a_long_title_wraps_and_the_plot_moves_down():
    title = 'Net revenue per active customer by product line, all regions, 2019 to 2025'

    def lines_and_plot(chart) -> tuple[list[str], float]:
        """The title's lines, and how far down the y axis' top label is."""
        svg = chart.to_image('svg').decode()
        placed = re.findall(r'<text[^>]*?(?: y="([\d.]+)")?[^>]*transform="translate\([\d.]+ ([\d.]+)\)"[^>]*>([^<]*)</text>', svg)
        return [text for _, _, text in placed if len(text) > 2 and text in title], min(float(y) for _, y, text in placed if text == '3')

    chart = bar(x=['a', 'b'], y=[1, 3], title='Net')
    _, top = lines_and_plot(chart)
    for look in ('light', 'studio', 'echarts'):
        lines, _ = lines_and_plot(bar(x=['a', 'b'], y=[1, 3], title=title, theme=look))
        assert len(lines) == 2 and ' '.join(lines) == title
    long = chart.with_options({'title': {'text': title}})
    assert lines_and_plot(long)[1] - top > 15
    assert lines_and_plot(long.with_options(width=375))[1] - top > 35
    own = long.with_options({'grid': {'top': 100}, 'title': {'left': 0}})
    assert lines_and_plot(own)[0] == [title]  # placed by its options, so left as given


def test_offline_exports_still_use_installed_fonts(monkeypatch, tmp_path, run_js):
    monkeypatch.setattr(_assets, 'cache_dir', lambda: tmp_path)
    monkeypatch.setattr(chart_module, 'library_urls', lambda names, source: {})  # stubbed in Node

    def offline(url):
        raise urllib.error.URLError('offline')

    monkeypatch.setattr(_assets, '_fetch', offline)
    received = run_js(Chart(OPTIONS, theme='ink'), export='png')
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
@pytest.mark.parametrize('fmt, magic', [('png', b'\x89PNG'), ('jpeg', b'\xff\xd8\xff'), ('svg', b'<svg'), ('pdf', b'%PDF-')])
def test_every_format_exports_and_displays(fmt, magic):
    image = Chart(OPTIONS, width=400, height=300).to_image(fmt)
    assert image.startswith(magic)
    shown = {'png': image._repr_png_, 'jpeg': image._repr_jpeg_, 'svg': image._repr_svg_, 'pdf': image._repr_pdf_}[fmt]()
    assert shown is not None
    assert re.fullmatch(rf'<Image {fmt}, \d+ KB>', repr(image))  # not every byte, in a notebook that can't show it


@needs_browser
def test_a_pdf_is_one_vector_page_of_the_chart_s_size(tmp_path):
    long = 'Net revenue per active customer by product line, all regions, 2019 to 2025'
    bar(x=['a', 'b'], y=[1, 3], title=long, theme='dark', width=481, height=333).save(tmp_path / 'chart.pdf')
    pdf = (tmp_path / 'chart.pdf').read_bytes()
    boxes = re.findall(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', pdf)
    assert len(boxes) == 1 and re.findall(rb'/Count (\d+)', pdf) == [b'1']
    for points, pixels in zip(map(float, boxes[0]), (481, 333)):
        assert abs(points * 96 / 72 - pixels) < 1.5  # Chrome rounds pages up
    assert b'/Type /Font' in pdf and b'/ToUnicode' in pdf and b'/Subtype /Image' not in pdf


@slow
@needs_browser
def test_a_3d_chart_goes_into_a_pdf_as_a_sharp_image():
    pdf = scatter(x=[1, 2], y=[3, 4], z=[5, 6], width=300, height=200).to_image('pdf')
    image = re.search(rb'<<[^>]*/Subtype /Image[^>]*>>', pdf)[0]
    assert b'/Width 1200' in image and b'/Height 800' in image


DOT = re.compile(r'<path d="M1 0A1 1[^>]*transform="matrix\(([^)]*)\)"')


def dots(svg: str) -> list[str]:
    """Each dot's size and position."""
    return DOT.findall(svg)


def draw_isolated(data, **kwargs) -> tuple[list[str], list[str]]:
    """A line's dots, and those it has with a dot at every point."""
    size = {'width': 500, 'height': 300}
    every = {'series': {**kwargs.pop('series', {}), 'showSymbol': True}}
    options = {'series': {k: v for k, v in every['series'].items() if k != 'showSymbol'}}
    return tuple(dots(line(data, options=o, **size, **kwargs).to_image('svg').decode()) for o in (options, every))


@needs_browser
@pytest.mark.parametrize('y, isolated', [
    ([4, None, 1, 2, None, 3], [0, 3]),
    *(pytest.param(y, isolated, marks=slow) for y, isolated in [
        ([5], [0]), ([1, None, 3], [0, 1]), ([None, 4, None, 1, 2], [0]), ([1, 2, 3], []), ([None, 1, 2, None, 3, 4], [])]),
])
def test_points_without_a_neighbour_keep_their_dot(y, isolated):
    shown, every = draw_isolated(y)
    assert shown == [every[i] for i in isolated]  # counted among the points that have a value


@needs_browser
@slow
def test_isolated_dots_follow_the_options_the_groups_and_the_stack():
    shown, every = draw_isolated([1, None, 3, 4], series={'symbolSize': 20})
    assert shown == every[:1] and shown[0].startswith('10,0,0,10,')
    shown, every = draw_isolated([1, None, 3, 4], series={'connectNulls': True})
    assert shown == [] and len(every) == 3  # bridged, so every point is on the line
    long = {'t': pd.date_range('2025', periods=3).tolist() * 2, 'v': [1, 2, 3, 4, None, 6], 'run': list('aaabbb')}
    shown, every = draw_isolated(long, x='t', y='v', group='run')
    assert shown == every[3:]
    shown, every = draw_isolated({'a': [1, 2, 3], 'b': [1, None, 3]}, y=['a', 'b'], series={'stack': 'total', 'areaStyle': {}})
    assert shown == every[3:]  # at the top of the stack, where the line would be


@needs_browser
@slow
def test_hovering_a_line_with_isolated_points_keeps_its_dots(tmp_path):
    path = tmp_path / 'chart.html'
    line([1, 2, 3, None, 5], width=500, height=300, options={'animation': False}).with_options(renderer='svg').save(path)
    page = path.read_text(encoding='utf-8').replace('</body>', '''<script>
    (function wait() {
        const chart = window.echarts && echarts.getInstanceByDom(document.querySelector('div'));
        if (!chart || !chart.getOption()) return setTimeout(wait, 10);
        const count = () => { chart.getZr().flush();
                              return document.querySelectorAll('svg path[d^="M1 0A1 1"]').length; };
        const counts = [count()];
        for (const type of ['highlight', 'downplay']) {
            chart.dispatchAction({ type, seriesIndex: 0, dataIndex: 1 });
            counts.push(count());
        }
        document.body.append(Object.assign(document.createElement('pre'), { id: 'counts', textContent: counts }));
    })();
    </script></body>''')
    dom = _export._with_browser(lambda browser: browser.load(page))
    assert '<pre id="counts">1,1,1</pre>' in dom


@needs_browser
def test_jpg_is_jpeg(tmp_path):
    chart = Chart(OPTIONS, width=300, height=200)
    chart.save(tmp_path / 'chart.JPG')
    chart.save(tmp_path / 'chart', format='jpg')
    image = chart.to_image('jpg')
    assert image.format == 'jpeg' and image._repr_jpeg_()
    assert (tmp_path / 'chart.JPG').read_bytes() == (tmp_path / 'chart').read_bytes() == image == chart.to_image('jpeg')


def test_a_path_without_a_suffix_asks_for_the_format(tmp_path):
    with pytest.raises(ValueError, match="Can't tell the format from .*chart'.* pass format="):
        Chart(OPTIONS).save(tmp_path / 'chart')


@needs_browser
@pytest.mark.parametrize('ratio, size', [(None, (800, 600)), (1, (400, 300)), (3, (1200, 900))])
def test_saved_png_is_scaled_by_pixel_ratio(tmp_path, ratio, size):
    path = tmp_path / 'chart.png'
    Chart(OPTIONS, width=400, height=300, pixel_ratio=ratio).save(path)
    assert struct.unpack('>II', path.read_bytes()[16:24]) == size  # IHDR width, height


@needs_browser
def test_browser_errors_reach_python():
    broken = {'series': JS('(function () { throw new Error("boom"); })()')}
    with pytest.raises(RuntimeError, match='failed to render: boom'):
        Chart(broken).to_image()


@needs_browser
def test_3d_charts_export_after_echarts_gl_has_drawn():
    pil = pytest.importorskip('PIL.Image')
    chart = scatter(x=[0, 1, 2], y=[0, 2, 1], z=[1, 0, 2], width=400, height=400, theme='echarts')
    image = pil.open(io.BytesIO(chart.to_image())).convert('L')
    assert image.crop((0, 0, 400, 40)).getextrema()[0] > 240  # a blank band above the box, not a close-up


def test_images_are_captured_after_the_frames_echarts_gl_asks_for(run_js):
    # Waiting for time instead of frames left one 3D export in ten with its points piled on one spot.
    assert run_js(Chart(OPTIONS), export='png')['frames'] == 3


# ── Video ────────────────────────────────────────────────────────────────

def has_ffmpeg() -> bool:
    try:
        return bool(_video.find_ffmpeg('mp4'))
    except RuntimeError:
        return False


needs_ffmpeg = pytest.mark.skipif(not has_ffmpeg(), reason='no ffmpeg with libx264')
RACE = {
    'baseOption': {
        'timeline': {'axisType': 'category', 'autoPlay': True, 'playInterval': 500, 'data': ['2020', '2021', '2022']},
        'xAxis': {'type': 'value'}, 'yAxis': {'type': 'category', 'data': list('ABCD')},
        'series': [{'type': 'bar', 'realtimeSort': True}],
        'animationDurationUpdate': 500,  # the whole playInterval, as bar races do: a looping timeline restarts first
    },
    'options': [{'series': [{'data': data}]} for data in ([5, 20, 36, 10], [40, 8, 30, 12], [10, 50, 20, 45])],
}


def gif_frames(video: bytes) -> list[bytes]:
    pil = pytest.importorskip('PIL.Image')
    image = pil.open(io.BytesIO(video))
    frames = []
    for i in range(image.n_frames):
        image.seek(i)
        frames.append(image.convert('RGB').tobytes())
    return frames


def test_the_first_ffmpeg_with_the_encoder_is_used(monkeypatch):
    monkeypatch.setattr(_video.shutil, 'which', lambda name: 'path-ffmpeg')
    monkeypatch.setattr(_video, '_bundled_ffmpeg', lambda: 'bundled-ffmpeg')
    encoders = {'path-ffmpeg': {'gif'}, 'bundled-ffmpeg': {'gif', 'libx264'}}
    monkeypatch.setattr(_video, '_encoders', encoders.get)
    assert _video.find_ffmpeg('gif') == 'path-ffmpeg'
    assert _video.find_ffmpeg('mp4') == 'bundled-ffmpeg'
    with pytest.raises(RuntimeError, match=r'notecharts\[video\].*\n  path-ffmpeg has no libwebp_anim encoder'
                                           r'\n  bundled-ffmpeg has no libwebp_anim encoder'):
        _video.find_ffmpeg('webp')


def test_missing_ffmpeg_names_the_extra(monkeypatch):
    monkeypatch.setattr(_video.shutil, 'which', lambda name: None)
    monkeypatch.setitem(sys.modules, 'imageio_ffmpeg', None)
    with pytest.raises(RuntimeError, match=r'needs ffmpeg with the libx264 encoder: pip install "notecharts\[video\]"'):
        Chart(OPTIONS).to_video('mp4')


@needs_browser
@needs_ffmpeg
@pytest.mark.parametrize('fmt', ['gif', pytest.param('mp4', marks=slow), pytest.param('webp', marks=slow)])
def test_every_video_format_exports_and_plays(fmt):
    video = Chart(OPTIONS, width=300, height=200).to_video(fmt, duration=0.4)
    assert {'gif': video[:6] == b'GIF89a', 'mp4': video[4:8] == b'ftyp', 'webp': video[8:12] == b'WEBP'}[fmt]
    assert ('<video ' if fmt == 'mp4' else '<img ') in video._repr_html_()


@needs_browser
@needs_ffmpeg
@slow
def test_videos_play_the_entry_animation_then_hold_its_end():
    frames = gif_frames(Chart(OPTIONS, width=300, height=200, pixel_ratio=2).to_video('gif'))
    assert frames[0] != frames[-1]  # the bars grew
    assert len(set(frames[-25:])) == 1  # a second of the finished chart
    assert len(frames) < 60  # stopped once the 0.7 s animation had finished
    assert len(frames[0]) == 600 * 400 * 3  # scaled by pixel_ratio


@needs_browser
@needs_ffmpeg
@slow
def test_videos_are_the_same_every_time():
    chart = Chart(RACE, width=300, height=200)
    assert chart.to_video('gif') == chart.to_video('gif')


@needs_browser
@needs_ffmpeg
@slow
def test_a_timeline_plays_once():
    frames = gif_frames(Chart(RACE, width=300, height=200).to_video('gif'))
    assert 1.5 * 25 < len(frames) < 4 * 25  # two changes, the last animations and a second, not a second pass


@needs_browser
@needs_ffmpeg
@slow
def test_duration_sets_the_length():
    assert len(gif_frames(Chart(OPTIONS, width=300, height=200).to_video('gif', fps=10, duration=2))) == 20
    assert len(gif_frames(Chart(OPTIONS, width=300, height=200).to_video('gif', fps=10, duration=0.01))) == 1


@needs_browser
@needs_ffmpeg
@slow
def test_endless_motion_needs_a_duration(monkeypatch):
    monkeypatch.setattr(_export, '_LONGEST_SECONDS', 1)
    ripple = {'xAxis': {}, 'yAxis': {}, 'series': [{'type': 'effectScatter', 'data': [[1, 2], [3, 4]]}]}
    with pytest.raises(RuntimeError, match='still animating after 1 s.*pass duration='):
        Chart(ripple, width=300, height=200).to_video('gif')


@needs_browser
@needs_ffmpeg
@slow
def test_transparent_backgrounds_become_white():
    frames = gif_frames(Chart(OPTIONS, width=300, height=200, theme={}).to_video('gif', duration=0.2))
    assert frames[0][:3] == b'\xff\xff\xff'


@needs_browser
@needs_ffmpeg
@slow
def test_video_errors_reach_python():
    broken = {'series': JS('(function () { throw new Error("boom"); })()')}
    with pytest.raises(RuntimeError, match='failed to render: boom'):
        Chart(broken).to_video()


@needs_browser
@needs_ffmpeg
@slow
def test_save_picks_a_video_by_its_suffix(tmp_path):
    Chart(OPTIONS, width=300, height=200).save(tmp_path / 'chart.mp4', duration=0.4)
    assert (tmp_path / 'chart.mp4').read_bytes()[4:8] == b'ftyp'
    with pytest.raises(ValueError, match='Supported: html, png, jpeg, jpg, svg, pdf, gif, mp4, webp'):
        Chart(OPTIONS).save(tmp_path / 'chart.avi')


@needs_browser
def test_wrapped_lines_never_overlap_where_no_font_has_chinese():
    # ECharts takes a line's height from the width of a Chinese character, 3/4 of the font size without one.
    no_chinese = """<script>{ const own = CanvasRenderingContext2D.prototype.measureText;
        CanvasRenderingContext2D.prototype.measureText = function (text) {
            const size = own.call(this, text);
            return text === '\u56fd' ? { width: size.width * 0.75 } : size; }; }</script>"""
    names = ['Customer success', 'Human resources', 'Legal']
    for chart, first, second, size in [
        (bar(x=names, y=[3, 2, 1], width=375, title='A title that wraps ' * 4), 'Customer', 'success', 12),
        (bar(x=names, y=[3, 2, 1], width=375, title='Revenue per customer, by product line and region'), 'Revenue', 'region', 20),
        (pie(dict(zip(names, [3, 2, 1])), width=300), 'Customer', 'success', 12),
    ]:
        config, payload, parts = chart._bundle('svg')
        svg = _export.render_image(_page(no_chinese + _html.fragment(config, payload, parts, chart.width, chart.height))).decode()
        # A line is as far down as its y and its translate together
        lines = {text: sum(map(float, re.findall(r'(?<= y=")[-\d.]+|(?<= )[-\d.]+(?=\)")', tag)))
                 for tag, text in re.findall(r'<text([^>]*)>([^<]*)</text>', svg)}
        rows = [next(y for text, y in lines.items() if word in text) for word in (first, second)]
        assert rows[1] - rows[0] >= size, lines


@needs_browser
@pytest.mark.parametrize('chart', [
    bar(x=['Customer success', 'Engineering', 'Legal'], y=[40000, 20000, 10000], title='A title that wraps ' * 4, width=375),
    bar(x=['a', 'b'], y=[40000, 20000], horizontal=True, width=300), heatmap([[1, 2, 3], [4, 5, 6]], theme='ink'),
    pie({'Customer success': 3, 'Engineering': 1}, width=300),
    Chart({'geo': {'map': {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'name': 'A'},
        'geometry': {'type': 'Polygon', 'coordinates': [[[0, 0], [2, 0], [1, 2], [0, 0]]]}}]}}}, width=300)],
    ids=['bar', 'horizontal', 'heatmap', 'pie', 'map'])
def test_a_chart_draws_the_same_with_only_the_parts_it_needs(chart):
    config, payload, parts = chart._bundle('png')
    trimmed, whole = (_export.render_image(_page(_html.fragment(config, payload, kept, chart.width, chart.height)))
                      for kept in (parts, parts | _html.DRAWING))
    assert trimmed == whole


@needs_browser
@slow
def test_the_bundled_ffmpeg_encodes(monkeypatch):
    pytest.importorskip('imageio_ffmpeg')
    monkeypatch.setattr(_video.shutil, 'which', lambda name: None)
    assert Chart(OPTIONS, width=300, height=200).to_video('mp4', duration=0.4)[4:8] == b'ftyp'


@needs_browser
@needs_ffmpeg
@slow
def test_videos_default_to_one_pixel_per_css_pixel():
    assert len(gif_frames(Chart(OPTIONS, width=300, height=200).to_video('gif', duration=0.2))[0]) == 300 * 200 * 3


@needs_browser
def test_from_js_runs_an_example_and_writes_its_options_as_python():
    from notecharts import from_js
    code = from_js('''
    option = {xAxis: {type: 'category', data: ['a', 'b']}, yAxis: {axisLabel: {formatter: function (v) { return v + ' kg'; }}},
              series: [{type: 'bar', data: [1, 2], itemStyle: {color: new echarts.graphic.LinearGradient(0, 0, 0, 1,
                        [{offset: 0, color: '#fff'}, {offset: 1, color: '#000'}])}}]};
    echarts.registerMap('dot', {type: 'Feature', geometry: {type: 'Point', coordinates: [0, 0]}, properties: {}});
    option.geo = {map: 'dot'};
    myChart = echarts.init(document.getElementById('main'), 'dark');
    myChart.setOption(option);
    ''')
    namespace = {}
    exec(code.replace('nc.Chart(', 'chart = nc.Chart(', 1), namespace)
    chart = namespace['chart']
    assert chart.theme == 'echarts-dark' and chart.options['geo']['map']['type'] == 'Feature'
    assert chart.options['yAxis']['axisLabel']['formatter'].js == "function (v) { return v + ' kg'; }"
    assert chart.options['series'][0]['itemStyle']['color']['type'] == 'linear'
    assert 'nc.Chart({"xAxis"' in from_js("{xAxis: {}, series: []}")
    with pytest.raises(ValueError, match='fetches data from https://echarts.apache.org/examples/data/x.json'):
        from_js("$.get(ROOT_PATH + '/data/x.json', function (data) { myChart.setOption({}); });")
    with pytest.raises(ValueError, match='set no option'):
        from_js('var x = 1;')


@needs_browser
def test_a_chart_fits_the_width_it_is_given_not_its_last():
    # A resize fitted the title to the width before it, so a chart hidden by a tab came back with a title of 17 lines.
    html = Chart({'title': {'text': 'A title that takes the whole of a wide chart'}, 'series': []}, height=300).to_html(page=True)
    script = """(async () => {
        const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
        const el = () => document.querySelector('[id^=notecharts]');
        for (let i = 0; i < 100 && !(window.echarts && el() && echarts.getInstanceByDom(el())); i++) await wait(50);
        const lines = [];
        for (const width of [700, 200, 700]) {
            el().style.width = width + 'px';
            await wait(200);
            lines.push(echarts.getInstanceByDom(el()).getModel().getComponent('title').option.text.split('\\n').length);
        }
        return lines;
    })()"""

    def run(browser):
        target = browser.call('Target.createTarget', url='about:blank')['targetId']
        try:
            session = browser.call('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
            frame = browser.call('Page.getFrameTree', session)['frameTree']['frame']['id']
            browser.call('Page.setDocumentContent', session, frameId=frame, html=html)
            return browser.call('Runtime.evaluate', session, expression=script, awaitPromise=True,
                                returnByValue=True)['result']['value']
        finally:
            browser.call('Target.closeTarget', targetId=target)

    wide, narrow, again = _cdp.with_browser(_browser.find_browser, run)
    assert (wide, again) == (1, 1) and narrow > 1


@needs_browser
def test_a_large_scatter_draws_when_a_zoom_hides_a_group():
    # ECharts' large mode threw on the emptied series: "Cannot read properties of undefined (reading 'length')".
    x = list(range(6000))
    chart = scatter(x=x, y=x, group=['low' if v < 100 else 'high' for v in x], options={'dataZoom': {'type': 'inside', 'start': 50}})
    assert chart.to_image()
