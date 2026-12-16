import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from inventory import Inventory


class InventoryTest(unittest.TestCase):
    def test_add_and_remove(self):
        stock = Inventory()
        stock.add("apple", 5)
        stock.remove("apple", 2)
        self.assertEqual(stock.items(), {"apple": 3})
