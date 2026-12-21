import tempfile
import unittest
from pathlib import Path

import pandas as pd

import neatelo as nt

DF = pd.DataFrame({
    "Product": ["A", "A", "B", "B", "C", "C"],
    "Region": ["North", "South"] * 3,
    "Revenue": [100, 50, 300, 100, 50, 50],
    "Date": pd.to_datetime(["2026-01-05", "2026-01-20", "2026-02-03",
                            "2026-02-18", "2026-03-02", "2026-03-15"]),
    "Profit": [10, 5, 60, 20, 5, 8],
})


class CoreChartsTest(unittest.TestCase):
    def tearDown(self):
        import matplotlib.pyplot as plt
        plt.close("all")

    def test_all_twelve(self):
        charts = [
            nt.bar(DF, "Product", "Revenue"), nt.barh(DF, "Product", "Revenue"),
            nt.clustered_bar(DF, "Product", "Revenue", "Region"),
            nt.stacked_bar(DF, "Product", "Revenue", "Region"),
            nt.percent_stacked_bar(DF, "Product", "Revenue", "Region"),
            nt.line(DF, "Date", "Revenue", freq="ME"),
            nt.multiline(DF, "Date", "Revenue", "Region"),
            nt.area(DF, "Date", "Revenue", cumulative=True),
            nt.pie(DF, "Product", "Revenue"), nt.donut(DF, "Product", "Revenue"),
            nt.scatter(DF, "Revenue", "Profit"), nt.histogram(DF, "Revenue"),
        ]
        self.assertEqual(len(charts), 12)
        for chart in charts:
            self.assertIsInstance(chart, nt.Chart)
            self.assertFalse(chart.data.empty)

    def test_calculations_behind_charts(self):
        bar = nt.bar(DF, "Product", "Revenue")
        self.assertEqual(bar.data.iloc[0]["Product"], "B")
        self.assertEqual(bar.data.iloc[0]["value"], 400)
        pct = nt.percent_stacked_bar(DF, "Product", "Revenue", "Region")
        self.assertTrue(all(abs(r - 100) < 1e-6
                            for r in pct.data.drop(columns="Product").sum(axis=1)))
        pie = nt.pie(DF, "Product", "Revenue")
        self.assertAlmostEqual(pie.data["share_pct"].sum(), 100.0)
        with tempfile.TemporaryDirectory() as tmp:
            path = bar.save(Path(tmp) / "bar.png")
            self.assertTrue(path.exists() and path.stat().st_size > 0)

    def test_themes_and_errors(self):
        nt.bar(DF, "Product", "Revenue", theme="dark")
        with self.assertRaises(nt.NeateloError):
            nt.bar(DF, "Product", "Revenue", theme="neon")
        with self.assertRaises(nt.NeateloError):
            nt.bar(DF, "Nope", "Revenue")


class AddChartToReportTest(unittest.TestCase):
    def test_custom_charts_in_pdf(self):
        report = nt.analyze(DF)
        report.add_charts([nt.barh(DF, "Product", "Revenue"),
                           nt.donut(DF, "Region")])
        with tempfile.TemporaryDirectory() as tmp:
            path = report.save_pdf(Path(tmp) / "r.pdf")
            self.assertTrue(path.stat().st_size > 0)
            html_path = report.save_html(Path(tmp) / "r.html")
            self.assertIn("Rows share by Region", html_path.read_text())
