"""Descriptive statistics, correlation, outliers — no scipy needed."""

from __future__ import annotations

import pandas as pd

from ..utils.validation import NeateloError, require_columns, to_dataframe

METHODS = ("pearson", "spearman", "kendall")


def describe_series(values) -> dict:
    """Count/mean/median/mode/std/var/min/max/quartiles/IQR/skew/kurtosis."""
    s = pd.Series(values, dtype="float64").dropna()
    if s.empty:
        raise NeateloError("No numeric values to describe.")
    q1, median, q3 = s.quantile([0.25, 0.5, 0.75])
    modes = s.mode()
    return {
        "count": int(s.count()), "mean": float(s.mean()), "median": float(median),
        "mode": float(modes.iloc[0]) if not modes.empty else None,
        "std": float(s.std()) if len(s) > 1 else 0.0,
        "variance": float(s.var()) if len(s) > 1 else 0.0,
        "min": float(s.min()), "max": float(s.max()),
        "q1": float(q1), "q2": float(median), "q3": float(q3),
        "iqr": float(q3 - q1),
        "skewness": float(s.skew()) if len(s) > 2 else 0.0,
        "kurtosis": float(s.kurt()) if len(s) > 3 else 0.0,
    }


def correlation(data, x: str, y: str, method: str = "pearson") -> float | None:
    """Correlation between two columns, always within [-1, 1] or None."""
    frame = to_dataframe(data)
    require_columns(frame, [x, y], context="correlation")
    if method not in METHODS:
        raise NeateloError(f"method must be one of: {', '.join(METHODS)}.")
    pair = frame[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(pair) < 3 or pair[x].nunique() < 2 or pair[y].nunique() < 2:
        return None
    value = float(pair[x].corr(pair[y], method=method))
    return max(-1.0, min(1.0, value))


def outliers_iqr(values, factor: float = 1.5) -> dict:
    """IQR outlier summary: bounds and how many values fall outside."""
    s = pd.Series(values, dtype="float64").dropna()
    if s.empty:
        raise NeateloError("No numeric values for outlier check.")
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - factor * iqr, q3 + factor * iqr
    mask = (s < lower) | (s > upper)
    return {"q1": float(q1), "q3": float(q3), "iqr": float(iqr),
            "lower": float(lower), "upper": float(upper),
            "outlier_count": int(mask.sum()),
            "outliers": [float(v) for v in s[mask]]}


def z_scores(values) -> pd.Series:
    """Z-scores; constant series -> zeros instead of NaN."""
    s = pd.Series(values, dtype="float64")
    std = s.std()
    if not std or pd.isna(std):
        return pd.Series(0.0, index=s.index)
    return (s - s.mean()) / std
