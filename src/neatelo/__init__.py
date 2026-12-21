"""Neatelo: messy sheet in, neat report out.

A small pandas + Matplotlib combo library. Give it a messy Excel/CSV
file; it cleans the data, finds the key insights, draws clean charts
and exports a client-ready report.
"""

from . import calculations as calc
from .charts import (Chart, area, bar, barh, clustered_bar, donut, histogram,
                     line, multiline, percent_stacked_bar, pie, scatter,
                     stacked_bar)
from .cleaning import clean_dataframe, format_indian
from .utils.validation import NeateloError
from .report import Report, analyze

__version__ = "0.4.0"
__all__ = ["analyze", "clean_dataframe", "format_indian", "Report", "calc",
           "NeateloError", "Chart", "bar", "barh", "clustered_bar",
           "stacked_bar", "percent_stacked_bar", "line", "multiline", "area",
           "pie", "donut", "scatter", "histogram", "__version__"]
