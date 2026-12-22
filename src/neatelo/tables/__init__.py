"""Analytical tables (v0.5)."""
from .core import (Table, abc_table, crosstab, data_quality_table, data_table,
                   describe_table, kpi_table, pivot_table, ranking_table,
                   variance_table)

__all__ = ["Table", "data_table", "pivot_table", "crosstab", "ranking_table",
           "describe_table", "data_quality_table", "kpi_table",
           "variance_table", "abc_table"]
