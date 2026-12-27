"""Statistical + distribution charts (v0.6). Same API as core charts:
validate, calculate through neatelo.calculations, return Chart with .data.
"""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from ..calculations.aggregation import group_aggregate, percentage_share
from ..calculations.statistics import describe_series
from ..cleaning import format_indian
from ..styling.themes import get_theme
from ..utils.validation import NeateloError, require_columns, to_dataframe
from .core import Chart, _finish, _new_fig

def _num(frame, col):
    require_columns(frame, [col], context="chart")
    s = pd.to_numeric(frame[col], errors="coerce").dropna()
    if s.empty: raise NeateloError(f"Column '{col}' has no numeric values.")
    return s

def _groups(data, x, by):
    frame = to_dataframe(data); require_columns(frame, [x] + ([by] if by else []), context="chart")
    if not by: return frame, [(x, _num(frame, x))]
    out = []
    for name, g in frame.groupby(by, dropna=True):
        s = pd.to_numeric(g[x], errors="coerce").dropna()
        if len(s): out.append((str(name), s))
    if not out: raise NeateloError(f"No numeric values in '{x}' by '{by}'.")
    return frame, out[:12]

def boxplot(data, x, by=None, *, title=None, theme="light"):
    th = get_theme(theme); _, groups = _groups(data, x, by)
    title = title or f"Distribution of {x}" + (f" by {by}" if by else "")
    fig, ax = _new_fig(th, title)
    try:
        bp = ax.boxplot([s for _, s in groups], patch_artist=True, tick_labels=[n for n, _ in groups])
    except TypeError:  # matplotlib < 3.9
        bp = ax.boxplot([s for _, s in groups], patch_artist=True, labels=[n for n, _ in groups])
    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(th.palette[i % len(th.palette)]); patch.set_alpha(0.75)
    ax.set_ylabel(x); plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    rows = [{"group": n, **describe_series(s)} for n, s in groups]
    return Chart(_finish(fig, ax, th), pd.DataFrame(rows), title)

def violin(data, x, by=None, *, title=None, theme="light"):
    th = get_theme(theme); _, groups = _groups(data, x, by)
    title = title or f"Distribution of {x}" + (f" by {by}" if by else "")
    fig, ax = _new_fig(th, title)
    parts = ax.violinplot([s for _, s in groups], showmedians=True)
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(th.palette[i % len(th.palette)]); body.set_alpha(0.7)
    ax.set_xticks(range(1, len(groups) + 1)); ax.set_xticklabels([n for n, _ in groups], rotation=30, ha="right")
    ax.set_ylabel(x)
    rows = [{"group": n, **describe_series(s)} for n, s in groups]
    return Chart(_finish(fig, ax, th), pd.DataFrame(rows), title)

def density(data, x, by=None, *, title=None, theme="light"):
    th = get_theme(theme); _, groups = _groups(data, x, by)
    title = title or f"Density of {x}"
    fig, ax = _new_fig(th, title); rows = []
    for i, (name, s) in enumerate(groups):
        if s.nunique() < 2: continue
        grid = np.linspace(s.min(), s.max(), 200)
        bw = 1.06 * s.std() * len(s) ** -0.2 or 1.0
        dens = np.exp(-0.5 * ((grid[:, None] - s.values[None, :]) / bw) ** 2).mean(axis=1) / (bw * np.sqrt(2 * np.pi))
        ax.plot(grid, dens, color=th.palette[i % len(th.palette)], linewidth=2, label=name)
        ax.fill_between(grid, dens, alpha=0.15, color=th.palette[i % len(th.palette)])
        rows += [{"group": name, "value": v, "density": d} for v, d in zip(grid[::20], dens[::20])]
    if by: ax.legend(frameon=False)
    ax.set_xlabel(x); ax.set_ylabel("Density")
    return Chart(_finish(fig, ax, th), pd.DataFrame(rows), title)

