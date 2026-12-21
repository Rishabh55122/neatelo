"""Messy-sheet cleaning: the pandas half of Neatelo."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

MISSING_WORDS = {"", "na", "n/a", "null", "none", "nan", "-", "--", "?", "unknown"}
CURRENCY_RE = re.compile(r"(?i)(?:₹|rs\.?|inr|\$|€|£)")
DATE_HINTS = ("date", "time", "day", "month", "year", "dob", "created", "updated")
# Year-first (ISO-style) dates must never go through day-first parsing:
# 2026-12-07 is 7 December, not 12 July.
ISO_DATE_RE = re.compile(
    r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})"
    r"([ T]\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?$"
)


@dataclass
class CleaningResult:
    data: pd.DataFrame
    log: list[str] = field(default_factory=list)


def format_indian(value: float) -> str:
    """Format a number with Indian digit grouping: 125000 -> '1,25,000'."""
    if pd.isna(value):
        return "-"
    sign = "-" if value < 0 else ""
    value = abs(float(value))
    if value == int(value):
        whole, frac = str(int(value)), ""
    else:
        whole, frac = f"{value:.2f}".split(".")
        frac = "." + frac.rstrip("0")
        if frac == ".":
            frac = ""
    if len(whole) <= 3:
        return f"{sign}{whole}{frac}"
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return f"{sign}{','.join(parts + [tail])}{frac}"


def _is_text(series: pd.Series) -> bool:
    return not (
        pd.api.types.is_numeric_dtype(series)
        or pd.api.types.is_datetime64_any_dtype(series)
        or pd.api.types.is_bool_dtype(series)
    )


def _clean_column_names(df: pd.DataFrame, log: list[str]) -> pd.DataFrame:
    names: list[str] = []
    seen: dict[str, int] = {}
    changed = False
    for i, col in enumerate(df.columns):
        name = re.sub(r"\s+", " ", str(col)).strip()
        if not name or name.lower().startswith("unnamed"):
            name = f"column_{i + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 1
        if name != str(col):
            changed = True
        names.append(name)
    df.columns = names
    if changed:
        log.append("Tidied column names (trimmed spaces, renamed blanks/duplicates).")
    return df


def _parse_number(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = CURRENCY_RE.sub("", text)
    text = text.replace(",", "").replace(" ", "").rstrip("%")
    try:
        number = float(text)
    except ValueError:
        return None
    return -number if negative else number


def _try_numeric(series: pd.Series) -> pd.Series | None:
    """Return a numeric series if >=80% of non-missing values parse as numbers."""
    non_missing = series.dropna()
    if non_missing.empty:
        return None
    parsed = non_missing.map(_parse_number)
    if parsed.notna().mean() < 0.8:
        return None
    # A column of pure years/ids still parses; that is fine, it stays numeric.
    result = series.map(lambda v: _parse_number(v) if pd.notna(v) else None)
    return pd.to_numeric(result, errors="coerce")


def _try_dates(series: pd.Series, column: str) -> pd.Series | None:
    non_missing = series.dropna().astype(str)
    if non_missing.empty:
        return None
    # Require a date-like separator so plain numbers/years are not converted.
    with_sep = non_missing.str.contains(r"[-/.]", regex=True).mean()
    hinted = any(hint in column.lower() for hint in DATE_HINTS)
    if with_sep < 0.8 and not hinted:
        return None
    parsed = pd.to_datetime(series, errors="coerce", dayfirst=True, format="mixed")
    # Re-parse year-first values explicitly so the result does not depend on
    # how a given pandas version applies dayfirst to ISO-style dates.
    iso_values = series.map(
        lambda v: ISO_DATE_RE.match(v.strip()) if isinstance(v, str) else None
    )
    iso_mask = iso_values.notna()
    if iso_mask.any():
        normalised = iso_values[iso_mask].map(
            lambda m: (
                f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
                f"{m.group(4) or ''}"
            )
        )
        parsed.loc[iso_mask] = pd.to_datetime(
            normalised, errors="coerce", format="ISO8601"
        )
    present = series.notna()
    if parsed[present].notna().sum() == 0:
        return None
    if parsed[present].notna().mean() < 0.8:
        return None
    return parsed


SYNONYMS = {
    ("gender", "sex"): {"f": "Female", "female": "Female", "m": "Male", "male": "Male",
                        "other": "Other", "other/na": "Other"},
    ("win", "result", "outcome"): {"y": "Yes", "yes": "Yes", "won": "Yes", "w": "Yes",
                                   "true": "Yes", "1": "Yes", "n": "No", "no": "No",
                                   "lost": "No", "l": "No", "false": "No", "0": "No",
                                   "draw": "Draw", "drawn": "Draw", "tie": "Draw"},
}


def _normalise_categories(data: pd.DataFrame, log: list[str]) -> pd.DataFrame:
    """Merge case variants (CRICKET/Cricket) and known synonyms (F/Female)."""
    for col in data.columns:
        if not _is_text(data[col]) or data[col].nunique(dropna=True) > 60:
            continue
        values = data[col].dropna().astype(str)
        if values.empty or float(values.str.len().mean()) > 40:
            continue
        synonyms: dict[str, str] = {}
        for hints, mapping in SYNONYMS.items():
            if any(hint in col.lower() for hint in hints):
                synonyms = mapping
        canonical: dict[str, str] = {}
        for key, group in values.groupby(values.str.casefold()):
            canonical[key] = synonyms.get(key, group.value_counts().index[0])
        changed = 0
        example: tuple[str, str] | None = None
        def fix(v):
            nonlocal changed, example
            if not isinstance(v, str):
                return v
            new = canonical.get(v.casefold(), v)
            if new != v:
                changed += 1
                if example is None:
                    example = (v, new)
            return new
        data[col] = data[col].map(fix)
        if changed and example is not None:
            log.append(f"Merged {changed} spelling/case variant(s) in '{col}' "
                       f"(e.g. '{example[0]}' counted as '{example[1]}').")
    return data


def clean_dataframe(df: pd.DataFrame) -> CleaningResult:
    """Clean a messy DataFrame and return it with a human-readable log."""
    log: list[str] = []
    data = df.copy()
    raw_rows, raw_cols = data.shape

    data = _clean_column_names(data, log)

    for col in data.columns:
        if _is_text(data[col]):
            cleaned = data[col].map(
                lambda v: re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v
            )
            cleaned = cleaned.map(
                lambda v: None
                if isinstance(v, str) and v.strip().lower() in MISSING_WORDS
                else v
            )
            data[col] = cleaned

    data = data.dropna(axis=0, how="all").dropna(axis=1, how="all")
    if data.shape[0] < raw_rows:
        log.append(f"Removed {raw_rows - data.shape[0]} fully empty row(s).")
    if data.shape[1] < raw_cols:
        log.append(f"Removed {raw_cols - data.shape[1]} fully empty column(s).")

    for col in data.columns:
        if _is_text(data[col]):
            numeric = _try_numeric(data[col])
            if numeric is not None:
                had_currency = (
                    data[col].dropna().astype(str).str.contains(CURRENCY_RE).any()
                )
                data[col] = numeric
                note = " (currency symbols/commas removed)" if had_currency else ""
                log.append(f"Converted '{col}' to numbers{note}.")
                continue
            dates = _try_dates(data[col], col)
            if dates is not None:
                data[col] = dates
                log.append(
                    f"Converted '{col}' to dates "
                    "(ISO YYYY-MM-DD kept year-first; other dates day-first, "
                    "e.g. DD-MM-YYYY)."
                )

    data = _normalise_categories(data, log)

    before = len(data)
    data = data.drop_duplicates().reset_index(drop=True)
    if len(data) < before:
        log.append(f"Removed {before - len(data)} duplicate row(s).")

    if not log:
        log.append("No cleaning was needed; the data was already tidy.")
    return CleaningResult(data=data, log=log)
