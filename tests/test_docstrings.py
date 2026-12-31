"""Docstrings are the reference users read in notebooks and editors, so they must be complete,
plain enough for every tool to show, in sync where shared, and their examples must run."""

import ast
import inspect
import re
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import notecharts
from notecharts import Chart
from notecharts import chart as chart_module
from notecharts.chart import Image, ImageFormat, Renderer, SaveFormat, Video, VideoFormat
from notecharts.themes import THEMES, ThemeName
from notecharts.widget import ChartWidget

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import sync_docstrings  # noqa: E402

CLASSES = {'Chart': Chart, 'Image': Image, 'Video': Video, 'ChartWidget': ChartWidget}
PUBLIC = {name: getattr(notecharts, name) for name in notecharts.__all__ if name != 'Option'} | CLASSES
PUBLIC |= {f'{name}.{method}': f for name, cls in CLASSES.items() for method, f in vars(cls).items()
           if not method.startswith('_') and inspect.isfunction(f)}
DOCUMENTED_PARAMETERS = [name for name, obj in PUBLIC.items() if name not in ('Image', 'Video', 'ChartWidget', 'OptionWarning')]
SKIP_EXAMPLES = {'install_browser'}  # downloads 120 MB


def doc(name: str) -> str:
    return inspect.getdoc(PUBLIC[name])


def test_shared_entries_match_their_source():
    assert sync_docstrings.main(check=True) == [], 'run scripts/sync_docstrings.py'


@pytest.mark.parametrize('name', DOCUMENTED_PARAMETERS)
def test_every_parameter_is_documented_in_order(name):
    parameters = [p for p in inspect.signature(PUBLIC[name]).parameters if p != 'self']
    documented = list(sync_docstrings.entries(sync_docstrings.sections(doc(name)).get('Args', [])))
    assert documented == parameters


# None stands for the chart's own setting, or the default set_defaults() set.
CHOICES = {'theme': ThemeName | dict | None, 'base': ThemeName | dict, 'renderer': Renderer | None}
FORMATS = {'Chart.to_image': ImageFormat, 'Chart.to_video': VideoFormat, 'Chart.save': SaveFormat | None}
ALIASES = {'ThemeName', 'Renderer', 'ImageFormat', 'VideoFormat', 'SaveFormat'}


@pytest.mark.parametrize('name', DOCUMENTED_PARAMETERS)
def test_signatures_spell_out_their_choices_and_defaults(name):
    """Editors print a signature as written: an alias shows its name, not its values, and a
    constant default its name, not its value. So both are written out, and kept equal to the alias."""
    function = PUBLIC[name].__init__ if inspect.isclass(PUBLIC[name]) else PUBLIC[name]
    hints = {name: p.annotation for name, p in inspect.signature(function).parameters.items()}
    for parameter, expected in CHOICES.items() | ({'format': FORMATS[name]}.items() if name in FORMATS else set()):
        if parameter in hints:
            assert hints[parameter] == expected, parameter
    node = ast.parse(textwrap.dedent(inspect.getsource(function))).body[0]
    defaults = [d for d in node.args.defaults + node.args.kw_defaults if d is not None]
    assert all(isinstance(d, ast.Constant) for d in defaults)
    assert not {n.id for n in ast.walk(node.args) if isinstance(n, ast.Name)} & ALIASES


@pytest.mark.parametrize('name', PUBLIC)
def test_docstrings_are_plain_text_every_tool_shows(name):
    text = doc(name)
    summary, _, rest = text.partition('\n')
    assert summary.endswith('.') and (not rest or rest.startswith('\n')), 'a one-line summary'
    assert '``' not in text.replace('```', ''), 'reST literals show raw in Jupyter: write the code plainly'
    assert not re.search(r'(?<![\w*])\*\w[^*\n]*\*(?![\w*])', text), '*emphasis* shows raw: write the name plainly'
    wide = [line for line in text.split('\n') if len(line) > 80]
    assert not wide, 'plain-text tools show lines as written, and notebook tooltips are narrow: wrap at 80'


def hint(text: str, parameter: str) -> str:
    """What Pyright and Pylance show while a parameter is typed: the first line anywhere in the docstring
    that holds its name and a colon or a bracket, from there on."""
    for line in text.split('\n'):
        for mark in (': ', ' ('):
            if parameter + mark in line:
                return line[line.index(parameter + mark):].strip()


