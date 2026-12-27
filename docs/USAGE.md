# Neatelo — Official Usage Guide

**Version 0.6.0** · Messy sheet in. Neat report out.

Neatelo is a Python library (pandas + Matplotlib) that cleans messy
Excel/CSV data and turns it into plain-English insights, charts and a
client-ready report — in a few lines. It also includes 12 core charts
and a calculation engine, all sharing one consistent API.

- PyPI: https://pypi.org/project/neatelo/
- GitHub: https://github.com/Rishabh55122/neatelo
- Licence: MIT · Python 3.10–3.13 · Windows, macOS, Linux

---

## 1. Installation

```bash
pip install neatelo
```

Upgrade to the latest version:

```bash
pip install --upgrade neatelo
```

Google Colab / Jupyter:

```python
!pip install -q --upgrade neatelo
import neatelo as nt
print(nt.__version__)
```

Dependencies (installed automatically): `pandas`, `matplotlib`, `openpyxl`.

---

## 2. Quick start (30 seconds)

```python
import neatelo as nt

report = nt.analyze("sales.xlsx")     # .csv, .tsv, .xlsx, .xlsm or a DataFrame
print(report.summary())               # plain-English insights
report.save_pdf("sales-report.pdf")   # client-ready PDF report
report.save_excel("sales-cleaned.xlsx")
```

That is the whole core workflow: **analyze → summary → save**.

---

## 3. What `analyze()` cleans automatically

| Messy input | What Neatelo does |
|---|---|
| Fully empty rows/columns | Removed |
| Exact duplicate rows | Removed |
| Messy, blank or duplicate column names | Tidied and made unique |
| Extra spaces in text | Trimmed and collapsed |
| `NA`, `N/A`, `null`, `None`, `-`, `unknown` | Converted to missing values |
| `₹1,25,000`, `Rs. 2,499`, `$1,299` | Converted to numbers |
| `10%` | Converted to `10` |
| `05-01-2026` (day-first) | Converted to a real date (5 Jan 2026) |
| `2026-12-07` (ISO) | Always read year-first (7 Dec 2026) |
| `CRICKET` / `Cricket`, `F` / `Female`, `won` / `Yes` | Case/spelling variants merged |

Every cleaning action is recorded — nothing is changed silently:

```python
for line in report.cleaning_log:
    print(line)
# - Merged 55 spelling/case variant(s) in 'gender' (e.g. 'F' counted as 'Female').
# - Removed 12 duplicate row(s).
```

Your original DataFrame is never modified.

---

## 4. The Report object

```python
report = nt.analyze("data.csv", title="My Report")  # title is optional

report.data          # cleaned pandas DataFrame
report.insights      # list of plain-English insight strings
report.cleaning_log  # list of cleaning actions taken
report.summary()     # full text summary (insights + cleaning log)
```

### Insights Neatelo generates

- Cleaned row/column count and missing-cell percentage
- Main numeric total, average and range (money/measure columns preferred;
  age/year-style columns are not used as the headline)
- Rating-style columns reported as average/range, never as a total
- The top row named when a label column (Title/Name) exists
- Most common category values, including multi-value cells
  (`Drama, Comedy` counts for both)
- Leading category by total value
- Date range
- Strongest numeric correlation (when |r| ≥ 0.5)
- Outlier flags: negative and extreme values are called out, not hidden
- Indian number formatting in insights (`1,25,000`)

### Saving outputs

```python
report.save_pdf("report.pdf")        # insights + charts + data preview
report.save_html("report.html")      # self-contained HTML (charts embedded)
report.save_excel("cleaned.xlsx")    # cleaned data + summary sheet
report.save_markdown("summary.md")   # Markdown summary
report.save_charts("charts/")        # automatic chart PNGs into a folder
```

The automatic report contains up to 5 charts: top categories, main value
over time, distribution, and missing values by column.

---

## 5. Your own charts inside the report

Build any Neatelo chart from the cleaned data and add it to the report.
Added charts appear in the PDF/HTML after the automatic charts.

```python
report = nt.analyze("messy_sports_dataset_1000x20.csv")
df = report.data

report.add_charts([
    nt.barh(df, "sport", "points_scored", title="Total points by sport"),
    nt.donut(df, "gender", title="Rows by gender"),
    nt.line(df, "event_date", "points_scored", freq="ME", title="Points over time"),
    nt.scatter(df, "minutes_played", "points_scored", title="Minutes vs points"),
    nt.histogram(df, "performance_rating", title="Rating distribution"),
    nt.bar(df, "country", "points_scored", theme="dark", title="Points by country"),
])

report.save_pdf("sport-report.pdf")
report.save_html("sport-report.html")
```

