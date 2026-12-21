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

    def test_iso_dates_stay_year_first(self):
        # Regression (found on the Santa 2026 Kaggle data): an ISO date like
        # 2026-12-07 is 7 December and must not be read day-first as 12 July,
        # while a DD-MM-YYYY value in the same column stays day-first.
        df = pd.DataFrame(
            {
                "time": [
                    "2026-12-07 17:00:20",
                    "2026-12-08",
                    "05-01-2026",
                    "2026/12/09",
                ],
                "score": [1, 2, 3, 4],
            }
        )
        result = neatelo.clean_dataframe(df)
        dates = result.data["time"]
        self.assertEqual((dates.iloc[0].month, dates.iloc[0].day), (12, 7))
        self.assertEqual(dates.iloc[0].hour, 17)
        self.assertEqual((dates.iloc[1].month, dates.iloc[1].day), (12, 8))
        self.assertEqual((dates.iloc[2].month, dates.iloc[2].day), (1, 5))
        self.assertEqual((dates.iloc[3].month, dates.iloc[3].day), (12, 9))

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

    def test_movies_like_gaps_fixed(self):
        # v0.2: multi-value genres, high-cardinality language, rating insight,
        # top-row insight, long-text preview truncation.
        import pandas as pd

        rows = []
        for i in range(120):
            rows.append({
                "Title": f"Movie {i}",
                "Overview": "A very long overview " * 12,
                "Poster_Url": "https://example.com/posters/" + "x" * 60,
                "Popularity": float(i + 1),
                "Vote_Average": 5.0 + (i % 5),
                "Original_Language": ["en", "ja", "es"][i % 3] if i < 90 else f"lang{i}",
                "Genre": "Drama, Comedy" if i % 2 == 0 else "Action, Drama",
            })
        report = neatelo.analyze(pd.DataFrame(rows), title="Movies")
        self.assertIn("Genre", report.category_columns)
        self.assertIn("Original_Language", report.category_columns)
        self.assertNotIn("Overview", report.category_columns)
        self.assertNotIn("Poster_Url", report.category_columns)
        self.assertEqual(report.category_counts("Genre").index[0], "Drama")
        joined = " ".join(report.insights)
        self.assertIn("most common Genre", joined)
        self.assertIn("Average Vote_Average", joined)
        self.assertIn("highest Popularity", joined)
        titles = [t for t, _ in report.charts()]
        self.assertTrue(any("Genre" in t for t in titles), titles)
        with tempfile.TemporaryDirectory() as tmp:
            html = report.save_html(Path(tmp) / "r.html").read_text(encoding="utf-8")
            self.assertNotIn("Poster_Url", html)
            self.assertNotIn("very long overview", html)
            self.assertNotIn("x" * 60, html)
            pdf = report.save_pdf(Path(tmp) / "r.pdf")
            self.assertGreater(pdf.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()


class SportsGapsTest(unittest.TestCase):
    def test_v03_fixes(self):
        import pandas as pd
        rows = []
        for i in range(60):
            rows.append({
                "athlete_name": f"Player {i}", "age": str(20 + i % 15),
                "points_scored": str(50 + i), "gender": ["Female", "FEMALE", "F", "Male", "m"][i % 5],
                "sport": ["Cricket", "CRICKET", "Tennis"][i % 3],
                "win": ["Yes", "won", "No", "lost"][i % 4],
                "performance_rating": "11.5" if i == 0 else "7.0",
            })
        rows[1]["age"] = "-5"
        report = neatelo.analyze(pd.DataFrame(rows))
        self.assertEqual(report.main_numeric, "points_scored")
        self.assertEqual(set(report.data["gender"].dropna()), {"Female", "Male"})
        self.assertEqual(set(report.data["sport"].dropna()), {"Cricket", "Tennis"})
        self.assertEqual(set(report.data["win"].dropna()), {"Yes", "No"})
        gender_log = next(x for x in report.cleaning_log if "'gender'" in x)
        self.assertNotIn("CRICKET", gender_log)
        self.assertIn("counted as", gender_log)
        self.assertTrue(any("Check age" in x for x in report.insights))
        self.assertLessEqual(len(report._preview_frame(5).columns), 10)
