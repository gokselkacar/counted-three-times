"""Contracts for this demonstration, including failure cases for the naive checker."""
from contextlib import closing
import sqlite3
import unittest

from proof import ORDERS, LINES, load, run


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run()

    def test_aggregates_and_lineage(self):
        base = self.data["base"]
        self.assertEqual(base["check"]["once"], 10500)
        self.assertEqual(base["cases"]["join"]["cents"], 21000)
        self.assertEqual(base["cases"]["distinct"]["cents"], 6500)
        for key, sample in self.data.items():
            for method, case in sample["cases"].items():
                values = [r[1] for r in case["rows"]]
                self.assertEqual(case["cents"], sum(set(values) if method == "distinct" else values))
                if method == "orders" or method == "until":
                    self.assertEqual(case["rows"], sample["check"]["rows"])
                if method in ("join", "distinct"):
                    self.assertCountEqual([(i, line) for i, _, line in case["rows"]],
                                          [(i, line) for i, line, _ in sample["lines"]])

    def test_extra_free_line_only_inflates_join(self):
        before, after = (self.data[key]["cases"] for key in ("base", "extra"))
        for key in before:
            self.assertEqual(after[key]["cents"] - before[key]["cents"],
                             4000 if key == "join" else 0)

    def test_empty_order_is_real_but_lost_by_inner_join(self):
        empty = self.data["empty"]["cases"]
        self.assertEqual(empty["orders"]["cents"], 12000)
        self.assertEqual(empty["join"], self.data["base"]["cases"]["join"])
        self.assertEqual(empty["distinct"], self.data["base"]["cases"]["distinct"])

    def test_midnight_belongs_to_the_next_day(self):
        cases = self.data["day"]["cases"]
        self.assertEqual(cases["until"]["rows"], self.data["base"]["check"]["rows"])
        self.assertEqual(cases["through"]["cents"] - cases["until"]["cents"], 3000)

    def test_checker_both_directions_and_one_cent_counterexample(self):
        sample = self.data["checker"]
        bad, good = [sample["cases"][k] for k in ("goods", "buckets")]
        self.assertTrue(bad["accepted"])
        self.assertNotEqual([r[0] for r in bad["rows"]], [r[0] for r in sample["check"]["rows"]])
        self.assertFalse(good["accepted"])
        self.assertEqual(good["cents"], sample["check"]["once"])
        edited = self.data["penny"]
        self.assertEqual(edited["check"]["once"], sample["check"]["once"] + 1)
        self.assertEqual(edited["cases"]["goods"]["cents"], edited["check"]["once"] - 1)
        self.assertEqual(edited["cases"]["buckets"]["cents"], edited["check"]["once"])

    def test_read_only_after_setup(self):
        with closing(sqlite3.connect(":memory:")) as db:
            load(db, ORDERS, LINES)
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                db.execute("DELETE FROM items")


if __name__ == "__main__":
    unittest.main()