One chart at a time also works: `report.add_chart(chart)`.

---

## 6. Charts (30 charts, one API)

Every chart function takes data (DataFrame, Series, dict, list or array),
validates it, calculates through the shared engine, and returns a
`Chart` object:

```python
chart = nt.bar(df, x="Product", y="Revenue", agg="sum", theme="corporate")
chart.show()              # display (renders inline in Colab/Jupyter)
chart.save("revenue.png") # save as PNG
chart.data                # the calculated table behind the chart
chart.title               # chart title
```

| Function | Use | Key options |
|---|---|---|
| `nt.bar(data, x, y=None)` | Compare categories (vertical) | `agg`, `sort`, `top` |
| `nt.barh(data, x, y=None)` | Compare categories (horizontal) | `agg`, `sort`, `top` |
| `nt.clustered_bar(data, x, y, hue)` | Categories split by a group | `agg` |
| `nt.stacked_bar(data, x, y, hue)` | Composition per category | `agg`, `percent` |
| `nt.percent_stacked_bar(data, x, y, hue)` | 100% composition | `agg` |
| `nt.line(data, x, y=None)` | Trend over time | `agg`, `freq`, `moving_average` |
| `nt.multiline(data, x, y, hue)` | Several trends together | `agg`, `freq` |
| `nt.area(data, x, y=None)` | Volume over time | `agg`, `freq`, `cumulative` |
| `nt.pie(data, x, y=None)` | Share of a total | `agg`, `top` (small slices → "Other") |
| `nt.donut(data, x, y=None)` | Share with centre KPI total | `agg`, `top` |
| `nt.scatter(data, x, y, hue=None)` | Relationship between two numbers | `trendline` (shows correlation) |
| `nt.histogram(data, x)` | Distribution of one number | `bins` |

Common options on every chart: `title=`, `theme=`.

- If `y` is omitted on bar/pie/donut, rows are counted.
- `agg` can be: `sum`, `mean`, `median`, `count`, `nunique`, `min`, `max`,
  `std`, `var`.
- `freq` for time charts: `"D"` daily, `"W"` weekly, `"ME"` monthly,
  `"QE"` quarterly, `"YE"` yearly.
- Pie/donut reject negative values with a clear error.

### Statistical charts (v0.6)

Same Chart API, themes included. `chart.data` always holds the calculated table.

| Function | Use |
|---|---|
| `nt.boxplot(data, x, by=None)` | Distribution summary (median, quartiles, outliers) per group |
| `nt.violin(data, x, by=None)` | Distribution shape per group |
| `nt.density(data, x, by=None)` | Smooth density curve (KDE) per group |
| `nt.correlation_heatmap(data, columns=None)` | Correlation matrix heatmap of numeric columns |
| `nt.pairplot(data, columns=None)` | Scatter matrix + histograms (max 5 columns) |
| `nt.bubble(data, x, y, size, hue=None)` | Scatter with bubble size as third number |
| `nt.lollipop(data, x, y=None)` | Ranked categories, cleaner than bars |
| `nt.dumbbell(data, x, start, end)` | Before/after change per category |
| `nt.dotplot(data, x, y=None)` | Ranked dots per category |
| `nt.pareto(data, x, y=None)` | Bars + cumulative % line (80/20) |
| `nt.funnel(data, x, y=None)` | Stage conversion funnel |
| `nt.gauge(value, target)` | Single KPI vs target |
| `nt.bullet(data, x, actual, target)` | Actual bar inside target bar per category |
| `nt.waterfall(data, x, y)` | Running-total bridge of gains/losses |
| `nt.combo(data, x, bar_y, line_y)` | Bars + line on second axis |
| `nt.radar(data, x, y, hue=None)` | Multi-category profile comparison |
| `nt.sparkline(data, x, y=None)` | Small trend line with last value |
| `nt.calendar_heatmap(data, date, y=None)` | Daily values as week x weekday heatmap |

```python
nt.boxplot(df, "points_scored", by="sport").show()
nt.correlation_heatmap(df)
nt.pareto(df, "sport", "points_scored")
nt.gauge(85959, 80000, label="Total points")
```

### Themes

```python
nt.bar(df, "Product", "Revenue", theme="dark")
```

Available: `light` (default), `dark`, `corporate`, `minimal`.
An unknown theme raises `NeateloError` listing the valid themes.

---

## 7. Calculation engine (`nt.calc`)

The same engine that powers the charts, usable directly. Calculations
are independent of rendering, so numbers can be tested on their own.

