import unittest

from deriv_prediction_tool.strategy import crossover_signal


class CrossoverSignalTests(unittest.TestCase):
    def test_requires_enough_completed_closes(self):
        self.assertIsNone(crossover_signal([1, 2, 3], fast_window=2, slow_window=3))

    def test_detects_upward_cross(self):
        self.assertEqual(
            crossover_signal([0, 0, 0, 10], fast_window=2, slow_window=3),
            "CALL",
        )

    def test_detects_downward_cross(self):
        self.assertEqual(
            crossover_signal([10, 10, 10, 0], fast_window=2, slow_window=3),
            "PUT",
        )

    def test_does_not_repeat_without_a_new_cross(self):
        self.assertIsNone(
            crossover_signal([0, 0, 10, 10], fast_window=2, slow_window=3)
        )


if __name__ == "__main__":
    unittest.main()
