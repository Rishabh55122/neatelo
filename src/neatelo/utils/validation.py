"""One input system: DataFrame, Series, dict, or array-like in."""

from __future__ import annotations

import pandas as pd


class NeateloError(ValueError):
    """Raised with a helpful message when Neatelo input is unusable."""


def to_dataframe(data, *, name: str = "data") -> pd.DataFrame:
    """Convert supported inputs to a DataFrame without mutating the original."""
    if isinstance(data, pd.DataFrame):
        frame = data.copy()
    elif isinstance(data, pd.Series):
        frame = data.to_frame(name=data.name or "value")
    elif isinstance(data, dict):
        frame = pd.DataFrame(data)
    elif isinstance(data, (list, tuple)):
        if data and all(not isinstance(v, (list, tuple, dict)) for v in data):
            frame = pd.DataFrame({"value": list(data)})
        else:
            frame = pd.DataFrame(data)
    else:
        try:
            import numpy as np

            array = np.asarray(data)
        except Exception as exc:  # pragma: no cover
            raise NeateloError(
                f"{name} must be a DataFrame, Series, dict or array-like, "
                f"got {type(data).__name__}."
            ) from exc
        if array.ndim == 1:
            frame = pd.DataFrame({"value": array})
        elif array.ndim == 2:
            frame = pd.DataFrame(array, columns=[f"col_{i+1}" for i in range(array.shape[1])])
        else:
            raise NeateloError(f"{name} array must be 1D or 2D, got {array.ndim}D.")
    if frame.empty:
        raise NeateloError(f"{name} is empty; nothing to analyse.")
    if frame.columns.duplicated().any():
        dupes = sorted({str(c) for c in frame.columns[frame.columns.duplicated()]})
        raise NeateloError(f"{name} has duplicate column name(s): {', '.join(dupes)}.")
    return frame


def require_columns(frame: pd.DataFrame, columns, *, context: str = "") -> None:
    """Raise a helpful error naming missing columns and what exists."""
    wanted = [columns] if isinstance(columns, str) else list(columns)
    missing = [c for c in wanted if c not in frame.columns]
    if missing:
        available = ", ".join(str(c) for c in frame.columns)
        raise NeateloError(
            f"Column(s) not found{(' for ' + context) if context else ''}: "
            f"{', '.join(map(str, missing))}. Available columns: {available}."
        )
