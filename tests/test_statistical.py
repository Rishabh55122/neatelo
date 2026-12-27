import unittest
import pandas as pd
import neatelo as nt

DF = pd.DataFrame({
    "date": pd.date_range("2026-01-01", periods=24, freq="D"),
    "sport": ["Cricket", "Football", "Tennis"] * 8,
    "gender": ["Female", "Male"] * 12,
    "points": list(range(10, 250, 10)),
    "minutes": list(range(30, 270, 10)),
    "rating": [5 + (i % 5) for i in range(24)],
    "target": [100] * 24,
})

class StatisticalChartsTest(unittest.TestCase):
    def test_all_charts(self):
        charts = [
            nt.boxplot(DF, "points", by="sport"), nt.violin(DF, "points", by="sport"),
            nt.density(DF, "points", by="gender"), nt.correlation_heatmap(DF),
            nt.pairplot(DF, ["points", "minutes", "rating"]),
            nt.bubble(DF, "minutes", "points", "rating", hue="sport"),
            nt.lollipop(DF, "sport", "points"), nt.dotplot(DF, "sport", "points"),
            nt.dumbbell(DF.head(3), "sport", "minutes", "points"),
            nt.pareto(DF, "sport", "points"), nt.funnel(DF, "sport", "points"),
            nt.gauge(85959, 80000, label="Total points"),
            nt.bullet(DF.head(3), "sport", "points", "target"),
            nt.waterfall(DF.head(5), "sport", "points"),
            nt.combo(DF, "sport", "points", "rating"),
            nt.radar(DF, "sport", "rating", hue="gender"),
            nt.sparkline(DF, "date", "points"),
            nt.calendar_heatmap(DF, "date", "points"),
        ]
        self.assertEqual(len(charts), 18)
        for c in charts:
            self.assertFalse(c.data.empty, c.title); c.close()

    def test_numbers(self):
        p = nt.pareto(DF, "sport", "points")
        self.assertAlmostEqual(p.data["cumulative_pct"].iloc[-1], 100.0, places=6)
        g = nt.gauge(50, 100)
        self.assertEqual(g.data["pct"].iloc[0], 50.0)
        with self.assertRaises(nt.NeateloError):
            nt.boxplot(DF, "missing")

if __name__ == "__main__":
    unittest.main()
