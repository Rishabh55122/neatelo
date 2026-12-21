"""Shared calculation engine. Charts and tables reuse these formulas."""
from .aggregation import aggregate, group_aggregate, percentage_share, top_n
from .growth import absolute_change, cagr, percentage_change
from .statistics import correlation, describe_series, outliers_iqr, z_scores

__all__ = [
    "aggregate", "group_aggregate", "percentage_share", "top_n",
    "absolute_change", "cagr", "percentage_change",
    "correlation", "describe_series", "outliers_iqr", "z_scores",
]
