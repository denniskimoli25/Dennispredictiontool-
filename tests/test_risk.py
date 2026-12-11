import tempfile
import unittest
from pathlib import Path

from deriv_prediction_tool.risk import DailyRisk


class DailyRiskTests(unittest.TestCase):
    def test_daily_loss_limit_stops_new_trades(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "risk.json"
            risk = DailyRisk.load(path, max_trades=10, max_loss=5)
            self.assertTrue(risk.may_open_trade())
            risk.mark_pending(123)
            self.assertFalse(risk.may_open_trade())
            risk.record_result(-5)
            self.assertFalse(risk.may_open_trade())

    def test_pending_contract_and_daily_totals_survive_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "risk.json"
            risk = DailyRisk.load(path, max_trades=10, max_loss=5)
            risk.mark_pending(456)

            restored = DailyRisk.load(path, max_trades=10, max_loss=5)
            self.assertEqual(restored.pending_contract_id, 456)
            self.assertFalse(restored.may_open_trade())
            restored.record_result(1.25)

            final = DailyRisk.load(path, max_trades=10, max_loss=5)
            self.assertEqual(final.trades, 1)
            self.assertEqual(final.net_profit, 1.25)
            self.assertIsNone(final.pending_contract_id)


if __name__ == "__main__":
    unittest.main()
