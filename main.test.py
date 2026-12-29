"""Tests for the pure helpers in bot.py and the receipt copy in main.py."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bot
import main as entrypoint


class TestSizing(unittest.TestCase):
    def test_qty_for_notional(self):
        self.assertEqual(bot.qty_for_notional(1250, 100000), "0.0125")
        self.assertAlmostEqual(float(bot.qty_for_notional(1250, 3333)), 1250 / 3333, places=6)

    def test_qty_rejects_bad_price(self):
        with self.assertRaises(ValueError):
            bot.qty_for_notional(1250, 0)


class TestTagging(unittest.TestCase):
    def test_order_tag(self):
        self.assertEqual(bot.order_tag("abcd1234", 7), "mf1.abcd1234.7")

    def test_order_tag_rejects_bad_commit(self):
        with self.assertRaises(ValueError):
            bot.order_tag("short", 1)


class TestPlan(unittest.TestCase):
    def test_plan_shape(self):
        prices = {"BTC-USD": 100000.0, "ETH-USD": 3000.0, "SOL-USD": 150.0}
        plan = bot.build_plan(prices, "abcd1234")
        self.assertEqual(len(plan), 12)
        symbols = [o["symbol"] for o in plan]
        self.assertEqual(symbols.count("BTC-USD"), 5)
        self.assertEqual(symbols.count("ETH-USD"), 4)
        self.assertEqual(symbols.count("SOL-USD"), 3)
        self.assertTrue(all(o["asset_class"] == "crypto" for o in plan))
        self.assertTrue(all(o["side"] == "buy" and o["type"] == "market" for o in plan))
        tags = [o["client_order_id"] for o in plan]
        self.assertEqual(tags, [f"mf1.abcd1234.{i}" for i in range(1, 13)])
        self.assertAlmostEqual(bot.total_notional(plan, prices), 15000, delta=1)


class TestReceiptCopy(unittest.TestCase):
    def test_copy_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "PREDICTED.json")
            with open(src, "w") as f:
                json.dump({"handle": "example"}, f)
            out = os.path.join(tmp, "output")
            dest = entrypoint.copy_receipt(source=src, output_dir=out)
            self.assertEqual(dest, os.path.join(out, "PREDICTED.json"))
            with open(dest) as f:
                self.assertEqual(json.load(f), {"handle": "example"})

    def test_copy_receipt_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = entrypoint.copy_receipt(
                source=os.path.join(tmp, "nope.json"),
                output_dir=os.path.join(tmp, "output"))
            self.assertIsNone(dest)


if __name__ == "__main__":
    unittest.main()
