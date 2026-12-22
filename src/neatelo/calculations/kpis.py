"""Business KPI formulas. Every rate guards against zero denominators."""
from __future__ import annotations


def _rate(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator * 100


def conversion_rate(converted: float, total: float) -> float | None:
    """Converted / total x 100. None when total is 0."""
    return _rate(converted, total)


def retention_rate(retained: float, starting: float) -> float | None:
    """Retained / starting x 100. None when starting is 0."""
    return _rate(retained, starting)


def churn_rate(churned: float, starting: float) -> float | None:
    """Churned / starting x 100. None when starting is 0."""
    return _rate(churned, starting)


def average_order_value(revenue: float, orders: float) -> float | None:
    """Revenue / orders. None when orders is 0."""
    if orders == 0:
        return None
    return revenue / orders


def customer_acquisition_cost(spend: float, new_customers: float) -> float | None:
    """Spend / new customers. None when new_customers is 0."""
    if new_customers == 0:
        return None
    return spend / new_customers


def target_achievement(actual: float, target: float) -> float | None:
    """Actual / target x 100. None when target is 0."""
    return _rate(actual, target)


def gross_margin(revenue: float, cost: float) -> float | None:
    """(Revenue - cost) / revenue x 100. None when revenue is 0."""
    if revenue == 0:
        return None
    return (revenue - cost) / revenue * 100
