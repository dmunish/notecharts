"""Export a chart to PNG/JPEG/SVG/PDF, or record a video's frames, by running its HTML in a local
headless Chromium, which stays open between exports and closes after a minute without one."""

import base64
import html
import re
import urllib.parse
from typing import Any

from . import _cdp
from ._browser import find_browser

_HOLD_SECONDS = 1  # a finished video holds its last frame, so a looping GIF can be read
_LONGEST_SECONDS = 60  # a video without a duration stops here if the chart never finishes
_RESULT = re.compile(r'<pre id="notecharts-(image|error)">(.*?)</pre>', re.S)  # written by chart.js


def _with_browser(task: Any) -> Any:
    return _cdp.with_browser(find_browser, task)


def render_image(page: str) -> bytes:
    """Run a page holding an export-mode chart headless and return the image it publishes."""
    browser, dom = _with_browser(lambda browser: (browser.path, browser.load(page)))
    if not (match := _RESULT.search(dom)):
        raise RuntimeError(f'{browser} did not render the chart.')
    kind, text = match[1], html.unescape(match[2])
    if kind == 'error':
        raise RuntimeError(f'The chart failed to render: {text}')
    header, data = text.split(',', 1)
    if header.endswith(';base64'):
        return base64.b64decode(data)
    return urllib.parse.unquote_to_bytes(data)  # SVG data URLs are percent-encoded


def render_pdf(image: str, width: float, height: float) -> bytes:
    """Print *image*, the markup of a chart of *width* x *height* pixels, as a PDF of one page that size."""
    # Chrome rounds a page up by as much as a pixel, a white line beside a dark chart unless the chart fills it
    page = ('<!DOCTYPE html><meta charset="utf-8"><title>Chart</title><style>body > * '
            f'{{ position: fixed; inset: 0; width: 100%; height: 100% }}</style>{image}')

    def render(browser: _cdp.Browser) -> str:
        with browser.tab(page) as session:
            # 96 CSS pixels to an inch
            return browser.call('Page.printToPDF', session, paperWidth=width / 96, paperHeight=height / 96, marginTop=0,
                                marginBottom=0, marginLeft=0, marginRight=0, printBackground=True, pageRanges='1')['data']

    return base64.b64decode(_with_browser(render))


def render_video(page: str, fps: float, duration: float | None) -> list[bytes]:
    """Run a page holding a video-export chart, stepping its clock one frame at a time, and return
    the frames, PNGs: for *duration* seconds, or until the chart has finished and then for
    ``_HOLD_SECONDS`` more."""
    def record(browser: _cdp.Browser) -> list[bytes]:
        with browser.tab(page) as session:
            error = browser.evaluate(session, "document.getElementById('notecharts-error')?.textContent")
            if error is not None:
                raise RuntimeError(f'The chart failed to render: {error}')
            frames: list[bytes] = []
            for i in range(max(1, round((duration or _LONGEST_SECONDS) * fps))):
                frame = browser.evaluate(session, f'__notechartsFrame({1000 / fps if i else 0})')
                # null when nothing was drawn since the last frame
                frames.append(base64.b64decode(frame['image'].split(',', 1)[1]) if frame['image'] else frames[-1])
                if duration is None and frame['done']:
                    return frames + frames[-1:] * round(_HOLD_SECONDS * fps)
            if duration is None:
                raise RuntimeError(f'The chart was still animating after {_LONGEST_SECONDS} s, as endless motion '
                                   '(a ripple, autoRotate) is: pass duration= in seconds.')
            return frames

    return _with_browser(record)
