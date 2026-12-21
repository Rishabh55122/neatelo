"""Command-line interface: `neatelo sales.xlsx`."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import __version__
from .report import analyze


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="neatelo",
        description="Messy sheet in. Neat report out. "
                    "Clean an Excel/CSV file and build a report with charts.",
    )
    parser.add_argument("input", help="Messy .csv, .tsv, .xlsx or .xlsm file")
    parser.add_argument("-o", "--output",
                        help="PDF report path (default: <name>-neatelo-report.pdf)")
    parser.add_argument("--html", help="Also save a self-contained HTML report")
    parser.add_argument("--excel", help="Also save the cleaned data as Excel")
    parser.add_argument("--charts", help="Also save chart PNGs into this folder")
    parser.add_argument("--title", help="Report title")
    parser.add_argument("--version", action="version",
                        version=f"neatelo {__version__}")
    args = parser.parse_args(argv)

    report = analyze(args.input, title=args.title)
    print(report.summary())
    output = args.output or f"{Path(args.input).stem}-neatelo-report.pdf"
    print(f"\nPDF report:  {report.save_pdf(output)}")
    if args.html:
        print(f"HTML report: {report.save_html(args.html)}")
    if args.excel:
        print(f"Clean Excel: {report.save_excel(args.excel)}")
    if args.charts:
        for chart_path in report.save_charts(args.charts):
            print(f"Chart:       {chart_path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
