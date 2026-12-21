"""Core charts (v0.4): the 12 charts analysts use daily.

Every function aggregates through neatelo.calculations, validates input,
and returns a Chart with .show(), .save(path) and .data (the calculated
table behind the chart, so numbers are always checkable).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from ..calculations.aggregation import group_aggregate, percentage_share
from ..cleaning import format_indian
from ..styling.themes import Theme, get_theme
from ..utils.validation import NeateloError, require_columns, to_dataframe


class Chart:
    """A rendered chart plus the calculated data behind it."""

    def __init__(self, figure: Figure, data: pd.DataFrame, title: str):
        self.figure = figure
        self.data = data
        self.title = title

    def show(self) -> None:
        """Display the chart (notebook-safe: Colab/Jupyter render it inline)."""
        try:
            from IPython.display import display
            display(self.figure)
        except Exception:
            plt.show()

    def _repr_png_(self):
        """Let notebooks render the chart when it is a cell's last expression."""
        import io
        buffer = io.BytesIO()
        self.figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
        return buffer.getvalue()

    def save(self, path: str | Path, dpi: int = 170) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")
        return path

    def close(self) -> None:
        plt.close(self.figure)

    def __repr__(self) -> str:
        return f"<Neatelo Chart: {self.title}>"


def _new_fig(theme: Theme, title: str, figsize=(8, 4.6)):
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor(theme.background)
    ax.set_facecolor(theme.background)
    ax.tick_params(colors=theme.text)
    for label in (ax.xaxis.label, ax.yaxis.label):
        label.set_color(theme.text)
    ax.spines[["top", "right"]].set_visible(False)
    for spine in ax.spines.values():
        spine.set_color(theme.grid)
    ax.set_title(title, fontsize=13, weight="bold", loc="left", color=theme.text)
    return fig, ax


