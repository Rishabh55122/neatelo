"""Neatelo: messy sheet in, neat report out.

A small pandas + Matplotlib combo library. Give it a messy Excel/CSV
file; it cleans the data, finds the key insights, draws clean charts
and exports a client-ready report.
"""

from . import calculations as calc
from .charts import (boxplot, violin, density, correlation_heatmap, pairplot, bubble, lollipop, dumbbell, dotplot, pareto, funnel, gauge, bullet, waterfall, combo, radar, sparkline, calendar_heatmap, Chart, area, bar, barh, clustered_bar, donut, histogram,
                     line, multiline, percent_stacked_bar, pie, scatter,
                     stacked_bar)
from .cleaning import clean_dataframe, format_indian
from .utils.validation import NeateloError
from .report import Report, analyze
from .tables import (Table, abc_table, crosstab, data_quality_table,
                     data_table, describe_table, kpi_table, pivot_table,
                     ranking_table, variance_table)

__version__ = "0.6.0"
__all__ = ["analyze", "clean_dataframe", "format_indian", "Report", "calc",
           "NeateloError", "Chart", "bar", "barh", "clustered_bar",
           "stacked_bar", "percent_stacked_bar", "line", "multiline", "area",
           "pie", "donut", "scatter", "histogram", "Table", "data_table",
           "pivot_table", "crosstab", "ranking_table", "describe_table",
           "data_quality_table", "kpi_table", "variance_table", "abc_table",
           'boxplot', 'violin', 'density', 'correlation_heatmap', 'pairplot', 'bubble', 'lollipop', 'dumbbell', 'dotplot', 'pareto', 'funnel', 'gauge', 'bullet', 'waterfall', 'combo', 'radar', 'sparkline', 'calendar_heatmap', "__version__"]
