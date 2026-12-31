"""Interactive palette swatches for notebooks; click a colour or name to copy it."""

import html
from typing import Literal

from IPython.display import HTML, display

from ._palette import NAMES, palette, palettable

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

# One handler for every card: a copy of it on each of the 1,110 swatches was most of the output. A swatch or name
# holds what it copies as its title.
_COPY = (
    "var t=event.target.closest('[title]');"
    "if(t)navigator.clipboard.writeText(t.title).then(function(){"
    "var n=t.closest('.nc-card').querySelector('.nc-name');"
    "n.textContent='Copied: '+t.title;"
    "setTimeout(function(){n.textContent=n.title},1000)})"
)


def browse_palettes(
    palettes: str | list[str] | None = None,
    *,
    type: Literal['qualitative', 'sequential', 'diverging'] | None = None,
    n: int = 6,
    mode: Literal['discrete', 'gradient'] = 'discrete',
) -> None:
    """Show palettes as swatches in the notebook, to choose one by eye.

    Click a colour to copy its hex code, or a name to copy the name, ready
    for palette(), gradient() or a template's palette=.

    Guide: https://dmunish.github.io/notecharts/docs/colours#browse-them-all

    Args:
        palettes: Which to show. By default, all 185, in scrolling cards.
            - "Viridis": one palette.
            - ["Viridis", "Teal"]: several, side by side.
            - ["#003566", "#ffc300"]: your own colours, blended as one.

        type: Only the palettes for one kind of data.
            By default, every kind.
            - "qualitative": categories without an order, such as series.
            - "sequential": order from low to high, such as a heatmap's
              scale.
            - "diverging": distance from a midpoint, such as correlations
              around 0.

        n: How many colours each swatch shows.
            They are the ones palette(name, n) returns.

        mode: How each palette is drawn, "discrete" or "gradient".
            - "discrete" (default): n separate bands, as series colours
              look.
            - "gradient": a smooth strip, as a colour scale looks.

    Raises:
        TypeError: palettes is an empty list, or neither a name nor a list.

        ValueError: type is not one of the kinds above.

    Examples:
        >>> browse_palettes()

        Scales for a heatmap, and a few palettes side by side:

        >>> browse_palettes(type="sequential", mode="gradient")
        >>> browse_palettes(["Viridis", "Teal", "Set2"], n=8)
        >>> browse_palettes(["#003566", "#ffc300"], mode="gradient")

    See Also:
        - palette: the colours themselves, as a list.
    """
    if type not in (None, 'qualitative', 'sequential', 'diverging'):
        raise ValueError(f'Invalid type {type!r}. Supported: "qualitative", "sequential", "diverging".')
    if palettes is None:
        names = sorted(NAMES.values(), key=str.lower)
    elif isinstance(palettes, str):
        names = [palettes]
    elif isinstance(palettes, list) and palettes:
        names = palettes if all(str(p).lower() in NAMES for p in palettes) else None
    else:
        raise TypeError('palettes must be None, a name, or a non-empty list of names or colours.')
    if names is not None and type is not None:
        names = [name for name in names if palettable(NAMES[name.lower()]).type == type]
    if names is None:  # a custom list of colours
        cards = {'Custom Palette': palette(palettes, max(n, len(palettes)))}
    else:
        cards = {NAMES.get(name.lower(), name): palette(name, n) for name in names}

    body = ''.join(_card(name, colors, mode) for name, colors in cards.items())
    display(HTML(f'{_STYLE}<div class="nc-palettes" onclick="{_COPY}">{body}</div>'))


def _card(name: str, colors: list[str], mode: str, height: int = 50, width: int = 250) -> str:
    if mode == 'gradient':
        swatches = (f'<div style="height:{height}px;border-radius:10px;'
                    f'background:linear-gradient(90deg, {", ".join(colors)})"></div>')
    else:
        swatches = f'<div class="nc-swatches" style="height:{height}px">' + ''.join(
            f'<div style="background:{c}" title="{c}"></div>' for c in colors
        ) + '</div>'
    label = html.escape(name, quote=True)
    return (f'<div class="nc-card" style="flex:0 0 {width}px;width:{width}px">{swatches}'
            f'<div class="nc-name" title="{label}">{label}</div></div>')
