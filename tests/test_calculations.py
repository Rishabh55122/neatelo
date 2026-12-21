import unittest

import pandas as pd

import neatelo as nt
from neatelo.calculations import (aggregate, cagr, correlation, describe_series,
                                  group_aggregate, outliers_iqr, percentage_change,
                                  percentage_share, top_n, z_scores)
from neatelo.utils import NeateloError, to_dataframe

DF = pd.DataFrame({"Product": ["A", "A", "B", "C"], "Revenue": [100, 50, 300, 50]})


class ValidationTest(unittest.TestCase):
    def test_inputs(self):
        self.assertEqual(to_dataframe({"a": [1]}).shape, (1, 1))
        self.assertEqual(to_dataframe(pd.Series([1, 2], name="x")).columns[0], "x")
        self.assertEqual(to_dataframe([1, 2]).columns[0], "value")
        with self.assertRaises(NeateloError):
            to_dataframe(pd.DataFrame())
        with self.assertRaises(NeateloError):
            aggregate(DF, "Nope")
        original = DF.copy()
        group_aggregate(DF, "Product", "Revenue")
        pd.testing.assert_frame_equal(DF, original)  # never mutated


class AggregationTest(unittest.TestCase):
    def test_group_and_top(self):
        grouped = group_aggregate(DF, "Product", "Revenue", "sum")
        self.assertEqual(list(grouped["Product"]), ["B", "A", "C"])
        self.assertEqual(list(grouped["value"]), [300, 150, 50])
        top = top_n(DF, "Product", "Revenue", n=2)
        self.assertAlmostEqual(top["share_pct"].iloc[0], 60.0)
        self.assertEqual(aggregate(DF, "Revenue", "mean"), 125.0)
        with self.assertRaises(NeateloError):
            aggregate(DF, "Revenue", "bogus")

    def test_share_zero_total(self):
        self.assertTrue((percentage_share([0, 0]) == 0).all())


class GrowthStatsTest(unittest.TestCase):
    def test_growth(self):
        self.assertEqual(percentage_change(150, 100), 50.0)
        self.assertIsNone(percentage_change(150, 0))
        self.assertAlmostEqual(cagr(100, 121, 2), 10.0)
        self.assertIsNone(cagr(0, 121, 2))

    def test_stats(self):
        stats = describe_series([1, 2, 3, 4, 100])
        self.assertEqual(stats["median"], 3.0)
        self.assertEqual(outliers_iqr([1, 2, 3, 4, 100])["outlier_count"], 1)
        self.assertTrue((z_scores([5, 5, 5]) == 0).all())
        corr = correlation(pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6]}), "x", "y")
        self.assertAlmostEqual(corr, 1.0)
        self.assertIsNotNone(nt.calc)  # exposed as nt.calc
