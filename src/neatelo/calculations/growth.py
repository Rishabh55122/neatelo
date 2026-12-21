"""Growth maths with safe zero/negative denominator handling."""

from __future__ import annotations

from ..utils.validation import NeateloError


def absolute_change(current: float, previous: float) -> float:
    return float(current) - float(previous)


def percentage_change(current: float, previous: float) -> float | None:
    """((current-previous)/abs(previous))*100. None when previous is 0."""
    if previous == 0:
        return None
    return (float(current) - float(previous)) / abs(float(previous)) * 100


def cagr(beginning: float, ending: float, years: float) -> float | None:
    """Compound annual growth rate %. None for non-positive inputs."""
    if beginning <= 0 or ending < 0 or years <= 0:
        return None
    if ending == 0:
        return -100.0
    return ((ending / beginning) ** (1 / years) - 1) * 100
