import tempfile, unittest
from pathlib import Path
import pandas as pd
import neatelo as nt

DF = pd.DataFrame({
    "Product": ["A","A","B","B","C","C"],
    "Region": ["North","South","North","South","North","South"],
    "Revenue": [100,50,300,100,50,50],
    "Target": [90,60,250,120,40,60],
})

class TablesTest(unittest.TestCase):
    def test_all_tables(self):
        tables = [
            nt.data_table(DF, ["Product","Revenue"], sort_by="Revenue"),
            nt.pivot_table(DF, "Product", "Region", "Revenue"),
            nt.crosstab(DF, "Product", "Region"),
            nt.crosstab(DF, "Product", "Region", normalize="row"),
            nt.ranking_table(DF, "Product", "Revenue"),
            nt.describe_table(DF),
            nt.data_quality_table(DF),
            nt.kpi_table({"Revenue": (650, 620), "Orders": 6}),
            nt.variance_table(DF, "Product", "Revenue", "Target"),
            nt.abc_table(DF, "Product", "Revenue"),
        ]
        for t in tables:
            self.assertIsInstance(t, nt.Table)
            self.assertFalse(t.data.empty, t.title)

    def test_numbers(self):
        pivot = nt.pivot_table(DF, "Product", "Region", "Revenue").data
        self.assertEqual(pivot.loc[pivot["Product"]=="Total","Total"].iloc[0], 650)
        rank = nt.ranking_table(DF, "Product", "Revenue").data
        self.assertEqual(rank.iloc[0]["Product"], "B")
        self.assertAlmostEqual(rank["share_pct"].sum(), 100.0, places=1)
        abc = nt.abc_table(DF, "Product", "Revenue").data
        self.assertEqual(abc.iloc[0]["class"], "A")
        kpi = nt.kpi_table({"Revenue": (650, 620)}).data
        self.assertEqual(kpi.iloc[0]["status"], "Achieved")

    def test_kpis_and_export(self):
        self.assertEqual(nt.calc.conversion_rate(25, 100), 25.0)
        self.assertIsNone(nt.calc.conversion_rate(5, 0))
        self.assertEqual(nt.calc.average_order_value(650, 5), 130.0)
        with tempfile.TemporaryDirectory() as tmp:
            t = nt.ranking_table(DF, "Product", "Revenue")
            self.assertTrue(t.to_excel(Path(tmp)/"r.xlsx").exists())
            self.assertTrue(t.to_csv(Path(tmp)/"r.csv").exists())
            self.assertIn("Top Product", t.to_html())

    def test_errors(self):
        with self.assertRaises(nt.NeateloError):
            nt.pivot_table(DF, "Nope", "Region", "Revenue")
        with self.assertRaises(nt.NeateloError):
            nt.kpi_table({})

if __name__ == "__main__":
    unittest.main()
