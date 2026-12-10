"""Interactive palette swatches for notebooks; click a colour or name to copy it."""

import html
from typing import Literal

from IPython.display import HTML, display

from ._palette import NAMES, palette

_STYLE = """<style>
.nc-palettes { display: flex; flex-wrap: wrap; gap: 24px 18px; padding: 12px 4px;
               max-height: 540px; overflow-y: auto; }
.nc-card { display: flex; flex-direction: column; gap: 8px; }
.nc-swatches { display: flex; border-radius: 10px; overflow: hidden; }
.nc-swatches > div { flex: 1; cursor: pointer; transition: flex .25s ease; }
.nc-swatches:hover > div { flex: .75; }
.nc-swatches > div:hover { flex: 1.8; }
.nc-name { padding: 0 4px; font: 500 13px SFMono-Regular, Consolas, monospace; letter-spacing: .5px;
           opacity: .9; cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>"""

_COPY = (
    "navigator.clipboard.writeText(this.dataset.copy);"
    "var n=this.closest('.nc-card').querySelector('.nc-name');"
    "n.textContent='Copied: '+this.dataset.copy;"
    "setTimeout(function(){n.textContent=n.dataset.copy},1000)"
)


def browse_palettes(
    palettes: str | list[str] | None = None,
    *,
    n: int = 6,
    mode: Literal['discrete', 'gradient'] = 'discrete',
    height: int = 50,
    width: int = 250,
) -> None:
    """Show palettes as swatches in the notebook, to choose one by eye.

    Click a colour to copy its hex code, or a name to copy the name, ready for palette(),
    gradient() or a template's palette keyword. With every palette shown, the cards scroll.

    Args:
        palettes: Which to show: None for all 185, a palette name, a list of names, or a list
            of colours to see as one blended palette.
        n: How many colours each swatch shows, as palette(name, n) would return them.
        mode: How each palette is drawn:
            "discrete" (default): n separate bands, as series colours look.
            "gradient": a smooth strip, as a colour scale looks.
        height: Swatch height, in pixels.
        width: Card width, in pixels.

    Raises:
        TypeError: palettes is an empty list, or neither a name nor a list.

    Examples:
        >>> browse_palettes()
        >>> browse_palettes(["Viridis", "Teal", "Set2"], n=8)
        >>> browse_palettes(["#003566", "#ffc300"], mode="gradient")

    See Also:
        palette: the colours themselves, as a list.
    """
    if palettes is None:
        names = sorted(NAMES.values(), key=str.lower)
    elif isinstance(palettes, str):
        names = [palettes]
    elif isinstance(palettes, list) and palettes:
        names = palettes if all(str(p).lower() in NAMES for p in palettes) else None
    else:
        raise TypeError('palettes must be None, a name, or a non-empty list of names or colours.')
    if names is None:  # a custom list of colours
        cards = {'Custom Palette': palette(palettes, max(n, len(palettes)))}
    else:
        cards = {NAMES.get(name.lower(), name): palette(name, n) for name in names}

    body = ''.join(_card(name, colors, mode, height, width) for name, colors in cards.items())
    display(HTML(f'{_STYLE}<div class="nc-palettes">{body}</div>'))


def _card(name: str, colors: list[str], mode: str, height: int, width: int) -> str:
    if mode == 'gradient':
        swatches = (f'<div style="height:{height}px;border-radius:10px;'
                    f'background:linear-gradient(90deg, {", ".join(colors)})"></div>')
    else:
        swatches = f'<div class="nc-swatches" style="height:{height}px">' + ''.join(
            f'<div style="background:{c}" title="Click to copy {c}" data-copy="{c}" onclick="{_COPY}"></div>'
            for c in colors
        ) + '</div>'
    label = html.escape(name, quote=True)
    return (f'<div class="nc-card" style="flex:0 0 {width}px;width:{width}px">{swatches}'
            f'<div class="nc-name" data-copy="{label}" onclick="{_COPY}">{label}</div></div>')