@pytest.mark.parametrize('name', DOCUMENTED_PARAMETERS)
def test_an_editors_hint_for_a_parameter_is_a_whole_sentence_about_it(name):
    for parameter, entry in sync_docstrings.entries(sync_docstrings.sections(doc(name)).get('Args', [])).items():
        first = entry[0].strip()
        assert first.endswith('.'), f'the hint shows this line alone: {first}'
        assert hint(doc(name), parameter) == first, 'an earlier line reads as this parameter'


@pytest.mark.parametrize('name', [*PUBLIC, 'notecharts'])
def test_docstrings_keep_their_layout_in_hovers(name):
    """Each rule is one that Pylance's or Pyright's Markdown needs; AGENTS.md says what breaks without it."""
    parts = sync_docstrings.sections(doc(name) if name in PUBLIC else notecharts.__doc__)
    fenced = False
    for line in parts['']:
        fenced ^= line.startswith('```')
        assert fenced or not line.startswith('    '), f'code goes between ``` lines: {line}'
    assert not {'Raises', 'Attributes'} <= set(parts), 'Pylance lists the attributes as errors: put them in the prose'
    for section in {'Args', 'Attributes', 'Raises'} & set(parts):
        entries = sync_docstrings.entries(parts[section])
        assert '\n'.join(parts[section]).strip() == '\n'.join(sync_docstrings.spaced(entries)).strip(), 'a blank line between'
        for entry in entries.values():
            bullets = [i for i, line in enumerate(entry) if line.startswith('        - ')]
            after = entry[bullets[0]:] if bullets else []
            assert all(line.startswith(('        - ', '          ')) for line in after), f'a list ends its entry: {entry[0]}'
    if 'See Also' in parts:
        assert all(line.startswith(('    - ', '      ')) for line in parts['See Also'] if line), 'a bullet each'
        assert set(sync_docstrings.entries(parts['See Also'])) <= set(PUBLIC) | {m.split('.')[1] for m in PUBLIC if '.' in m}


@pytest.mark.parametrize('name', [n for n in DOCUMENTED_PARAMETERS if {'theme', 'base'} & set(sync_docstrings.entries(
    sync_docstrings.sections(doc(n)).get('Args', [])))])
def test_every_look_is_described(name):
    args = sync_docstrings.entries(sync_docstrings.sections(doc(name))['Args'])
    entry = '\n'.join(args.get('theme') or args['base'])
    assert [look for look in THEMES if f'"{look}"' not in entry] == []


def examples(text: str) -> list[tuple[str, str]]:
    """Each statement's code and the output written under it."""
    result, lines = [], [line.strip() for line in text.split('\n')]
    for i, line in enumerate(lines):
        if line.startswith('>>> '):
            code = [line[4:]]
            j = i + 1
            while j < len(lines) and lines[j].startswith('...'):
                code.append(lines[j][4:])
                j += 1
            output = []
            while j < len(lines) and lines[j] and not lines[j].startswith('>>>'):
                output.append(lines[j])
                j += 1
            result.append(('\n'.join(code), '\n'.join(output)))
    return result


@pytest.mark.parametrize('name', [n for n in PUBLIC if '>>>' in doc(n) and n not in SKIP_EXAMPLES])
def test_examples_run_render_and_show_their_output(name, run_js, tmp_path, monkeypatch):
    monkeypatch.setattr(chart_module, 'render_image', lambda page: b'')
    monkeypatch.setattr(chart_module, 'encode', lambda format, fps, frames: b'')
    monkeypatch.setattr(chart_module.webbrowser, 'open', lambda url: True)
    monkeypatch.setattr(chart_module.tempfile, 'tempdir', str(tmp_path))
    monkeypatch.chdir(tmp_path)
    namespace = {'pd': pd, 'np': np, 'nc': notecharts, 'Option': notecharts.Option, **PUBLIC}
    for code, output in examples(doc(name)):
        tree = ast.parse(code)
        if isinstance(tree.body[-1], ast.Expr):
            value = eval(compile(ast.Expression(tree.body[-1].value), name, 'eval'), namespace)
            if isinstance(value, Chart):
                assert run_js(value)['error'] is None, code
            if output:
                assert repr(value) == output, code
        else:
            assert not output, code
            exec(compile(tree, name, 'exec'), namespace)
