"""Neatelo: messy sheet in, neat report out.

A small pandas + Matplotlib combo library. Give it a messy Excel/CSV
file; it cleans the data, finds the key insights, draws clean charts
and exports a client-ready report.
"""

from .cleaning import clean_dataframe, format_indian
from .report import Report, analyze

__version__ = "0.1.0"
__all__ = ["analyze", "clean_dataframe", "format_indian", "Report", "__version__"]
