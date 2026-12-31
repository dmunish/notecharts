import importlib

from ._catalog import PALETTES, PaletteName
from ._color import RGBA, adjust, parse, to_css

NAMES = {name.lower(): name for name in PALETTES}

_PADDING = 0.1  # sequential/diverging palettes skip their extremes, which are often near-white/black
_GRADIENT_STOPS = 5


def palette(
    colors: PaletteName | str | list[str],
    n: int | None = None,
    *,
    reverse: bool = False,
    lighten: float = 0.0,
    saturate: float = 0.0,
    alpha: float = 1.0,
) -> list[str]:
    """Return colours from a named palette or a blend of your own.

    ```python
    palette("Set2", 3)
    ```

    Use the list for "color" (one colour per series) or for
    visualMap.inRange.color (a colour scale), or take one colour for any
    colour key. Pick the kind of palette by what the colour shows:

    - Categories without an order: a qualitative palette, such as
      "Tableau", "Set2", "Dark2", "Bold" or "Safe" (colour-blind safe).
    - Order, from low to high: a sequential one, such as "Viridis",
      "Magma", "Teal", "Blues" or "YlOrRd".
    - Distance from a midpoint: a diverging one, such as "RdBu", "PuOr" or
      "BrBG".

    Guide: https://dmunish.github.io/notecharts/docs/colours

    Args:
        colors: A palette's name, a list of colours, or one colour.
            Colours are "#rgb", "#rrggbb", "#rrggbbaa", "rgb()" or "rgba()",
            and keep their opacity: "#4e79a700" is transparent.
            - A palette name. Case doesn't matter, and "_r" reverses one:
              "Viridis_r". Editors complete all 185, and browse_palettes()
              shows them.
            - A list of colours to blend between, or one colour.

        n: How many colours.
            - A qualitative palette gives its own colours in order, repeating
              past its size. By default, all of them.
            - A sequential or diverging palette is a scale, sampled evenly
              without the near-white or near-black 10% at each end. It needs
              n.
            - A list of colours gives one each by default.

        reverse: Start from the palette's far end.
            For a sequential palette, that is usually the darkest colour.

        lighten: How much lighter, from -1 (black) to 1 (white).
            Negative darkens.

        saturate: How much more saturated, from -1 (grey) to 1.
            Negative mutes.

        alpha: Opacity, from 0 (transparent) to 1.
            It multiplies each colour's own.

    Returns:
        CSS colours: "#rrggbb", or "rgba()" when not fully opaque.

    Raises:
        ValueError: the palette name or a colour isn't recognised, n isn't a
            positive integer or is missing for a scale, or an adjustment is
            out of its range.

    Examples:
        >>> palette("Set2", 3)
        ['#66c2a5', '#fc8d62', '#8da0cb']

        A qualitative palette's own colours, all of them:

        >>> len(palette("Set2"))
        8

        A sequential scale for a visualMap, and the same scale reversed:

        >>> palette("Viridis_r", 5)
        >>> Chart({"visualMap": {"min": 0, "max": 100,
        ...                      "inRange": {"color": palette("Viridis", 5)}},
        ...        "xAxis": {"type": "category", "data": ["a", "b", "c"]},
        ...        "yAxis": {},
        ...        "series": [{"type": "bar", "data": [20, 60, 90]}]})

        A blend between two colours of your own, and a darker, translucent
        variant of a palette:

        >>> palette(["#003566", "#ffc300"], 4)
        ['#003566', '#556444', '#aa9422', '#ffc300']
        >>> palette("Teal", 4, lighten=-0.2, alpha=0.8)

    See Also:
        - gradient: one colour that fades along an area or a bar.
        - browse_palettes: every palette, as swatches to click and copy.
    """
    return _colors(colors, n, reverse, lighten, saturate, alpha)