def correlation_heatmap(data, columns=None, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    cols = columns or list(frame.select_dtypes("number").columns)
    if len(cols) < 2: raise NeateloError("correlation_heatmap needs at least 2 numeric columns.")
    require_columns(frame, cols, context="correlation_heatmap")
    corr = frame[cols].apply(pd.to_numeric, errors="coerce").corr()
    title = title or "Correlation heatmap"
    fig, ax = _new_fig(th, title, figsize=(7, 5.5))
    im = ax.imshow(corr.values, cmap="RdYlGn", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=35, ha="right")
    ax.set_yticks(range(len(cols))); ax.set_yticklabels(cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = corr.values[i, j]
            ax.text(j, i, "—" if pd.isna(v) else f"{v:.2f}", ha="center", va="center", fontsize=9)
    fig.colorbar(im, ax=ax, shrink=0.85); fig.tight_layout()
    return Chart(fig, corr.reset_index().rename(columns={"index": "column"}), title)

def pairplot(data, columns=None, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    cols = (columns or list(frame.select_dtypes("number").columns))[:5]
    if len(cols) < 2: raise NeateloError("pairplot needs at least 2 numeric columns.")
    require_columns(frame, cols, context="pairplot")
    num = frame[cols].apply(pd.to_numeric, errors="coerce")
    title = title or "Pair plot"
    fig, axes = plt.subplots(len(cols), len(cols), figsize=(2.2 * len(cols), 2.2 * len(cols)))
    fig.patch.set_facecolor(th.background); fig.suptitle(title, fontsize=13, weight="bold", color=th.text)
    for i, a in enumerate(cols):
        for j, b in enumerate(cols):
            ax = axes[i][j]; ax.set_facecolor(th.background); ax.tick_params(labelsize=7, colors=th.text)
            if i == j: ax.hist(num[a].dropna(), color=th.palette[0], alpha=0.8)
            else: ax.scatter(num[b], num[a], s=8, alpha=0.5, color=th.palette[0])
            if i == len(cols) - 1: ax.set_xlabel(b, fontsize=8, color=th.text)
            if j == 0: ax.set_ylabel(a, fontsize=8, color=th.text)
    fig.tight_layout()
    return Chart(fig, num.corr().reset_index().rename(columns={"index": "column"}), title)

def bubble(data, x, y, size, hue=None, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, y, size] + ([hue] if hue else []), context="bubble")
    d = frame.copy()
    for c in (x, y, size): d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=[x, y, size])
    if d.empty: raise NeateloError("No complete numeric rows for bubble chart.")
    title = title or f"{y} vs {x} (size: {size})"
    fig, ax = _new_fig(th, title)
    sizes = 40 + 400 * (d[size] - d[size].min()) / (d[size].max() - d[size].min() or 1)
    groups = d.groupby(hue, dropna=True) if hue else [(None, d)]
    for i, (name, g) in enumerate(groups):
        ax.scatter(g[x], g[y], s=sizes.loc[g.index], alpha=0.6, label=name, color=th.palette[i % len(th.palette)])
    if hue: ax.legend(frameon=False, title=hue)
    ax.set_xlabel(x); ax.set_ylabel(y)
    return Chart(_finish(fig, ax, th, axis="both"), d[[x, y, size] + ([hue] if hue else [])].reset_index(drop=True), title)

def _cat(data, x, y, agg, top=None):
    frame = to_dataframe(data)
    return group_aggregate(frame, x, y, agg="count" if y is None else agg, top=top).rename(columns={"count":"value"})

def lollipop(data, x, y=None, agg="sum", *, title=None, theme="light", top=12):
    th = get_theme(theme); t = _cat(data, x, y, agg, top)
    title = title or f"{agg} of {y or 'rows'} by {x}"
    fig, ax = _new_fig(th, title)
    ax.hlines(t[x].astype(str), 0, t["value"], color=th.palette[0], linewidth=2)
    ax.scatter(t["value"], t[x].astype(str), s=90, color=th.palette[1])
    for v, n in zip(t["value"], t[x].astype(str)): ax.text(v, n, f" {format_indian(v)}", va="center", color=th.text)
    ax.invert_yaxis(); ax.set_xlabel(y or "rows")
    return Chart(_finish(fig, ax, th, axis="x"), t, title)

def dumbbell(data, x, start, end, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, start, end], context="dumbbell")
    d = frame[[x, start, end]].copy()
    for c in (start, end): d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna().head(15)
    title = title or f"{start} to {end} by {x}"
    fig, ax = _new_fig(th, title)
    ax.hlines(d[x].astype(str), d[start], d[end], color=th.grid, linewidth=3)
    ax.scatter(d[start], d[x].astype(str), s=90, color=th.palette[1], label=start, zorder=3)
    ax.scatter(d[end], d[x].astype(str), s=90, color=th.palette[0], label=end, zorder=3)
    ax.legend(frameon=False); ax.invert_yaxis()
    d["change"] = d[end] - d[start]
    return Chart(_finish(fig, ax, th, axis="x"), d.reset_index(drop=True), title)

def dotplot(data, x, y=None, agg="sum", *, title=None, theme="light", top=12):
    th = get_theme(theme); t = _cat(data, x, y, agg, top)
    title = title or f"{agg} of {y or 'rows'} by {x}"
    fig, ax = _new_fig(th, title)
    ax.scatter(t["value"], t[x].astype(str), s=110, color=th.palette[0])
    for v, n in zip(t["value"], t[x].astype(str)): ax.text(v, n, f" {format_indian(v)}", va="center", color=th.text)
    ax.invert_yaxis(); ax.set_xlabel(y or "rows")
    return Chart(_finish(fig, ax, th, axis="x"), t, title)

