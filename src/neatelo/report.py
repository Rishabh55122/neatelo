"""Insights, charts and report export: the Matplotlib half of Neatelo."""

from __future__ import annotations

import base64
import html
import io
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from .cleaning import clean_dataframe, format_indian

PALETTE = ["#0f766e", "#f59e0b", "#2563eb", "#db2777", "#65a30d", "#7c3aed"]
MONEY_HINTS = ("amount", "revenue", "sales", "total", "price", "value", "income", "cost")
ID_HINTS = ("id", "code", "phone", "mobile", "pin", "zip", "year")


def _is_id_like(series: pd.Series, name: str) -> bool:
    lowered = name.lower()
    if any(hint == lowered or lowered.endswith("_" + hint) for hint in ID_HINTS):
        return True
    return len(series) >= 10 and series.nunique(dropna=True) == len(series)


class Report:
    """A cleaned dataset plus its insights, charts and exporters."""

    def __init__(self, data: pd.DataFrame, title: str = "Neatelo Report",
                 cleaning_log: list[str] | None = None, source: str | None = None):
        self.data = data
        self.title = title
        self.cleaning_log = cleaning_log or []
        self.source = source
        self.insights = self._build_insights()

    # -- column helpers -------------------------------------------------
    @property
    def numeric_columns(self) -> list[str]:
        return [c for c in self.data.columns
                if pd.api.types.is_numeric_dtype(self.data[c])
                and not _is_id_like(self.data[c], c)]

    @property
    def category_columns(self) -> list[str]:
        cols = []
        for c in self.data.columns:
            if pd.api.types.is_numeric_dtype(self.data[c]):
                continue
            if pd.api.types.is_datetime64_any_dtype(self.data[c]):
                continue
            unique = self.data[c].nunique(dropna=True)
            if 1 < unique <= 30:
                cols.append(c)
        return cols

    @property
    def date_columns(self) -> list[str]:
        return [c for c in self.data.columns
                if pd.api.types.is_datetime64_any_dtype(self.data[c])]

    @property
    def main_numeric(self) -> str | None:
        cols = self.numeric_columns
        if not cols:
            return None
        for col in cols:
            if any(hint in col.lower() for hint in MONEY_HINTS):
                return col
        return cols[0]

    # -- insights -------------------------------------------------------
    def _build_insights(self) -> list[str]:
        df = self.data
        insights: list[str] = []
        rows, cols = df.shape
        insights.append(f"The cleaned data has {format_indian(rows)} rows and {cols} columns.")
        total_cells = rows * cols
        missing = int(df.isna().sum().sum())
        if total_cells:
            pct = missing / total_cells * 100
            insights.append(
                f"{format_indian(missing)} cells are missing ({pct:.1f}% of all cells)."
                if missing else "There are no missing values."
            )
        main = self.main_numeric
        if main:
            s = df[main].dropna()
            if not s.empty:
                insights.append(
                    f"Total {main} is {format_indian(s.sum())}; "
                    f"the average is {format_indian(s.mean())}, "
                    f"ranging from {format_indian(s.min())} to {format_indian(s.max())}."
                )
        for col in self.category_columns[:2]:
            counts = df[col].value_counts(dropna=True)
            if not counts.empty:
                top, count = counts.index[0], int(counts.iloc[0])
                share = count / max(len(df), 1) * 100
                insights.append(
                    f"'{top}' is the most common {col} "
                    f"({format_indian(count)} rows, {share:.1f}%)."
                )
        if main and self.category_columns:
            col = self.category_columns[0]
            grouped = df.groupby(col)[main].sum().sort_values(ascending=False)
            if not grouped.empty:
                insights.append(
                    f"'{grouped.index[0]}' leads {col} by total {main} "
                    f"({format_indian(grouped.iloc[0])})."
                )
        for col in self.date_columns[:1]:
            s = df[col].dropna()
            if not s.empty:
                insights.append(
                    f"{col} runs from {s.min():%d %b %Y} to {s.max():%d %b %Y}."
                )
        if len(self.numeric_columns) >= 2 and len(df) >= 5:
            corr = df[self.numeric_columns].corr(numeric_only=True)
            best: tuple[float, str, str] | None = None
            for i, a in enumerate(corr.columns):
                for b in corr.columns[i + 1:]:
                    value = corr.loc[a, b]
                    if pd.notna(value) and (best is None or abs(value) > abs(best[0])):
                        best = (float(value), a, b)
            if best and abs(best[0]) >= 0.5:
                strength = "strong" if abs(best[0]) >= 0.7 else "moderate"
                direction = "positive" if best[0] > 0 else "negative"
                insights.append(
                    f"{best[1]} and {best[2]} have a {strength} {direction} "
                    f"relationship (correlation {best[0]:.2f})."
                )
        return insights

    def summary(self) -> str:
        lines = [self.title, "=" * len(self.title), ""]
        lines += [f"- {item}" for item in self.insights]
        lines += ["", "Cleaning done:"]
        lines += [f"- {item}" for item in self.cleaning_log]
        return "\n".join(lines)

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<Neatelo Report: {self.data.shape[0]} rows x {self.data.shape[1]} cols>"

    # -- charts ---------------------------------------------------------
    def _style(self, fig: Figure, ax) -> None:
        fig.patch.set_facecolor("white")
        ax.set_facecolor("white")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
        ax.set_axisbelow(True)
        fig.tight_layout()

    def charts(self) -> list[tuple[str, Figure]]:
        """Build up to four clean charts from the cleaned data."""
        df = self.data
        made: list[tuple[str, Figure]] = []
        main = self.main_numeric

        if self.category_columns:
            col = self.category_columns[0]
            if main:
                grouped = (df.groupby(col)[main].sum()
                           .sort_values(ascending=True).tail(10))
                title = f"Total {main} by {col}"
                xlabel = f"Total {main}"
            else:
                grouped = df[col].value_counts().sort_values().tail(10)
                title = f"Rows by {col}"
                xlabel = "Rows"
            fig, ax = plt.subplots(figsize=(8, 4.6))
            bars = ax.barh(grouped.index.astype(str), grouped.values, color=PALETTE[0])
            ax.bar_label(bars, labels=[format_indian(v) for v in grouped.values],
                         padding=4, fontsize=9)
            ax.set_title(title, fontsize=13, weight="bold", loc="left")
            ax.set_xlabel(xlabel)
            ax.margins(x=0.18)
            self._style(fig, ax)
            made.append((title, fig))

        if self.date_columns and main:
            col = self.date_columns[0]
            series = df.dropna(subset=[col]).set_index(col)[main].sort_index()
            if not series.empty:
                span_days = (series.index.max() - series.index.min()).days
                freq = "ME" if span_days > 120 else ("W" if span_days > 45 else "D")
                trend = series.resample(freq).sum()
                fig, ax = plt.subplots(figsize=(8, 4.2))
                ax.plot(trend.index, trend.values, color=PALETTE[0], linewidth=2.4,
                        marker="o", markersize=4)
                ax.fill_between(trend.index, trend.values, color=PALETTE[0], alpha=0.12)
                title = f"{main} over time"
                ax.set_title(title, fontsize=13, weight="bold", loc="left")
                ax.set_ylabel(f"Total {main}")
                ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)
                fig.autofmt_xdate(rotation=30)
                self._style(fig, ax)
                made.append((title, fig))

        if main and df[main].notna().sum() >= 5:
            fig, ax = plt.subplots(figsize=(8, 4.2))
            ax.hist(df[main].dropna(), bins=min(15, max(5, len(df) // 4)),
                    color=PALETTE[2], edgecolor="white")
            title = f"Distribution of {main}"
            ax.set_title(title, fontsize=13, weight="bold", loc="left")
            ax.set_xlabel(main)
            ax.set_ylabel("Rows")
            ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)
            self._style(fig, ax)
            made.append((title, fig))

        missing = (df.isna().mean() * 100).sort_values(ascending=True)
        missing = missing[missing > 0]
        if not missing.empty:
            fig, ax = plt.subplots(figsize=(8, 3.8))
            bars = ax.barh(missing.index.astype(str), missing.values, color=PALETTE[1])
            ax.bar_label(bars, labels=[f"{v:.1f}%" for v in missing.values],
                         padding=4, fontsize=9)
            title = "Missing values by column"
            ax.set_title(title, fontsize=13, weight="bold", loc="left")
            ax.set_xlabel("% missing")
            ax.margins(x=0.18)
            self._style(fig, ax)
            made.append((title, fig))

        return made[:4]

    def save_charts(self, folder: str | Path) -> list[Path]:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        paths = []
        for i, (title, fig) in enumerate(self.charts(), start=1):
            slug = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")
            path = folder / f"{i:02d}-{slug}.png"
            fig.savefig(path, dpi=170, bbox_inches="tight")
            plt.close(fig)
            paths.append(path)
        return paths

    # -- exporters ------------------------------------------------------
    def save_excel(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        summary = pd.DataFrame(
            {"Neatelo summary": self.insights + ["", "Cleaning done:"]
             + self.cleaning_log}
        )
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            self.data.to_excel(writer, sheet_name="Cleaned data", index=False)
            summary.to_excel(writer, sheet_name="Summary", index=False)
            sheet = writer.sheets["Cleaned data"]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for column in sheet.columns:
                width = min(38, max(12, max(len(str(c.value or "")) for c in column) + 2))
                sheet.column_dimensions[column[0].column_letter].width = width
            writer.sheets["Summary"].column_dimensions["A"].width = 110
        return path

    def save_pdf(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with PdfPages(path) as pdf:
            fig = plt.figure(figsize=(8.27, 11.69))
            fig.patch.set_facecolor("white")
            y = 0.94
            fig.text(0.08, y, self.title, fontsize=22, weight="bold", color="#0f766e")
            y -= 0.035
            fig.text(0.08, y, f"Made with Neatelo on {date.today():%d %b %Y}"
                     + (f"  |  Source: {self.source}" if self.source else ""),
                     fontsize=10, color="#6b7280")
            y -= 0.055
            fig.text(0.08, y, "Key insights", fontsize=14, weight="bold")
            y -= 0.03
            for item in self.insights:
                wrapped = _wrap(item, 92)
                fig.text(0.10, y, "•  " + wrapped, fontsize=10.5, va="top")
                y -= 0.022 * (wrapped.count("\n") + 1) + 0.012
            y -= 0.02
            fig.text(0.08, y, "Cleaning done", fontsize=14, weight="bold")
            y -= 0.03
            for item in self.cleaning_log:
                wrapped = _wrap(item, 92)
                fig.text(0.10, y, "•  " + wrapped, fontsize=10.5, va="top")
                y -= 0.022 * (wrapped.count("\n") + 1) + 0.012
            fig.text(0.08, 0.05, "Messy sheet in. Neat report out.",
                     fontsize=10, style="italic", color="#6b7280")
            pdf.savefig(fig)
            plt.close(fig)

            for _title, chart in self.charts():
                pdf.savefig(chart, bbox_inches="tight")
                plt.close(chart)

            preview = self.data.head(15).copy()
            for col in preview.columns:
                if pd.api.types.is_datetime64_any_dtype(preview[col]):
                    preview[col] = preview[col].dt.strftime("%d-%m-%Y")
                elif pd.api.types.is_numeric_dtype(preview[col]):
                    preview[col] = preview[col].map(
                        lambda v: format_indian(v) if pd.notna(v) else ""
                    )
            preview = preview.astype(object).where(preview.notna(), "")
            fig, ax = plt.subplots(figsize=(11.69, 8.27))
            ax.axis("off")
            ax.set_title("Cleaned data preview (first 15 rows)",
                         fontsize=14, weight="bold", loc="left")
            table = ax.table(cellText=preview.values.tolist(),
                             colLabels=list(preview.columns), loc="center",
                             cellLoc="left")
            table.auto_set_font_size(False)
            table.set_fontsize(8)
            table.scale(1, 1.35)
            for (row, _col), cell in table.get_celld().items():
                if row == 0:
                    cell.set_facecolor("#0f766e")
                    cell.set_text_props(color="white", weight="bold")
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)
        return path

    def save_html(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        images = []
        for title, fig in self.charts():
            buffer = io.BytesIO()
            fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
            plt.close(fig)
            encoded = base64.b64encode(buffer.getvalue()).decode()
            images.append(
                f'<section><h2>{html.escape(title)}</h2>'
                f'<img alt="{html.escape(title)}" '
                f'src="data:image/png;base64,{encoded}"></section>'
            )
        insights = "".join(f"<li>{html.escape(i)}</li>" for i in self.insights)
        cleaning = "".join(f"<li>{html.escape(i)}</li>" for i in self.cleaning_log)
        preview = self.data.head(20).to_html(index=False, border=0, classes="data")
        document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(self.title)}</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:920px;margin:40px auto;
padding:0 20px;color:#111827}}h1{{color:#0f766e}}img{{max-width:100%}}
table.data{{border-collapse:collapse;font-size:14px}}table.data th{{
background:#0f766e;color:white;padding:8px;text-align:left}}
table.data td{{border-bottom:1px solid #e5e7eb;padding:7px 8px}}
footer{{color:#6b7280;font-style:italic;margin:32px 0}}
</style></head><body>
<h1>{html.escape(self.title)}</h1>
<p>Made with Neatelo on {date.today():%d %b %Y}</p>
<h2>Key insights</h2><ul>{insights}</ul>
{''.join(images)}
<h2>Cleaning done</h2><ul>{cleaning}</ul>
<h2>Cleaned data preview</h2>{preview}
<footer>Messy sheet in. Neat report out.</footer>
</body></html>"""
        path.write_text(document, encoding="utf-8")
        return path

    def save_markdown(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"# {self.title}", "", "## Key insights", ""]
        lines += [f"- {item}" for item in self.insights]
        lines += ["", "## Cleaning done", ""]
        lines += [f"- {item}" for item in self.cleaning_log]
        lines += ["", "_Messy sheet in. Neat report out._", ""]
        path.write_text("\n".join(lines), encoding="utf-8")
        return path


def _wrap(text: str, width: int) -> str:
    import textwrap

    return "\n".join(textwrap.wrap(text, width=width))


def analyze(source, title: str | None = None) -> Report:
    """Analyze a CSV/TSV/Excel file path or a pandas DataFrame.

    Example:
        report = neatelo.analyze("sales.xlsx")
        print(report.summary())
        report.save_pdf("sales-report.pdf")
        report.save_excel("sales-cleaned.xlsx")
    """
    source_name = None
    if isinstance(source, pd.DataFrame):
        raw = source
    else:
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"No such file: {path}")
        source_name = path.name
        suffix = path.suffix.lower()
        if suffix == ".csv":
            raw = pd.read_csv(path, dtype=object, keep_default_na=False)
            raw = raw.replace("", None)
        elif suffix == ".tsv":
            raw = pd.read_csv(path, sep="\t", dtype=object, keep_default_na=False)
            raw = raw.replace("", None)
        elif suffix in {".xlsx", ".xlsm"}:
            raw = pd.read_excel(path, dtype=object)
        else:
            raise ValueError(
                f"Unsupported file type '{suffix}'. Use .csv, .tsv, .xlsx or .xlsm."
            )
        if title is None:
            title = path.stem.replace("_", " ").replace("-", " ").title() + " Report"
    result = clean_dataframe(raw)
    return Report(result.data, title=title or "Neatelo Report",
                  cleaning_log=result.log, source=source_name)
