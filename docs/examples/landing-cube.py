# title: A cloud of 68,921 points in 3D
# guide: /docs/echarts-options
import numpy as np
from notecharts import Chart, palette

# Smooth noise: waves in random directions, added up at every point of a 41 × 41 × 41 grid
rng = np.random.default_rng(23)
grid = np.indices((41, 41, 41)).reshape(3, -1).T
waves = np.sin(grid @ rng.normal(0, 0.13, (3, 24)) + rng.uniform(0, 2 * np.pi, 24)).sum(axis=1)
points = np.column_stack([grid, (waves / waves.std()).round(2)])

axis = {"type": "value", "name": "", "min": 0, "max": 40}
Chart({
    "backgroundColor": "transparent",
    "visualMap": {
        "show": False, "dimension": 3, "min": -2, "max": 2,
        "inRange": {
            "symbolSize": [0.1, 10],
            "color": palette(["#1a1b63", "#3f4cff", "#5ef2c2", "#ffffff"]),
            "colorAlpha": [0.2, 0.9],
        },
    },
    "xAxis3D": axis, "yAxis3D": axis, "zAxis3D": axis,
    "grid3D": {
        "viewControl": {"projection": "orthographic", "orthographicSize": 175, "alpha": 30, "beta": 45},
        "axisLine": {"lineStyle": {"color": "#ffffff"}},
        "axisLabel": {"show": False},
        "axisTick": {"show": False},
        "splitLine": {"lineStyle": {"color": "#3f4cff", "opacity": 0.4}},
        "axisPointer": {"show": False},
    },
    "series": {"type": "scatter3D", "data": points, "silent": True},
}, theme="dark")
