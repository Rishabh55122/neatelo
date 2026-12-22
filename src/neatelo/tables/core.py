"""Analytical tables (v0.5). One API, like charts: every function
validates input, calculates through neatelo.calculations and returns a
Table with .data, .show(), .to_excel(), .to_csv(), .to_html().
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..calculations import describe_series, group_aggregate, outliers_iqr, percentage_change
from ..cleaning import format_indian
from ..utils.validation import NeateloError, require_columns, to_dataframe


class Table:
    """A calculated table plus its title. .data is a pandas DataFrame."""

    def __init__(self, data: pd.DataFrame, title: str):
        self.data = data
        self.title = title

    def show(self) -> pd.DataFrame:
        """Display in notebooks (returns the DataFrame); print elsewhere."""
        try:
            from IPython.display import display
            display(self.data)
        except Exception:
            print(self.title)
            print(self.data.to_string(index=False))
        return self.data

    def to_excel(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.data.to_excel(path, index=False)
        return path

    def to_csv(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.data.to_csv(path, index=False)
        return path

    def to_html(self, path: str | Path | None = None) -> str:
        html = (f"<h2>{self.title}</h2>"
                + self.data.to_html(index=False, border=0, classes="neatelo-table"))
        if path is not None:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(html, encoding="utf-8")
        return html

    def __repr__(self) -> str:
        return f"Table({self.title!r}, rows={len(self.data)}, cols={len(self.data.columns)})"


def data_table(data, columns=None, *, title=None, sort_by=None,
               ascending=False, top=None) -> Table:
    """Clean data table: pick columns, sort, limit rows."""
    frame = to_dataframe(data)
    if columns:
        require_columns(frame, columns, context="data_table")
        frame = frame[list(columns)]
    if sort_by:
        require_columns(frame, [sort_by], context="data_table")
        frame = frame.sort_values(sort_by, ascending=ascending)
    if top:
        frame = frame.head(top)
    return Table(frame.reset_index(drop=True), title or "Data table")


def pivot_table(data, index, columns, values=None, agg="sum", *,
                title=None, totals=True) -> Table:
    """Pivot: index rows x columns, aggregated values, optional totals."""
    frame = to_dataframe(data)
    require_columns(frame, [index, columns] + ([values] if values else []), context="pivot_table")
    if values:
        pivot = frame.pivot_table(index=index, columns=columns, values=values,
                                  aggfunc=agg, fill_value=0)
    else:
        pivot = frame.pivot_table(index=index, columns=columns, aggfunc="size",
                                  fill_value=0)
    pivot.columns = [str(c) for c in pivot.columns]
    if totals:
        pivot["Total"] = pivot.sum(axis=1)
        pivot.loc["Total"] = pivot.sum(axis=0)
    return Table(pivot.reset_index().rename(columns={"index": index}),
                 title or f"{values or 'Count'} by {index} and {columns}")


def crosstab(data, rows, columns, *, normalize=None, title=None) -> Table:
    """Cross-tabulation of two category columns (counts or %)."""
    frame = to_dataframe(data)
    require_columns(frame, [rows, columns], context="crosstab")
    if normalize not in (None, "row", "column", "all"):
        raise NeateloError("normalize must be None, 'row', 'column' or 'all'.")
    table = pd.crosstab(frame[rows], frame[columns],
                        normalize={"row": "index", "column": "columns",
                                   "all": "all"}.get(normalize, False))
    if normalize:
        table = (table * 100).round(1)
    table.columns = [str(c) for c in table.columns]
    return Table(table.reset_index(), title or f"{rows} x {columns}")


def ranking_table(data, by, column=None, agg="sum", *, title=None, top=10) -> Table:
    """Ranked groups with value, share % and cumulative share %."""
    frame = to_dataframe(data)
    grouped = group_aggregate(frame, by=by, column=column, agg=agg, top=top)
    total = grouped["value"].sum()
    grouped["share_pct"] = (grouped["value"] / total * 100).round(2) if total else 0.0
    grouped["cumulative_pct"] = grouped["share_pct"].cumsum().round(2)
    grouped.insert(0, "rank", range(1, len(grouped) + 1))
    return Table(grouped, title or f"Top {by} by {column or 'count'}")


def describe_table(data, columns=None, *, title=None) -> Table:
    """Statistical summary per numeric column (shared stats engine)."""
    frame = to_dataframe(data)
    if columns:
        require_columns(frame, columns, context="describe_table")
    else:
        columns = [c for c in frame.columns
                   if pd.api.types.is_numeric_dtype(frame[c])]
    if not columns:
        raise NeateloError("describe_table found no numeric columns.")
    rows = []
    for col in columns:
        stats = describe_series(frame[col])
        rows.append({"column": col, **{k: (round(v, 3) if isinstance(v, float) else v)
                                       for k, v in stats.items()}})
    return Table(pd.DataFrame(rows), title or "Statistical summary")


def data_quality_table(data, *, title=None) -> Table:
    """Per-column quality: type, missing, unique, duplicates, outliers."""
    frame = to_dataframe(data)
    rows = []
    for col in frame.columns:
        series = frame[col]
        row = {
            "column": col,
            "type": str(series.dtype),
            "rows": len(series),
            "missing": int(series.isna().sum()),
            "missing_pct": round(series.isna().mean() * 100, 2),
            "unique": int(series.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(series):
            row["outliers"] = outliers_iqr(series)["outlier_count"]
            row["min"] = series.min()
            row["max"] = series.max()
        rows.append(row)
    return Table(pd.DataFrame(rows), title or "Data quality")


def kpi_table(kpis: dict, *, title=None) -> Table:
    """KPI scorecard from {name: value} or {name: (value, target)}.

    With a target, adds target, achievement % and status.
    """
    if not kpis:
        raise NeateloError("kpi_table needs at least one KPI.")
    rows = []
    for name, value in kpis.items():
        if isinstance(value, (tuple, list)):
            actual, target = value
            achievement = (actual / target * 100) if target else None
            rows.append({
                "kpi": name, "value": actual, "target": target,
                "achievement_pct": round(achievement, 1) if achievement is not None else None,
                "status": ("Achieved" if achievement is not None and achievement >= 100
                           else "On track" if achievement is not None and achievement >= 80
                           else "Behind"),
            })
        else:
            rows.append({"kpi": name, "value": value})
    return Table(pd.DataFrame(rows), title or "KPI scorecard")


def variance_table(data, label, actual, target, *, title=None) -> Table:
    """Actual vs target per row: variance, variance % and status."""
    frame = to_dataframe(data)
    require_columns(frame, [label, actual, target], context="variance_table")
    out = frame[[label, actual, target]].copy()
    out["variance"] = out[actual] - out[target]
    out["variance_pct"] = [
        (round(percentage_change(a, t), 1) if percentage_change(a, t) is not None else None)
        for a, t in zip(out[actual], out[target])
    ]
    out["status"] = np.where(out["variance"] >= 0, "Above target", "Below target")
    return Table(out.reset_index(drop=True), title or "Variance analysis")


def abc_table(data, by, column, *, title=None) -> Table:
    """ABC analysis: A = top ~80% of value, B = next ~15%, C = rest."""
    frame = to_dataframe(data)
    grouped = group_aggregate(frame, by=by, column=column, agg="sum")
    total = grouped["value"].sum()
    grouped["share_pct"] = (grouped["value"] / total * 100).round(2) if total else 0.0
    grouped["cumulative_pct"] = grouped["share_pct"].cumsum().round(2)
    grouped["class"] = np.where(grouped["cumulative_pct"] <= 80, "A",
                                np.where(grouped["cumulative_pct"] <= 95, "B", "C"))
    # The item that crosses 80% still belongs to A.
    if len(grouped) and (grouped["class"] == "B").any():
        first_b = grouped.index[grouped["class"] == "B"][0]
        grouped.loc[first_b, "class"] = "A"
    return Table(grouped, title or f"ABC analysis: {by} by {column}")
