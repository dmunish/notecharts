"""``Chart.widget()``: a chart that stays live, so Python can update it and read clicks back."""

from __future__ import annotations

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
    """A live chart. ``update()`` redraws it in place; ``clicked`` holds the last clicked item."""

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
        """Show *chart*, or new options with the current chart's size, theme and renderer.
        ECharts animates from what is shown to the new options."""
        if not isinstance(chart, Chart):
            old = self.chart
            chart = Chart(chart, width=old.width, height=old.height, theme=old.theme,
                          renderer=old.renderer, pixel_ratio=old.pixel_ratio)
        self.chart = chart
        with self.hold_sync():
            self.width, self.height = chart.width, chart.height
            self.config = chart._config()
            self.payload = json.loads(chart._payload())  # the string itself, not a JS literal
