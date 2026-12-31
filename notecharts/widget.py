"""``Chart.widget()``: a chart that stays live, so Python can update it and read clicks back."""

import json
from collections.abc import Callable
from typing import Any

try:
    import anywidget
except ImportError as error:
    raise ImportError('Chart.widget() needs anywidget: pip install "notecharts[widget]"') from error
import traitlets

from ._html import DRAWING, script
from .chart import Chart

_RENDER = """
export default {
    render({ model, el }) {
        const box = el.appendChild(document.createElement('div'));
        const id = `notecharts-${Math.random().toString(36).slice(2)}`;  // one per view
        let chart = null;
        async function draw() {
            box.id = id;
            Object.assign(box.style, { width: model.get('width'), height: model.get('height') });
            const drawn = await notecharts({ ...model.get('config'), id }, model.get('payload'));
            if (drawn && drawn !== chart) {
                chart = drawn;
                chart.on('click', p => {
                    // ECharts names an unnamed series 'series\\0<index>'; report no name for it.
                    const named = p.seriesName && !p.seriesName.startsWith('series\\0');
                    model.set('clicked', { seriesIndex: p.seriesIndex ?? null, seriesName: named ? p.seriesName : null,
                                           name: p.name ?? null, dataIndex: p.dataIndex ?? null, value: p.value ?? null });
                    model.set('_clicks', model.get('_clicks') + 1);  // a second click on the same item counts too
                    model.save_changes();
                });
            }
        }
        model.on('change:payload', draw);
        draw();
        return () => chart && chart.dispose();
    },
};
"""


class ChartWidget(anywidget.AnyWidget):
    """A chart made by Chart.widget() that Python can redraw and read clicks from.

    Show it as a cell's last expression. The running kernel draws it, so a
    notebook reopened without running it, or exported to HTML, shows no
    chart there.

    Guide: https://dmunish.github.io/notecharts/docs/clicks

    Attributes:
        chart: The Chart shown now.

        clicked: The last item clicked, or None: a dict of seriesIndex,
            seriesName (None for a series without a name), name, dataIndex
            and value. To act on every click, the same item twice included,
            use on_click().

    Examples:
        >>> w = line(x=[1, 2, 3], y=[3, 1, 2]).widget()
        >>> w.update(bar(x=["a", "b", "c"], y=[3, 1, 2]))
        >>> w.clicked
    """

    _esm = script(DRAWING) + _RENDER  # whole: update() may draw any chart
    config = traitlets.Dict().tag(sync=True)
    payload = traitlets.Unicode().tag(sync=True)
    width = traitlets.Unicode().tag(sync=True)
    height = traitlets.Unicode().tag(sync=True)
    clicked = traitlets.Dict(allow_none=True, default_value=None).tag(sync=True)
    _clicks = traitlets.Int(0).tag(sync=True)

    def __init__(self, chart: Chart) -> None:
        super().__init__()
        self._callbacks: list[Callable[[dict], Any]] = []
        self.observe(lambda _: [callback(self.clicked) for callback in list(self._callbacks)], names='_clicks')
        self.chart = chart
        self.update(chart)

    def on_click(self, callback: Callable[[dict], Any], remove: bool = False) -> None:
        """Call a function with each item clicked in the chart, or stop calling it.

        Use it to act on clicks: filter a table, draw a detail chart, or update
        this one. Every click calls it, a second click on the same item too,
        which watching clicked would miss. It works like ipywidgets'
        Button.on_click.

        Args:
            callback: A function that takes the click, as a dict.
                Its keys are seriesIndex, seriesName (None for a series without
                a name), name, dataIndex and value, as clicked holds.

            remove: Stop calling callback instead of starting to.

        Examples:
            >>> w = bar(x=["a", "b", "c"], y=[3, 1, 2]).widget()
            >>> w.on_click(lambda click: print(click["name"], click["value"]))

            Redraw the chart with the clicked bar highlighted:

            >>> def highlight(click):
            ...     colors = ["#d0d4dc"] * 3
            ...     colors[click["dataIndex"]] = "#4766e5"
            ...     w.update(w.chart.with_options({"series": {"colorBy": "data"},
            ...                                    "color": colors}))
            >>> w.on_click(highlight)
            >>> w.on_click(highlight, remove=True)
        """
        if remove:
            self._callbacks.remove(callback)
        else:
            self._callbacks.append(callback)

    def update(self, chart: Chart | dict[str, Any]) -> None:
        """Redraw the widget with a new chart, or with new options.

        ECharts animates from what is shown to the new options, which replace
        the old ones rather than merge into them. To change part of what is
        shown, merge into the chart shown now, as the last example does.
        To morph one chart type into another, such as bars into a pie, give the
        series the same id and "universalTransition": True.

        Args:
            chart: A Chart, or ECharts options as a dict.
                A Chart brings its size, theme and renderer. Options are drawn
                with the widget's current settings.

        Examples:
            >>> w = bar(x=["a", "b", "c"], y=[3, 1, 2]).widget()
            >>> w.update(line(x=["a", "b", "c"], y=[1, 2, 3]))

            A title added to the chart shown:

            >>> w.update(w.chart.with_options({"title": {"text": "Totals"}}))
        """
        if not isinstance(chart, Chart):
            old = self.chart
            chart = Chart(chart, width=old.width, height=old.height, theme=old.theme,
                          renderer=old.renderer, pixel_ratio=old.pixel_ratio)
        self.chart = chart
        with self.hold_sync():
            self.width, self.height = chart.width, chart.height
            self.config, payload, _ = chart._bundle()
            self.payload = json.loads(payload)  # the string itself, not a JS literal
