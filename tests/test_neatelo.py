import tempfile
import unittest
from pathlib import Path

import pandas as pd

import neatelo
from neatelo.cli import main as cli_main


def messy_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            " Date ": ["05-01-2026", "06-01-2026", "06-01-2026", None],
            "City": [" Delhi ", "Mumbai", "Mumbai", ""],
            "Amount": ["₹1,25,000", "₹2,499", "₹2,499", ""],
            "Discount": ["10%", "5%", "5%", ""],
        }
    )


class CleaningTests(unittest.TestCase):
    def test_indian_currency_and_dates(self):
        result = neatelo.clean_dataframe(messy_frame())
        df = result.data
        self.assertIn("Date", df.columns)
        self.assertEqual(df.loc[0, "Amount"], 125000)
        self.assertEqual(df.loc[0, "Discount"], 10)
        self.assertEqual(df.loc[0, "City"], "Delhi")
        # 05-01-2026 is 5 January (day-first), not 1 May.
        self.assertEqual(df.loc[0, "Date"].month, 1)
        self.assertEqual(df.loc[0, "Date"].day, 5)
        # Duplicate and empty rows removed.
        self.assertEqual(len(df), 2)

    def test_format_indian(self):
        self.assertEqual(neatelo.format_indian(125000), "1,25,000")
        self.assertEqual(neatelo.format_indian(10000000), "1,00,00,000")
        self.assertEqual(neatelo.format_indian(999), "999")
        self.assertEqual(neatelo.format_indian(1234.5), "1,234.5")


class ReportTests(unittest.TestCase):
    def test_analyze_dataframe_and_exports(self):
        report = neatelo.analyze(messy_frame(), title="Test Report")
        self.assertTrue(report.insights)
        self.assertIn("Test Report", report.summary())
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for path in (
                report.save_pdf(tmp / "r.pdf"),
                report.save_html(tmp / "r.html"),
                report.save_excel(tmp / "r.xlsx"),
                report.save_markdown(tmp / "r.md"),
            ):
                self.assertTrue(path.exists(), path)
                self.assertGreater(path.stat().st_size, 0)
            charts = report.save_charts(tmp / "charts")
            self.assertTrue(charts)

    def test_analyze_csv_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "sales.csv"
            messy_frame().to_csv(source, index=False)
            report = neatelo.analyze(source)
            self.assertEqual(report.main_numeric, "Amount")
            output = tmp / "out.pdf"
            self.assertEqual(cli_main([str(source), "-o", str(output)]), 0)
            self.assertTrue(output.exists())

    def test_unsupported_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "data.txt"
            bad.write_text("hello", encoding="utf-8")
            with self.assertRaises(ValueError):
                neatelo.analyze(bad)
            with self.assertRaises(FileNotFoundError):
                neatelo.analyze(Path(tmp) / "missing.csv")


if __name__ == "__main__":
    unittest.main()