```python
# Aggregation
nt.calc.aggregate(df, "Revenue", agg="sum")
nt.calc.group_aggregate(df, by="Product", column="Revenue", agg="sum")
nt.calc.top_n(df, by="Product", column="Revenue", n=5)
nt.calc.percentage_share(df["Revenue"])

# Growth
nt.calc.absolute_change(current=120, previous=100)    # 20
nt.calc.percentage_change(current=120, previous=100)  # 20.0
nt.calc.cagr(beginning=100, ending=121, years=2)      # 10.0

# Statistics
nt.calc.describe_series(df["performance_rating"])
# {'count': ..., 'mean': ..., 'median': ..., 'mode': ..., 'std': ...,
#  'variance': ..., 'min': ..., 'max': ..., 'q1': ..., 'q2': ...,
#  'q3': ..., 'iqr': ..., 'skewness': ..., 'kurtosis': ...}
nt.calc.correlation(df, "minutes_played", "points_scored")  # pearson
nt.calc.correlation(df, "x", "y", method="spearman")        # or "kendall"
nt.calc.outliers_iqr(df["age"])   # bounds + outlier count/values
nt.calc.z_scores(df["age"])
```

Safe behaviour: percentage change from 0 returns `None` (not infinity),
correlation of a constant column returns `None`, percentage share of a
zero total returns zeros. Invalid inputs raise `nt.NeateloError` with a
message naming the problem and the available columns.

---

## 8. Command line

```bash
neatelo sales.xlsx                          # writes sales-report.pdf
neatelo sales.xlsx -o my-report.pdf
neatelo sales.xlsx --html report.html --excel cleaned.xlsx
neatelo sales.xlsx --charts charts/ --title "Q4 Sales"
neatelo --version
```

---

## 9. Full example — messy sports dataset

Real output from a 1,000-row × 20-column messy sports file
(duplicates, case variants, impossible values):

```python
import neatelo as nt

report = nt.analyze("messy_sports_dataset_1000x20.csv")
print(report.summary())
report.save_pdf("sport-report.pdf")
report.save_excel("sport-cleaned.xlsx")

df = report.data
print(nt.calc.group_aggregate(df, by="sport", column="points_scored"))
print("Average rating:", nt.calc.describe_series(df["performance_rating"])["mean"])
print("Age outliers:", nt.calc.outliers_iqr(df["age"])["outlier_count"])
```

Key insights produced:

- The cleaned data has 988 rows and 20 columns (12 duplicates removed).
- Total points_scored is 85,959; average 93.54, ranging from -10 to 1,200.
- 'Female' is the most common gender (490 rows, 49.6%) — after merging
  F/FEMALE/female variants.
- Quality check: 'age' has 10 negative and 10 extreme outlier value(s)
  (range -5 to 150). Please verify the source data.
- Top sport by points: Badminton, 16,849.

---

## 10. Errors and troubleshooting

| Problem | Meaning / fix |
|---|---|
| `NeateloError: Column 'x' not found. Available columns: ...` | Check the column name spelling; the error lists real columns. |
| `NeateloError: Unknown theme` | Use `light`, `dark`, `corporate` or `minimal`. |
| Pie/donut negative-value error | Shares cannot be negative; use a bar chart instead. |
| Chart not showing in a notebook | Upgrade: `pip install --upgrade neatelo` (fixed in v0.4.2). |
| Old version installed | `pip install --upgrade neatelo`, then restart the kernel. |

---

## 11. Version history (summary)

- **v0.6.0** — 18 statistical/distribution charts (30 chart types total).
- **v0.5.1** — documentation site on GitHub Pages.
- **v0.5.0** — 9 analytical tables + business KPIs.
- **v0.4.2** — `chart.show()` renders inline in Colab/Jupyter.
- **v0.4.1** — `report.add_chart/add_charts`; cleaning log shows the
  actual merged pair.
- **v0.4.0** — 12 core charts, 4 themes, calculation engine, validation.
- **v0.3.0** — smarter headline metric, case/synonym merging, outlier flags.
- **v0.2.1** — ISO dates always year-first.
- **v0.2.0** — multi-value categories, rating insights, readable previews.
- **v0.1.0** — first release: clean → insights → charts → PDF/HTML/Excel.

## 12. Support

- Issues and feature requests: https://github.com/Rishabh55122/neatelo/issues
- Discussions: https://github.com/Rishabh55122/neatelo/discussions

*Neatelo — Messy sheet in. Neat report out.*


---

## 9. Tables and KPIs (v0.5)

Nine analytical tables share the chart API and return a `Table` object
with `.data`, `.show()`, `.to_excel()`, `.to_csv()` and `.to_html()`:

