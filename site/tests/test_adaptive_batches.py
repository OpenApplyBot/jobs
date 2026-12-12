from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_batches import ordered_map


class BatchTests(unittest.TestCase):
    @patch("adaptive_batches.capacity", return_value=3)
    def test_preserve_order_and_tail(self, _):
        for size in (0, 1, 5, 103):
            items = list(range(-size, 0))
            self.assertEqual(list(ordered_map(abs, items, enabled=True, stage="test", batch_size=5)), list(map(abs, items)))

    @patch("adaptive_batches.capacity", return_value=2)
    def test_propagate_bad_record(self, _):
        with self.assertRaises(ValueError):
            list(ordered_map(int, ["1", "bad"], enabled=True, stage="test", batch_size=1))