def gradient(
    colors: PaletteName | str | list[str],
    *,
    horizontal: bool = False,
    reverse: bool = False,
    lighten: float = 0.0,
    saturate: float = 0.0,
    alpha: float = 1.0,
) -> dict:
    """Return a linear gradient through a palette, for any one-colour option.

    ```python
    gradient(["#4766e5", "#4766e500"])
    ```

    Use it for areaStyle.color (a fill that fades under a line),
    itemStyle.color (shaded bars) or backgroundColor. It runs top to bottom,
    or left to right, through five of the palette's colours. For a diagonal
    or radial gradient, write the dict yourself, as in the ECharts docs.

    Guide: https://dmunish.github.io/notecharts/docs/colours

    Args:
        colors: A palette's name, a list of colours, or one colour.
            Colours are "#rgb", "#rrggbb", "#rrggbbaa", "rgb()" or "rgba()",
            and keep their opacity: "#4e79a700" is transparent.
            - A palette name. Case doesn't matter, and "_r" reverses one:
              "Viridis_r". Editors complete all 185, and browse_palettes()
              shows them.
            - A list of colours to blend between, or one colour.

        horizontal: Run left to right instead of top to bottom.

        reverse: Start from the palette's far end.
            For a sequential palette, that is usually the darkest colour.

        lighten: How much lighter, from -1 (black) to 1 (white).
            Negative darkens.

        saturate: How much more saturated, from -1 (grey) to 1.
            Negative mutes.

        alpha: Opacity, from 0 (transparent) to 1.
            It multiplies each colour's own.

    Returns:
        An ECharts gradient, the dict form of JavaScript's
        new echarts.graphic.LinearGradient(...): {"type": "linear", "x": 0,
        "y": 0, "x2": 0, "y2": 1, "colorStops": [...]}.

    Raises:
        ValueError: the palette name or a colour isn't recognised, or an
            adjustment is out of its range.

    Examples:
        A line whose area fades to transparent:

        >>> fade = gradient(["#4766e5", "#4766e500"])
        >>> Chart({"xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]},
        ...        "yAxis": {},
        ...        "series": [{"type": "line", "data": [3, 7, 5],
        ...                    "areaStyle": {"color": fade}}]})

        Bars shaded through a palette:

        >>> shade = gradient("Teal", reverse=True)
        >>> bar(x=["a", "b", "c"], y=[3, 7, 5],
        ...     options={"series": {"itemStyle": {"color": shade}}})

    See Also:
        - palette: separate colours, one per series or step of a scale.
    """
    stops = _colors(colors, _GRADIENT_STOPS, reverse, lighten, saturate, alpha)
    return {
        'type': 'linear', 'x': 0, 'y': 0, 'x2': int(horizontal), 'y2': int(not horizontal),
        'colorStops': [{'offset': i / (len(stops) - 1), 'color': c} for i, c in enumerate(stops)],
    }


def _colors(spec, n, reverse, lighten, saturate, alpha) -> list[str]:
    for name, amount, low in (('lighten', lighten, -1), ('saturate', saturate, -1), ('alpha', alpha, 0)):
        if not low <= amount <= 1:
            raise ValueError(f'{name} must be in [{low}, 1], got {amount!r}.')
    source, qualitative, backwards = _source(spec)
    if n is None:
        if isinstance(spec, str) and not qualitative and len(source) > 1:
            raise ValueError(f'{spec!r} is a scale, with no number of colours of its own; '
                             f'say how many: palette({spec!r}, 5).')
        n = len(source)
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        raise ValueError(f'n must be a positive integer, got {n!r}.')
    if reverse != backwards:
        source = source[::-1]
    if qualitative:
        picked = [source[i % len(source)] for i in range(n)]
    else:
        picked = _sample(source, n, _PADDING if isinstance(spec, str) else 0.0)
    return [to_css(adjust(color, lighten, saturate), alpha) for color in picked]


def _source(spec: str | list[str]) -> tuple[list[RGBA], bool, bool]:
    """The palette's colours, whether it is qualitative, and whether its name asks for it backwards."""
    if isinstance(spec, str):
        key = spec.lower()
        backwards = key.endswith('_r') and key[:-2] in NAMES
        if name := NAMES.get(key[:-2] if backwards else key):
            source = palettable(name)
            return [(*(c / 255 for c in rgb), 1.0) for rgb in source.colors], source.type == 'qualitative', backwards
        try:
            return [parse(spec)], False, False
        except ValueError:
            raise ValueError(f'Unknown palette or color {spec!r}; see browse_palettes().') from None
    if isinstance(spec, list) and spec:
        return [parse(color) for color in spec], False, False
    raise TypeError(f'palette must be a name, a color or a non-empty list of colors, got {spec!r}.')


def palettable(name: str):
    """The palettable object behind a catalog *name*, which knows its colours and its type."""
    module, attribute = f'palettable.{PALETTES[name]}'.rsplit('.', 1)
    return getattr(importlib.import_module(module), attribute)


def _sample(source: list[RGBA], n: int, padding: float) -> list[RGBA]:
    """*n* evenly spaced colours along the piecewise-linear gradient through *source*."""
    last = len(source) - 1
    if n == 1 or last == 0:
        return [source[len(source) // 2]] * n
    sampled = []
    for i in range(n):
        position = last * (padding + (1 - 2 * padding) * i / (n - 1))
        left = min(int(position), last - 1)
        t = position - left
        sampled.append(tuple(a + (b - a) * t for a, b in zip(source[left], source[left + 1])))
    return sampled