```python
nt.ranking_table(df, "sport", "points_scored").show()
nt.pivot_table(df, "sport", "gender", "points_scored")
nt.crosstab(df, "sport", "gender", normalize="row")
nt.abc_table(df, "country", "points_scored")
nt.data_quality_table(df)
nt.kpi_table({"Total points": (85959, 80000)})
```

Business KPIs live in `nt.calc`: `conversion_rate`, `retention_rate`,
`churn_rate`, `average_order_value`, `customer_acquisition_cost`,
`target_achievement`, `gross_margin`. All return `None` instead of
infinity when a denominator is zero.

Full tutorial and library reference: https://rishabh55122.github.io/neatelo/


## 10. Complete function list

- `nt.analyze(source, title: str | None = None) -> Report` — Clean a messy file/DataFrame and build a full Report (insights, charts, exports). Start here.
- `nt.clean_dataframe(df: pd.DataFrame) -> CleaningResult` — Clean only: returns cleaned DataFrame + cleaning log, no report.
- `nt.format_indian(value: float) -> str` — Format a number Indian style, e.g. 125000 -> 1,25,000.
- `nt.bar(data, x: str, y: str | None = None, agg: str = sum, *, title: str | None = None, theme: str = light, sort: str = descending, top: int | None = None, show_values: bool = True) -> Chart` — Vertical bars: total (or agg) of y per x category; counts rows if y omitted.
- `nt.barh(data, x: str, y: str | None = None, agg: str = sum, *, title: str | None = None, theme: str = light, sort: str = descending, top: int | None = None, show_values: bool = True) -> Chart` — Horizontal bars, best for long category names.
- `nt.clustered_bar(data, x: str, y: str | None, hue: str, agg: str = sum, *, title: str | None = None, theme: str = light) -> Chart` — Side-by-side bars split by hue group.
- `nt.stacked_bar(data, x: str, y: str | None, hue: str, agg: str = sum, *, title: str | None = None, theme: str = light, percent: bool = False) -> Chart` — Stacked bars split by hue group.
- `nt.percent_stacked_bar(data, x: str, y: str | None, hue: str, agg: str = sum, **kwargs) -> Chart` — Stacked bars normalised to 100% per category.
- `nt.line(data, x: str, y: str | None = None, agg: str = sum, *, freq: str | None = None, moving_average: int | None = None, title: str | None = None, theme: str = light) -> Chart` — Trend over time; freq resamples (D/W/ME), moving_average smooths.
- `nt.multiline(data, x: str, y: str, hue: str, agg: str = sum, *, freq: str | None = None, title: str | None = None, theme: str = light) -> Chart` — One line per hue group over time.
- `nt.area(data, x: str, y: str | None = None, agg: str = sum, *, freq: str | None = None, cumulative: bool = False, title: str | None = None, theme: str = light) -> Chart` — Filled trend; cumulative=True shows running total.
- `nt.pie(data, x: str, y: str | None = None, agg: str = sum, *, title: str | None = None, theme: str = light, top: int = 8) -> Chart` — Share of total; slices beyond top grouped as Other.
- `nt.donut(data, x: str, y: str | None = None, agg: str = sum, *, title: str | None = None, theme: str = light, top: int = 8) -> Chart` — Pie with centre total KPI.
- `nt.scatter(data, x: str, y: str, hue: str | None = None, *, trendline: bool = True, title: str | None = None, theme: str = light) -> Chart` — Two numeric columns with trendline and correlation.
- `nt.histogram(data, x: str, bins: int | str = auto, *, title: str | None = None, theme: str = light) -> Chart` — Distribution of a numeric column (bin counts + shares).
- `nt.data_table(data, columns=None, *, title=None, sort_by=None, ascending=False, top=None) -> Table` — Pick columns, sort and limit rows.
- `nt.pivot_table(data, index, columns, values=None, agg=sum, *, title=None, totals=True) -> Table` — Two-way totals (index x columns) with optional totals.
- `nt.crosstab(data, rows, columns, *, normalize=None, title=None) -> Table` — Counts or row/column/all percentages between two categories.
- `nt.ranking_table(data, by, column=None, agg=sum, *, title=None, top=10) -> Table` — Rank groups by value with share % and cumulative %.
- `nt.describe_table(data, columns=None, *, title=None) -> Table` — Mean, median, quartiles, skewness etc. per numeric column.
- `nt.data_quality_table(data, *, title=None) -> Table` — Missing, unique, outliers, min/max per column.
- `nt.kpi_table(kpis: dict, *, title=None) -> Table` — KPI values vs targets with achievement % and status.
- `nt.variance_table(data, label, actual, target, *, title=None) -> Table` — Actual vs target variance and variance % per label.
- `nt.abc_table(data, by, column, *, title=None) -> Table` — ABC classes by cumulative share (A to ~80%, B to ~95%, C rest).