def _finish(fig, ax, theme: Theme, axis="y"):
    ax.grid(axis=axis, color=theme.grid, linewidth=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def _labels(ax, bars, theme, fmt=format_indian):
    ax.bar_label(bars, labels=[fmt(v) for v in bars.datavalues],
                 padding=3, fontsize=9, color=theme.text)


def bar(data, x: str, y: str | None = None, agg: str = "sum", *,
        title: str | None = None, theme: str = "light", sort: str = "descending",
        top: int | None = None, show_values: bool = True) -> Chart:
    """Vertical bar: aggregate y by category x (count rows if y is None)."""
    t = get_theme(theme)
    grouped = group_aggregate(data, x, y, "count" if y is None else agg,
                              sort=sort, top=top)
    value = "count" if y is None else "value"
    title = title or f"{y or 'Rows'} by {x}"
    fig, ax = _new_fig(t, title)
    bars = ax.bar(grouped[x].astype(str), grouped[value], color=t.palette[0])
    if show_values:
        _labels(ax, bars, t)
    ax.set_xlabel(x); ax.set_ylabel(y or "Rows")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    return Chart(_finish(fig, ax, t), grouped, title)


def barh(data, x: str, y: str | None = None, agg: str = "sum", *,
         title: str | None = None, theme: str = "light", sort: str = "descending",
         top: int | None = None, show_values: bool = True) -> Chart:
    """Horizontal bar: best for long category labels / rankings."""
    t = get_theme(theme)
    grouped = group_aggregate(data, x, y, "count" if y is None else agg,
                              sort="ascending" if sort == "descending" else "descending",
                              top=top)
    value = "count" if y is None else "value"
    title = title or f"{y or 'Rows'} by {x}"
    fig, ax = _new_fig(t, title)
    bars = ax.barh(grouped[x].astype(str), grouped[value], color=t.palette[0])
    if show_values:
        _labels(ax, bars, t)
    ax.set_xlabel(y or "Rows"); ax.margins(x=0.15)
    return Chart(_finish(fig, ax, t, axis="x"), grouped, title)


def _pivot(data, x, y, hue, agg):
    frame = to_dataframe(data)
    require_columns(frame, [x, hue] + ([y] if y else []), context="chart")
    grouped = group_aggregate(frame, [x, hue], y, "count" if y is None else agg, sort=None)
    value = "count" if y is None else "value"
    return grouped.pivot(index=x, columns=hue, values=value).fillna(0)


def clustered_bar(data, x: str, y: str | None, hue: str, agg: str = "sum", *,
                  title: str | None = None, theme: str = "light") -> Chart:
    """Side-by-side bars: compare hue groups within each x category."""
    t = get_theme(theme)
    table = _pivot(data, x, y, hue, agg)
    title = title or f"{y or 'Rows'} by {x} and {hue}"
    fig, ax = _new_fig(t, title)
    positions = np.arange(len(table))
    width = 0.8 / max(len(table.columns), 1)
    for i, col in enumerate(table.columns):
        ax.bar(positions + i * width, table[col], width=width,
               label=str(col), color=t.palette[i % len(t.palette)])
    ax.set_xticks(positions + width * (len(table.columns) - 1) / 2)
    ax.set_xticklabels(table.index.astype(str), rotation=30, ha="right")
    ax.set_xlabel(x); ax.set_ylabel(y or "Rows"); ax.legend(frameon=False)
    return Chart(_finish(fig, ax, t), table.reset_index(), title)


def stacked_bar(data, x: str, y: str | None, hue: str, agg: str = "sum", *,
                title: str | None = None, theme: str = "light",
                percent: bool = False) -> Chart:
    """Stacked bars; percent=True makes each bar total 100%."""
    t = get_theme(theme)
    table = _pivot(data, x, y, hue, agg)
    if percent:
        totals = table.sum(axis=1).replace(0, np.nan)
        table = table.div(totals, axis=0).fillna(0) * 100
    title = title or (f"{y or 'Rows'} share by {x}" if percent
                      else f"{y or 'Rows'} by {x} and {hue}")
    fig, ax = _new_fig(t, title)
    bottom = np.zeros(len(table))
    for i, col in enumerate(table.columns):
        ax.bar(table.index.astype(str), table[col], bottom=bottom,
               label=str(col), color=t.palette[i % len(t.palette)])
        bottom = bottom + table[col].to_numpy()
    ax.set_xlabel(x)
    ax.set_ylabel("% share" if percent else (y or "Rows"))
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    ax.legend(frameon=False)
    return Chart(_finish(fig, ax, t), table.reset_index(), title)


def percent_stacked_bar(data, x: str, y: str | None, hue: str, agg: str = "sum",
                        **kwargs) -> Chart:
    """100% stacked bar: composition comparison across categories."""
    return stacked_bar(data, x, y, hue, agg, percent=True, **kwargs)


def _time_series(data, x, y, agg, freq):
    frame = to_dataframe(data)
    require_columns(frame, [x] + ([y] if y else []), context="time chart")
    frame[x] = pd.to_datetime(frame[x], errors="coerce")
    frame = frame.dropna(subset=[x]).sort_values(x)
    if frame.empty:
        raise NeateloError(f"No valid dates in '{x}'.")
    if freq:
        try:
            series = frame.set_index(x)[y].resample(freq).agg(agg) if y else \
                frame.set_index(x).resample(freq).size()
        except ValueError:  # pandas < 2.2: ME -> M
            legacy = freq.replace("ME", "M").replace("QE", "Q").replace("YE", "Y")
            series = frame.set_index(x)[y].resample(legacy).agg(agg) if y else \
                frame.set_index(x).resample(legacy).size()
        return series.rename("value").reset_index().rename(columns={x: x})
    return group_aggregate(frame, x, y, "count" if y is None else agg, sort=None) \
        .rename(columns={"value": "value", "count": "value"})


def line(data, x: str, y: str | None = None, agg: str = "sum", *,
         freq: str | None = None, moving_average: int | None = None,
         title: str | None = None, theme: str = "light") -> Chart:
    """Trend line over time; freq like 'D','W','ME'; optional moving average."""
    t = get_theme(theme)
    series = _time_series(data, x, y, agg, freq)
    title = title or f"{y or 'Rows'} over time"
    fig, ax = _new_fig(t, title)
    ax.plot(series[x], series["value"], color=t.palette[0], linewidth=2.4,
            marker="o", markersize=4, label=y or "Rows")
    if moving_average:
        series["moving_average"] = series["value"].rolling(moving_average).mean()
        ax.plot(series[x], series["moving_average"], color=t.palette[1],
                linewidth=2, linestyle="--", label=f"{moving_average}-period average")
        ax.legend(frameon=False)
    ax.set_xlabel(x); ax.set_ylabel(y or "Rows")
    fig.autofmt_xdate(rotation=30)
    return Chart(_finish(fig, ax, t), series, title)


def multiline(data, x: str, y: str, hue: str, agg: str = "sum", *,
              freq: str | None = None, title: str | None = None,
              theme: str = "light") -> Chart:
    """One line per hue group over time."""
    t = get_theme(theme)
    frame = to_dataframe(data)
    require_columns(frame, [x, y, hue], context="multiline")
    title = title or f"{y} over time by {hue}"
    fig, ax = _new_fig(t, title)
    tables = []
    for i, (group, part) in enumerate(frame.groupby(hue)):
        series = _time_series(part, x, y, agg, freq)
        series[hue] = group
        tables.append(series)
        ax.plot(series[x], series["value"], linewidth=2.2, marker="o",
                markersize=3, label=str(group), color=t.palette[i % len(t.palette)])
    ax.set_xlabel(x); ax.set_ylabel(y); ax.legend(frameon=False)
    fig.autofmt_xdate(rotation=30)
    return Chart(_finish(fig, ax, t), pd.concat(tables, ignore_index=True), title)


def area(data, x: str, y: str | None = None, agg: str = "sum", *,
         freq: str | None = None, cumulative: bool = False,
         title: str | None = None, theme: str = "light") -> Chart:
    """Area trend; cumulative=True shows running total."""
    t = get_theme(theme)
    series = _time_series(data, x, y, agg, freq)
    if cumulative:
        series["value"] = series["value"].cumsum()
    title = title or f"{'Cumulative ' if cumulative else ''}{y or 'Rows'} over time"
    fig, ax = _new_fig(t, title)
    ax.fill_between(series[x], series["value"], color=t.palette[0], alpha=0.25)
    ax.plot(series[x], series["value"], color=t.palette[0], linewidth=2.2)
    ax.set_xlabel(x); ax.set_ylabel(y or "Rows")
    fig.autofmt_xdate(rotation=30)
    return Chart(_finish(fig, ax, t), series, title)


def pie(data, x: str, y: str | None = None, agg: str = "sum", *,
        title: str | None = None, theme: str = "light", top: int = 8) -> Chart:
    """Pie of category shares; small slices grouped as 'Other' beyond top."""
    return _pie(data, x, y, agg, title=title, theme=theme, top=top, donut=False)


def donut(data, x: str, y: str | None = None, agg: str = "sum", *,
          title: str | None = None, theme: str = "light", top: int = 8) -> Chart:
    """Donut with total KPI in the centre."""
    return _pie(data, x, y, agg, title=title, theme=theme, top=top, donut=True)


def _pie(data, x, y, agg, *, title, theme, top, donut):
    t = get_theme(theme)
    grouped = group_aggregate(data, x, y, "count" if y is None else agg)
    value = "count" if y is None else "value"
    if len(grouped) > top:
        other = grouped.iloc[top:][value].sum()
        grouped = pd.concat([grouped.head(top),
                             pd.DataFrame([{x: "Other", value: other}])],
                            ignore_index=True)
    if (grouped[value] < 0).any():
        raise NeateloError("Pie/donut needs non-negative values.")
    grouped["share_pct"] = percentage_share(grouped[value])
    title = title or f"{y or 'Rows'} share by {x}"
    fig, ax = _new_fig(t, title, figsize=(7, 5))
    ax.pie(grouped[value], labels=grouped[x].astype(str),
           autopct=lambda p: f"{p:.1f}%" if p >= 3 else "",
           colors=[t.palette[i % len(t.palette)] for i in range(len(grouped))],
           wedgeprops={"width": 0.45, "edgecolor": t.background} if donut else
                      {"edgecolor": t.background},
           textprops={"color": t.text, "fontsize": 10})
    if donut:
        ax.text(0, 0, format_indian(grouped[value].sum()), ha="center",
                va="center", fontsize=16, weight="bold", color=t.text)
    fig.tight_layout()
    return Chart(fig, grouped, title)


def scatter(data, x: str, y: str, hue: str | None = None, *,
            trendline: bool = True, title: str | None = None,
            theme: str = "light") -> Chart:
    """Scatter with optional regression line; correlation in chart data."""
    from ..calculations.statistics import correlation

    t = get_theme(theme)
    frame = to_dataframe(data)
    require_columns(frame, [x, y] + ([hue] if hue else []), context="scatter")
    frame = frame[[x, y] + ([hue] if hue else [])].copy()
    frame[x] = pd.to_numeric(frame[x], errors="coerce")
    frame[y] = pd.to_numeric(frame[y], errors="coerce")
    frame = frame.dropna(subset=[x, y])
    if frame.empty:
        raise NeateloError(f"No numeric pairs in '{x}'/'{y}'.")
    corr = correlation(frame, x, y)
    title = title or f"{y} vs {x}"
    fig, ax = _new_fig(t, title)
    if hue:
        for i, (group, part) in enumerate(frame.groupby(hue)):
            ax.scatter(part[x], part[y], label=str(group), alpha=0.75,
                       color=t.palette[i % len(t.palette)])
        ax.legend(frameon=False)
    else:
        ax.scatter(frame[x], frame[y], alpha=0.75, color=t.palette[0])
    if trendline and len(frame) >= 3 and frame[x].nunique() > 1:
        slope, intercept = np.polyfit(frame[x], frame[y], 1)
        xs = np.linspace(frame[x].min(), frame[x].max(), 50)
        ax.plot(xs, slope * xs + intercept, color=t.palette[1],
                linestyle="--", linewidth=2,
                label=f"Trend (r={corr:.2f})" if corr is not None else "Trend")
        ax.legend(frameon=False)
    ax.set_xlabel(x); ax.set_ylabel(y)
    frame.attrs["correlation"] = corr
    return Chart(_finish(fig, ax, t), frame, title)


def histogram(data, x: str, bins: int | str = "auto", *,
              title: str | None = None, theme: str = "light") -> Chart:
    """Distribution histogram; chart data holds bin counts."""
    t = get_theme(theme)
    frame = to_dataframe(data)
    require_columns(frame, x, context="histogram")
    values = pd.to_numeric(frame[x], errors="coerce").dropna()
    if values.empty:
        raise NeateloError(f"No numeric values in '{x}'.")
    title = title or f"Distribution of {x}"
    fig, ax = _new_fig(t, title)
    counts, edges, _ = ax.hist(values, bins=bins, color=t.palette[2],
                               edgecolor=t.background)
    ax.set_xlabel(x); ax.set_ylabel("Rows")
    table = pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:],
                          "count": counts.astype(int)})
    table["share_pct"] = percentage_share(table["count"])
    return Chart(_finish(fig, ax, t), table, title)