def pareto(data, x, y=None, agg="sum", *, title=None, theme="light", top=12):
    th = get_theme(theme); t = _cat(data, x, y, agg, top).copy()
    t["share_pct"] = percentage_share(t["value"]); t["cumulative_pct"] = t["share_pct"].cumsum()
    title = title or f"Pareto: {y or 'rows'} by {x}"
    fig, ax = _new_fig(th, title)
    ax.bar(t[x].astype(str), t["value"], color=th.palette[0], alpha=0.85)
    ax2 = ax.twinx(); ax2.plot(t[x].astype(str), t["cumulative_pct"], color=th.palette[1], marker="o", linewidth=2)
    ax2.axhline(80, color=th.muted, linestyle="--"); ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative %")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right"); ax.set_ylabel(y or "rows")
    return Chart(_finish(fig, ax, th), t, title)

def funnel(data, x, y=None, agg="sum", *, title=None, theme="light"):
    th = get_theme(theme); t = _cat(data, x, y, agg)
    t = t.sort_values("value", ascending=False).reset_index(drop=True)
    t["conversion_pct"] = 100 * t["value"] / t["value"].iloc[0] if len(t) and t["value"].iloc[0] else 0
    title = title or "Funnel"
    fig, ax = _new_fig(th, title)
    widths = t["value"] / (t["value"].max() or 1)
    for i, (name, w, v, c) in enumerate(zip(t[x].astype(str), widths, t["value"], t["conversion_pct"])):
        ax.barh(i, w, height=0.62, color=th.palette[i % len(th.palette)], alpha=0.9)
        ax.text(w + 0.02, i, f"{name}: {format_indian(v)} ({c:.1f}%)", va="center", color=th.text)
    ax.set_xlim(0, 1.45); ax.set_yticks([]); ax.invert_yaxis(); ax.set_xlabel("Share of first stage")
    return Chart(_finish(fig, ax, th, axis="x"), t, title)

def gauge(value, target, *, label="Value", title=None, theme="light"):
    th = get_theme(theme)
    if target == 0: raise NeateloError("gauge target cannot be zero.")
    pct = 100 * value / target
    title = title or label
    fig, ax = _new_fig(th, title, figsize=(6, 3.6))
    ax.barh([0], [100], height=0.42, color=th.grid)
    ax.barh([0], [min(pct, 100)], height=0.42, color=th.palette[0])
    ax.set_xlim(0, 100); ax.set_yticks([]); ax.set_xlabel("% of target")
    ax.text(50, 0.55, f"{format_indian(value)} / {format_indian(target)}  ({pct:.1f}%)", ha="center", fontsize=14, weight="bold", color=th.text)
    data = pd.DataFrame([{"label": label, "value": value, "target": target, "pct": pct}])
    return Chart(_finish(fig, ax, th, axis="x"), data, title)

def bullet(data, x, actual, target, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, actual, target], context="bullet")
    d = frame[[x, actual, target]].copy()
    for c in (actual, target): d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna().head(12); d["pct"] = 100 * d[actual] / d[target].replace(0, np.nan)
    title = title or f"{actual} vs {target}"
    fig, ax = _new_fig(th, title)
    ax.barh(d[x].astype(str), d[target], height=0.5, color=th.grid, label=target)
    ax.barh(d[x].astype(str), d[actual], height=0.32, color=th.palette[0], label=actual)
    ax.legend(frameon=False); ax.invert_yaxis()
    return Chart(_finish(fig, ax, th, axis="x"), d.reset_index(drop=True), title)

def waterfall(data, x, y, *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, y], context="waterfall")
    d = frame[[x, y]].copy(); d[y] = pd.to_numeric(d[y], errors="coerce"); d = d.dropna().head(15).reset_index(drop=True)
    d["cumulative"] = d[y].cumsum(); d["start"] = d["cumulative"] - d[y]
    title = title or f"Waterfall: {y}"
    fig, ax = _new_fig(th, title)
    colors = [th.palette[0] if v >= 0 else th.palette[1] for v in d[y]]
    ax.bar(d[x].astype(str), d[y], bottom=d["start"], color=colors, alpha=0.9)
    for i in range(len(d) - 1):
        ax.plot([i, i + 1], [d["cumulative"].iloc[i]] * 2, color=th.muted, linestyle="--", linewidth=1)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right"); ax.set_ylabel(y)
    return Chart(_finish(fig, ax, th), d, title)

