"""Aggregation: the one place group-by maths lives."""

from __future__ import annotations

import pandas as pd

from ..utils.validation import NeateloError, require_columns, to_dataframe

AGGREGATIONS = ("sum", "mean", "median", "count", "nunique", "min", "max", "std", "var")


def _check_agg(agg: str) -> str:
    agg = str(agg).lower()
    if agg not in AGGREGATIONS:
        raise NeateloError(
            f"Unknown aggregation '{agg}'. Use one of: {', '.join(AGGREGATIONS)}."
        )
    return agg


def aggregate(data, column: str, agg: str = "sum") -> float:
    """Aggregate one column: aggregate(df, 'Revenue', 'sum')."""
    frame = to_dataframe(data)
    require_columns(frame, column, context="aggregate")
    return float(getattr(frame[column], _check_agg(agg))())


def group_aggregate(data, by, column: str | None = None, agg: str = "sum",
                    sort: str | None = "descending", top: int | None = None) -> pd.DataFrame:
    """Group rows and aggregate: one row per group, ready for charts/tables.

    group_aggregate(df, by='Product', column='Revenue', agg='sum')
    With column=None and agg='count', counts rows per group.
    """
    frame = to_dataframe(data)
    by_cols = [by] if isinstance(by, str) else list(by)
    require_columns(frame, by_cols + ([column] if column else []), context="group_aggregate")
    agg = _check_agg(agg)
    if column is None:
        if agg != "count":
            raise NeateloError("column=None only supports agg='count' (rows per group).")
        result = frame.groupby(by_cols, dropna=True).size().reset_index(name="count")
        value_col = "count"
    else:
        result = (frame.groupby(by_cols, dropna=True)[column]
                  .agg(agg).reset_index().rename(columns={column: "value"}))
        value_col = "value"
    if sort in ("descending", "desc"):
        result = result.sort_values(value_col, ascending=False)
    elif sort in ("ascending", "asc"):
        result = result.sort_values(value_col, ascending=True)
    elif sort is not None:
        raise NeateloError("sort must be 'descending', 'ascending' or None.")
    if top is not None:
        result = result.head(top) if sort != "ascending" else result.tail(top)
    return result.reset_index(drop=True)


def percentage_share(values) -> pd.Series:
    """Each value as % of total. Zero total -> all zeros (never NaN/inf)."""
    series = pd.Series(values, dtype="float64")
    total = series.sum()
    if total == 0:
        return pd.Series(0.0, index=series.index)
    return series / total * 100


def top_n(data, by, column: str, n: int = 10, agg: str = "sum",
          ascending: bool = False) -> pd.DataFrame:
    """Top (or bottom) N groups by aggregated value, with % share."""
    result = group_aggregate(data, by, column, agg,
                             sort="ascending" if ascending else "descending")
    result["share_pct"] = percentage_share(result["value"])
    return result.head(n).reset_index(drop=True)