- `nt.boxplot(data, x, by=None, *, title=None, theme=light) -> Chart` — Distribution summary (median, quartiles, outliers) per group.
- `nt.violin(data, x, by=None, *, title=None, theme=light) -> Chart` — Distribution shape per group.
- `nt.density(data, x, by=None, *, title=None, theme=light) -> Chart` — Smooth density curve (KDE) per group.
- `nt.correlation_heatmap(data, columns=None, *, title=None, theme=light) -> Chart` — Correlation matrix heatmap of numeric columns.
- `nt.pairplot(data, columns=None, *, title=None, theme=light) -> Chart` — Scatter matrix + histograms (max 5 columns).
- `nt.bubble(data, x, y, size, hue=None, *, title=None, theme=light) -> Chart` — Scatter with bubble size as third number.
- `nt.lollipop(data, x, y=None, *, title=None, theme=light) -> Chart` — Ranked categories, cleaner than bars.
- `nt.dumbbell(data, x, start, end, *, title=None, theme=light) -> Chart` — Before/after change per category.
- `nt.dotplot(data, x, y=None, *, title=None, theme=light) -> Chart` — Ranked dots per category.
- `nt.pareto(data, x, y=None, *, title=None, theme=light) -> Chart` — Bars + cumulative % line (80/20).
- `nt.funnel(data, x, y=None, *, title=None, theme=light) -> Chart` — Stage conversion funnel.
- `nt.gauge(value, target, *, label=Value, title=None, theme=light) -> Chart` — Single KPI vs target.
- `nt.bullet(data, x, actual, target, *, title=None, theme=light) -> Chart` — Actual bar inside target bar per category.
- `nt.waterfall(data, x, y, *, title=None, theme=light) -> Chart` — Running-total bridge of gains/losses.
- `nt.combo(data, x, bar_y, line_y, *, title=None, theme=light) -> Chart` — Bars + line on second axis.
- `nt.radar(data, x, y, hue=None, *, title=None, theme=light) -> Chart` — Multi-category profile comparison.
- `nt.sparkline(data, x, y=None, *, title=None, theme=light) -> Chart` — Small trend line with last value.
- `nt.calendar_heatmap(data, date, y=None, *, title=None, theme=light) -> Chart` — Daily values as week x weekday heatmap.

Calculation engine:

- `nt.calc.aggregate(data, column: str, agg: str = sum) -> float` — One aggregation (sum/mean/...) of a column.
- `nt.calc.group_aggregate(data, by, column: str | None = None, agg: str = sum, sort: str | None = descending, top: int | None = None) -> pd.DataFrame` — Aggregate a column per group, sorted.
- `nt.calc.percentage_share(values) -> pd.Series` — Each value as % of total (zero-safe).
- `nt.calc.top_n(data, by, column: str, n: int = 10, agg: str = sum, ascending: bool = False) -> pd.DataFrame` — Top N groups by aggregated value.
- `nt.calc.absolute_change(current: float, previous: float) -> float` — current - previous.
- `nt.calc.percentage_change(current: float, previous: float) -> float | None` — % change vs previous; None if previous is 0.
- `nt.calc.cagr(beginning: float, ending: float, years: float) -> float | None` — Compound annual growth rate %.
- `nt.calc.describe_series(values) -> dict` — Full statistics dict for one series.
- `nt.calc.correlation(data, x: str, y: str, method: str = pearson) -> float | None` — Pearson/Spearman/Kendall correlation; None if undefined.
- `nt.calc.outliers_iqr(values, factor: float = 1.5) -> dict` — IQR bounds + outlier count/values.
- `nt.calc.z_scores(values) -> pd.Series` — Standardised scores; constant series gives zeros.
- `nt.calc.conversion_rate(converted: float, total: float) -> float | None` — converted/total as %.
- `nt.calc.retention_rate(retained: float, starting: float) -> float | None` — retained/starting as %.
- `nt.calc.churn_rate(churned: float, starting: float) -> float | None` — churned/starting as %.
- `nt.calc.average_order_value(revenue: float, orders: float) -> float | None` — revenue/orders.
- `nt.calc.customer_acquisition_cost(spend: float, new_customers: float) -> float | None` — spend/new customers.
- `nt.calc.target_achievement(actual: float, target: float) -> float | None` — actual/target as %.
- `nt.calc.gross_margin(revenue: float, cost: float) -> float | None` — (revenue-cost)/revenue as %.