def combo(data, x, bar_y, line_y, agg="sum", *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, bar_y, line_y], context="combo")
    b = group_aggregate(frame, x, bar_y, agg=agg, sort=None)
    l = group_aggregate(frame, x, line_y, agg=agg, sort=None)
    t = b.merge(l, on=x, suffixes=("_bar", "_line"))
    title = title or f"{bar_y} and {line_y} by {x}"
    fig, ax = _new_fig(th, title)
    ax.bar(t[x].astype(str), t["value_bar"], color=th.palette[0], alpha=0.8, label=bar_y)
    ax2 = ax.twinx(); ax2.plot(t[x].astype(str), t["value_line"], color=th.palette[1], marker="o", linewidth=2, label=line_y)
    ax.set_ylabel(bar_y); ax2.set_ylabel(line_y)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    return Chart(_finish(fig, ax, th), t, title)

def radar(data, x, y, hue=None, agg="mean", *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x, y] + ([hue] if hue else []), context="radar")
    if hue:
        t = frame.groupby([hue, x], dropna=True)[y].agg(agg).reset_index()
        cats = list(dict.fromkeys(t[x].astype(str)))[:10]
        series = [(str(h), [t[(t[hue].astype(str) == str(h)) & (t[x].astype(str) == c)][y].mean() for c in cats]) for h in dict.fromkeys(t[hue].astype(str))]
    else:
        t = group_aggregate(frame, x, y, agg=agg, sort=None).head(10)
        cats = list(t[x].astype(str)); series = [(y, list(t["value"]))]
    if len(cats) < 3: raise NeateloError("radar needs at least 3 categories.")
    title = title or f"Radar: {y} by {x}"
    angles = np.linspace(0, 2 * np.pi, len(cats), endpoint=False).tolist()
    fig, ax = plt.subplots(figsize=(6.5, 5), subplot_kw={"polar": True})
    fig.patch.set_facecolor(th.background); ax.set_facecolor(th.background)
    ax.set_title(title, fontsize=13, weight="bold", color=th.text)
    rows = []
    for i, (name, vals) in enumerate(series):
        vals = [0 if pd.isna(v) else v for v in vals]
        ax.plot(angles + angles[:1], vals + vals[:1], color=th.palette[i % len(th.palette)], linewidth=2, label=name)
        ax.fill(angles + angles[:1], vals + vals[:1], color=th.palette[i % len(th.palette)], alpha=0.18)
        rows += [{"series": name, "category": c, "value": v} for c, v in zip(cats, vals)]
    ax.set_xticks(angles); ax.set_xticklabels(cats, color=th.text)
    if hue: ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.25, 1.1))
    fig.tight_layout()
    return Chart(fig, pd.DataFrame(rows), title)

def sparkline(data, x, y=None, agg="sum", *, title=None, theme="light"):
    from .core import _time_series
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [x] + ([y] if y else []), context="sparkline")
    t = _time_series(frame, x, y, agg, None)
    title = title or f"{y or 'rows'} trend"
    fig, ax = _new_fig(th, title, figsize=(6, 2.2))
    ax.plot(t[x], t["value"], color=th.palette[0], linewidth=2)
    ax.fill_between(t[x], t["value"], alpha=0.18, color=th.palette[0])
    ax.scatter([t[x].iloc[-1]], [t["value"].iloc[-1]], color=th.palette[1], zorder=3)
    ax.annotate(format_indian(t["value"].iloc[-1]), (t[x].iloc[-1], t["value"].iloc[-1]), color=th.text)
    return Chart(_finish(fig, ax, th), t, title)

def calendar_heatmap(data, date, y=None, agg="sum", *, title=None, theme="light"):
    th = get_theme(theme); frame = to_dataframe(data)
    require_columns(frame, [date] + ([y] if y else []), context="calendar_heatmap")
    d = frame.copy(); d[date] = pd.to_datetime(d[date], errors="coerce"); d = d.dropna(subset=[date])
    if d.empty: raise NeateloError(f"No valid dates in '{date}'.")
    if y: d[y] = pd.to_numeric(d[y], errors="coerce")
    daily = d.groupby(d[date].dt.normalize())[y].agg(agg) if y else d.groupby(d[date].dt.normalize()).size()
    daily = daily.rename("value").reset_index().rename(columns={date: "date"})
    daily["week"] = daily["date"].dt.isocalendar().week.astype(int)
    daily["weekday"] = daily["date"].dt.weekday
    daily["year"] = daily["date"].dt.year
    best_year = daily["year"].value_counts().idxmax()
    latest = daily[daily["year"] == best_year]
    pivot = latest.pivot_table(index="weekday", columns="week", values="value", aggfunc="sum").reindex(range(7))
    title = title or f"Calendar heatmap ({best_year})"
    fig, ax = _new_fig(th, title, figsize=(10, 3.2))
    im = ax.imshow(pivot.values, cmap="YlGn", aspect="auto")
    ax.set_yticks(range(7)); ax.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    ax.set_xlabel("Week of year"); fig.colorbar(im, ax=ax, shrink=0.9); fig.tight_layout()
    return Chart(fig, daily, title)
