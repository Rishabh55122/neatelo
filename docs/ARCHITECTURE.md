# Neatelo architecture

## Existing core (v0.1–v0.3, unchanged APIs)
- `cleaning.py` — messy-sheet cleaning, `clean_dataframe()`, `format_indian()`
- `report.py` — `analyze()`, `Report` (insights, charts, PDF/HTML/Excel/Markdown export)
- `cli.py` — `neatelo file.xlsx` command
- Dependencies: pandas, matplotlib, openpyxl only. Python >= 3.10.

## Expansion layout (added phase by phase, no placeholders)
- `calculations/` — shared engine: aggregation, growth, statistics, financial, business KPIs, time-series. Charts/tables must reuse these, never duplicate formulas.
- `utils/` — input validation: one `to_dataframe()` for DataFrame/Series/dict/array inputs, column checks with helpful errors.
- `charts/` (v0.4) — chart functions returning a `Chart` object (.show/.save/.data)
- `tables/` (v0.5) — table functions returning a `Table` object (.show/.to_excel/.data)
- `styling/` (v0.4) — themes/palettes shared by charts and reports
- `analysis/` (v0.8) — profiling + chart recommendations inside `analyze()`
- Geo/flow charts (v0.9) live behind optional extras: `pip install neatelo[geo]`

## Rules
- Backward compatibility: `analyze`, `clean_dataframe`, `format_indian`, `Report`, CLI never break.
- Core stays light: new heavy dependencies only as optional extras.
- A function ships only when its calculations are unit-tested.
- Input DataFrames are never mutated.
