"""Charts as source code: Python (to_python, from_js) and JavaScript (to_js), from one printer."""

import html
import json
import re
from typing import Any

from .js import JS

_WIDTH = 96  # characters a line may take before a value breaks over several
_ROWS = 3  # rows of a long table that to_python shows without data=True
_IDENTIFIER = re.compile(r'[A-Za-z_$][\w$]*')


class Code(str):
    """Source code, returned by Chart.to_python(), Chart.to_js() and from_js().

    It is a string, so it prints, saves and copies like one; as a cell's last expression, it
    shows as highlighted code.

    Attributes:
        language: "python" or "javascript".
    """

    def __new__(cls, text: str, language: str):
        code = super().__new__(cls, text)
        code.language = language
        return code

    def _repr_markdown_(self) -> str:
        return f'```{self.language}\n{self}\n```'


def _is_table(key: str, parent: dict) -> bool:
    """Whether *key* holds the data of a dataset, series or axis, which can run to thousands of rows. Other
    lists called ``data``, such as a matrix's headers and labels or a legend's names, are options and stay whole."""
    return key == 'source' or (key == 'data' and 'type' in parent)


def source(value: Any, python: bool, indent: int = 0, key: str | None = None, rows: int | None = None) -> str:
    """*value* written as a Python or JavaScript literal, broken over lines when it is too long for
    one. With *rows*, a table (see ``_is_table``) shows that many rows and says how many more there are."""
    if isinstance(value, JS):
        return f'nc.JS({json.dumps(value.js, ensure_ascii=False)})' if python else value.js
    if value is None or isinstance(value, bool):
        return {None: 'None', True: 'True', False: 'False'}[value] if python else json.dumps(value)
    if isinstance(value, (int, float, str)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        items = [f'{_key(k, python)}: {source(v, python, indent + 4, k if _is_table(k, value) else None, rows)}'
                 for k, v in value.items()]
        brackets, hidden = '{}', 0
    else:
        hidden = len(value) - rows if rows is not None and key in ('data', 'source') and len(value) > rows + 1 else 0
        shown = value[:len(value) - hidden]
        items = [source(v, python, indent + 4, None, rows) for v in shown]
        brackets = '[]'
    line = brackets[0] + ', '.join(items) + brackets[1]
    if not hidden and '\n' not in line and indent + len(line) <= _WIDTH:
        return line
    pad = ' ' * (indent + 4)
    more = [f'{pad}{"#" if python else "//"} ... {hidden} more, all shown by to_python(data=True)'] if hidden else []
    return brackets[0] + '\n' + ''.join(f'{pad}{item},\n' for item in items) + ''.join(m + '\n' for m in more) \
        + ' ' * indent + brackets[1]


def _key(key: str, python: bool) -> str:
    return key if not python and _IDENTIFIER.fullmatch(key) else json.dumps(key, ensure_ascii=False)


_RUN = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src file: data: 'unsafe-inline' 'unsafe-eval'">
{libraries}
</head>
<body>
<pre id="notecharts-js"></pre>
<script>
(function () {{
    var found = {{option: null, theme: null, themes: {{}}, maps: {{}}, error: null}};
    function report() {{
        document.getElementById('notecharts-js').textContent = JSON.stringify(found, function (key, value) {{
            return typeof value === 'function' ? {{__js__: String(value)}} : value;
        }});
    }}
    function blocked(url) {{
        throw new Error('it fetches data from ' + (typeof url === 'string' ? url : 'the web')
                        + ': download the data and put it in the options instead');
    }}
    var chart = {{setOption: function (option) {{ if (!found.option) {{ found.option = option; report(); }} }}}};
    ['on', 'off', 'resize', 'showLoading', 'hideLoading', 'dispatchAction', 'clear', 'dispose'].forEach(function (name) {{
        chart[name] = function () {{}};
    }});
    chart.getWidth = function () {{ return 700; }};
    chart.getHeight = function () {{ return 500; }};
    chart.getDom = function () {{ return document.body; }};
    echarts.init = function (dom, theme) {{ found.theme = theme || null; return chart; }};
    echarts.registerMap = function (name, map) {{ found.maps[name] = map.geoJSON || map.geoJson || map; }};
    echarts.registerTheme = function (name, theme) {{ found.themes[name] = theme; }};
    window.fetch = blocked;
    window.$ = window.jQuery = {{get: blocked, getJSON: blocked, ajax: blocked, when: blocked}};
    try {{
        var option = new Function('myChart', 'chart', 'app', 'ROOT_PATH', {source} + '\\n;return typeof option === "undefined" ? undefined : option;')(
            chart, chart, {{}}, 'https://echarts.apache.org/examples');
        if (!found.option && option) found.option = option;
    }} catch (error) {{
        found.error = String(error && error.message || error);
    }}
    report();
}})();
</script>
</body>
</html>
'''


def from_js(js: str) -> Code:
    """Return Python code for an ECharts example written in JavaScript, to draw it with Chart().

    Paste an example from the ECharts gallery, the docs or the web, and get the Chart() call
    that draws it, ready to edit. The JavaScript runs in the same headless browser that
    exports use, with ECharts loaded and the network blocked, and the options it ends with are
    written as Python: functions, such as formatters, become JS() values with their source,
    and gradients become plain dicts. Maps it registers become GeoJSON in the options, and a
    theme it registers becomes theme=.

    Running code, not reading it, copes with the loops, variables and helper functions that
    examples use, but computed data comes out as the numbers computed, and comments and
    variable names are lost. A function that reads a variable from outside itself, such as a
    data array, breaks once only its text is kept: rewrite it to use what ECharts passes it.
    The code runs as it is, so translate only JavaScript you trust.

    Args:
        js: The JavaScript: code that sets option = {...} and calls setOption, as gallery
            examples do (myChart and chart are provided), or the option object on its own.

    Returns:
        The Python code, a string that shows as highlighted code as a cell's last expression.

    Raises:
        ValueError: the JavaScript failed, or set no option; the message says why. An
            example that downloads its data fails with the data's address, to download and
            put in the options instead.
        RuntimeError: no browser could start; call install_browser().

    Examples:
        >>> from_js(\'\'\'
        ... option = {
        ...   xAxis: {type: "category", data: ["Mon", "Tue", "Wed"]},
        ...   yAxis: {type: "value"},
        ...   series: [{type: "bar", data: [120, 200, 150]}]
        ... };
        ... \'\'\')

    See Also:
        Chart.to_python: Python code for a chart made here.
        Chart.to_js: a chart made here as JavaScript.
    """
    from ._assets import library_urls
    from ._export import _with_browser

    names = ['echarts', 'echarts-gl'] if re.search(r'3D|GL|surface|globe', js) else ['echarts']
    libraries = ''.join(f'<script src="{url}"></script>' for url in library_urls(names, 'cache').values())
    body = js.strip()
    if body.startswith('{'):  # the option object on its own
        body = f'option = {body};'
    page = _RUN.format(libraries=libraries, source=json.dumps(body).replace('</', '<\\/'))
    dom = _with_browser(lambda browser: browser.load(page))
    found = json.loads(html.unescape(re.search(r'<pre id="notecharts-js">(.*?)</pre>', dom, re.S)[1]) or '{}',
                       object_hook=lambda node: JS(node['__js__']) if set(node) == {'__js__'} else node)
    if found.get('error'):
        raise ValueError(f"The JavaScript failed: {found['error']}.")
    if not found.get('option'):
        raise ValueError('The JavaScript set no option: it should assign option = {...} or call setOption.')
    options = _maps(found['option'], found['maps'])
    theme = found['theme']
    settings = ''
    if isinstance(theme, str):
        theme = found['themes'].get(theme, {'dark': 'echarts-dark', 'light': 'echarts'}.get(theme))
    if isinstance(theme, dict) or theme == 'echarts-dark':
        settings = f', theme={source(theme, True, 4)}'
    return Code('import notecharts as nc\n\nnc.Chart(' + source(options, True) + settings + ')', 'python')


def _maps(node: Any, maps: dict[str, Any]) -> Any:
    """*node* with each registered map's name under a ``map`` key replaced by its GeoJSON."""
    if isinstance(node, list):
        return [_maps(item, maps) for item in node]
    if isinstance(node, dict):
        return {key: maps.get(value, value) if key == 'map' and isinstance(value, str) else _maps(value, maps)
                for key, value in node.items()}
    return node
