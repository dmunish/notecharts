"""``Chart.widget()``: a chart that stays live, so Python can update it and read clicks back."""

import json
from typing import Any

try:
    import anywidget
except ImportError as error:
    raise ImportError('Chart.widget() needs anywidget: pip install "notecharts[widget]"') from error
import traitlets

from .chart import _SCRIPT, Chart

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
    """A live chart that Python can redraw and read clicks from, made by Chart.widget().

    Show it as a cell's last expression. It is drawn by the running kernel, so a notebook
    reopened without running it, or exported to HTML, shows no chart there.

    Attributes:
        chart: The Chart shown now.
        clicked: The last item clicked, or None: a dict of seriesIndex, seriesName (None for a
            series without a name), name, dataIndex and value. Watch it with
            widget.observe(callback, names="clicked").

    Examples:
        >>> w = line(x=[1, 2, 3], y=[3, 1, 2]).widget()
        >>> w.update(bar(x=["a", "b", "c"], y=[3, 1, 2]))
        >>> w.clicked
    """

    _esm = _SCRIPT + _RENDER
    config = traitlets.Dict().tag(sync=True)
    payload = traitlets.Unicode().tag(sync=True)
    width = traitlets.Unicode().tag(sync=True)
    height = traitlets.Unicode().tag(sync=True)
    clicked = traitlets.Dict(allow_none=True, default_value=None).tag(sync=True)

    def __init__(self, chart: Chart) -> None:
        super().__init__()
        self.chart = chart
        self.update(chart)

    def update(self, chart: Chart | dict[str, Any]) -> None:
        """Redraw the widget with a new chart, or with new options.

        ECharts animates from what is shown to the new options, which replace the old ones
        rather than merge into them. To morph one chart type into another, such as bars into
        a pie, give the series the same id and "universalTransition": True.

        Args:
            chart: A Chart, whose size, theme and renderer the widget takes; or ECharts
                options, drawn with the widget's current size, theme and renderer.

        Examples:
            >>> w = bar(x=["a", "b", "c"], y=[3, 1, 2]).widget()
            >>> w.update({**w.chart.options, "series": [{"type": "bar", "data": [1, 2, 3]}]})
        """
        if not isinstance(chart, Chart):
            old = self.chart
            chart = Chart(chart, width=old.width, height=old.height, theme=old.theme,
                          renderer=old.renderer, pixel_ratio=old.pixel_ratio)
        self.chart = chart
        with self.hold_sync():
            self.width, self.height = chart.width, chart.height
            self.config, payload = chart._arguments()
            self.payload = json.loads(payload)  # the string itself, not a JS literal
