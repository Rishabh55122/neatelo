"""Try Neatelo on the bundled messy sample file.

Run from the project folder:
    python examples/demo.py
"""

from pathlib import Path

import neatelo

HERE = Path(__file__).parent

report = neatelo.analyze(HERE / "messy_sales.csv", title="Sample Sales Report")
print(report.summary())
print("\nPDF report: ", report.save_pdf(HERE / "sample-report.pdf"))
print("HTML report:", report.save_html(HERE / "sample-report.html"))
print("Clean Excel:", report.save_excel(HERE / "sample-cleaned.xlsx"))
