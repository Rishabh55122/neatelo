"""Chart functions. Each returns a Chart (.show/.save/.data)."""
from .statistical import (boxplot, violin, density, correlation_heatmap, pairplot, bubble, lollipop, dumbbell, dotplot, pareto, funnel, gauge, bullet, waterfall, combo, radar, sparkline, calendar_heatmap)
from .core import (Chart, area, bar, barh, clustered_bar, donut, histogram,
                   line, multiline, percent_stacked_bar, pie, scatter,
                   stacked_bar)

__all__ = ['boxplot', 'violin', 'density', 'correlation_heatmap', 'pairplot', 'bubble', 'lollipop', 'dumbbell', 'dotplot', 'pareto', 'funnel', 'gauge', 'bullet', 'waterfall', 'combo', 'radar', 'sparkline', 'calendar_heatmap'] + ["Chart", "area", "bar", "barh", "clustered_bar", "donut",
           "histogram", "line", "multiline", "percent_stacked_bar", "pie",
           "scatter", "stacked_bar"]
