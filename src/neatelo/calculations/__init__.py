"""Shared calculation engine. Charts and tables reuse these formulas."""
from .aggregation import aggregate, group_aggregate, percentage_share, top_n
from .kpis import (average_order_value, churn_rate,
                   customer_acquisition_cost, conversion_rate, gross_margin,
                   retention_rate, target_achievement)
from .growth import absolute_change, cagr, percentage_change
from .statistics import correlation, describe_series, outliers_iqr, z_scores

__all__ = [
    "aggregate", "group_aggregate", "percentage_share", "top_n",
    "absolute_change", "cagr", "percentage_change",
    "correlation", "describe_series", "outliers_iqr", "z_scores",
    "conversion_rate", "retention_rate", "churn_rate", "average_order_value",
    "customer_acquisition_cost", "target_achievement", "gross_margin",
]
