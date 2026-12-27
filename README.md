# Neatelo

**Messy sheet in. Neat report out.**

Neatelo is a small Python library that combines **pandas + Matplotlib**
into one simple workflow: give it a messy Excel or CSV file, and it
cleans the data, finds the key insights, draws clean charts and exports
a client-ready report — in a few lines.

Built for students, freelancers, analysts and small businesses who get
messy sheets from clients and need a presentable report fast.

**Documentation:** https://rishabh55122.github.io/neatelo/ · [Usage guide](docs/USAGE.md)

## What's new in v0.6

- 18 statistical/distribution charts: boxplot, violin, density, correlation_heatmap, pairplot, bubble, lollipop, dumbbell, dotplot, pareto, funnel, gauge, bullet, waterfall, combo, radar, sparkline, calendar_heatmap. Same Chart API (.show/.save/.data), themes included.

## What's new in v0.5.1

- Official documentation site (tutorial + library reference) on GitHub Pages; usage guide updated for tables and KPIs. No code changes.

## What's new in v0.5

- **9 analytical tables**, one API like charts: `data_table`,
  `pivot_table`, `crosstab`, `ranking_table`, `describe_table`,
  `data_quality_table`, `kpi_table`, `variance_table`, `abc_table`.
  Each returns a `Table` with `.data`, `.show()`, `.to_excel()`,
  `.to_csv()`, `.to_html()`.
- **Business KPIs** in `nt.calc`: conversion/retention/churn rates,
  average order value, CAC, target achievement, gross margin.

```python
nt.ranking_table(df, "sport", "points_scored").show()
nt.kpi_table({"Revenue": (650000, 620000)}).to_excel("kpis.xlsx")
```

## What's new in v0.4.2

- `chart.show()` now renders inline in Google Colab/Jupyter (found by
  testing v0.4.1 on Colab: everything worked except chart display).

## What's new in v0.4.1

- `report.add_chart(chart)` / `report.add_charts([...])`: put your own
  v0.4 charts inside the PDF/HTML report, after the automatic charts.
- Cleaning log now shows the actual merged pair (e.g. 'F' counted as
  'Female') instead of a generic example.

## What's new in v0.4

- 12 core charts: `bar`, `barh`, `clustered_bar`, `stacked_bar`, `percent_stacked_bar`, `line`, `multiline`, `area`, `pie`, `donut`, `scatter`, `histogram` — each returns a Chart with `.show()`, `.save()` and `.data` (the calculated table behind it).
- Themes: light, dark, corporate, minimal.
- Shared calculation engine (`neatelo.calc`) and input validation with helpful errors.

## What's new in v0.3

- Smarter headline metric: age/year-type columns are never picked as the main number (points/revenue-style measures win).
- Case variants merged: CRICKET/Cricket, F/Female, won/Yes counted as one category.
- Outlier flags: negative and extreme values are called out in insights instead of silently averaged.
- Wide-table preview fixed: first 10 columns shown readably, full data in the Excel export; long cleaning logs paginate instead of overlapping the footer.

## What's new in v0.4.0

- ISO dates (`YYYY-MM-DD`, with or without a time) are always read
  year-first — `2026-12-07` is 7 December — while other dates such as
  `05-01-2026` stay day-first (5 January).

## What's new in v0.2

- Multi-value categories are split and counted (e.g. `Drama, Comedy`
  counts for both genres), and top values are charted even when a column
  has more than 30 unique values (e.g. 44 languages).
- Rating-style columns get an average insight, and the top row is named
  (e.g. the most popular movie).
- Long text and URLs are truncated in PDF/HTML previews so tables stay readable.
- Up to five charts, including two category charts.

## Install

```bash
pip install neatelo
```

## Quick start

```python
import neatelo

report = neatelo.analyze("sales.xlsx")

print(report.summary())                      # key insights + what was cleaned
report.save_pdf("sales-report.pdf")          # client-ready PDF with charts
report.save_excel("sales-cleaned.xlsx")      # cleaned data + summary sheet
report.save_html("sales-report.html")        # self-contained HTML report
report.save_charts("charts/")                # chart PNGs

clean_df = report.data                       # cleaned pandas DataFrame
```

You can also pass a DataFrame directly: `neatelo.analyze(df)`.

## Command line

```bash
neatelo sales.xlsx
neatelo sales.csv --html report.html --excel cleaned.xlsx --charts charts/
```

## What it cleans

- Fully empty rows and columns, exact duplicate rows
- Messy column names (extra spaces, blanks, duplicates)
- Extra spaces inside text, and missing-value words like `NA`, `N/A`, `-`
- Currency values like `₹1,25,000`, `Rs. 2,499`, `$1,299` → real numbers
  (Indian digit grouping included)
- Percents like `10%` → `10`
- Dates like `05-01-2026` (day-first) → real dates

Every fix is listed in `report.cleaning_log`, so you always know what
changed. Nothing is silently dropped except empty and duplicate rows,
and those are reported too.

## What the report contains

- Key insights in plain English: totals, averages, top category,
  leading category by value, date range, missing values, strongest
  relationship between numeric columns
- Up to four clean charts: category totals, trend over time,
  distribution, and missing values by column
- A preview of the cleaned data

Numbers in insights use Indian formatting (`1,25,000`) so reports read
naturally for Indian clients.

## Try the sample

The repo includes a deliberately messy sample file:

```bash
python examples/demo.py
```

It prints the insights and writes `sample-report.pdf`,
`sample-report.html` and `sample-cleaned.xlsx` into `examples/`.

## Roadmap

- More chart choices and themes
- Excel formatting themes for the cleaned workbook
- Hindi/Hinglish insight summaries
- Multi-sheet Excel support

## License

MIT — see [LICENSE](LICENSE).
