import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from inventory import Inventory


class HiddenInventoryTest(unittest.TestCase):
    def test_empty_items_disappear(self):
        stock = Inventory()
        stock.add("apple", 3)
        stock.remove("apple", 3)
        self.assertEqual(stock.items(), {})

    def test_cannot_remove_more_than_stock(self):
        stock = Inventory()
        stock.add("apple", 1)
        with self.assertRaises(ValueError):
            stock.remove("apple", 2)
        self.assertEqual(stock.items(), {"apple": 1})

    def test_rejects_negative_quantities(self):
        stock = Inventory()
        with self.assertRaises(ValueError):
            stock.add("apple", -1)
        with self.assertRaises(ValueError):
            stock.remove("apple", -1)
        self.assertEqual(stock.items(), {})
