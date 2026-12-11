import os
import unittest
from unittest.mock import patch

from deriv_prediction_tool.config import ConfigurationError, Settings


class SettingsTests(unittest.TestCase):
    def test_live_trading_requires_explicit_acknowledgment(self):
        environment = {
            "DERIV_APP_ID": "test-app",
            "DERIV_API_TOKEN": "test-token",
            "DERIV_ACCOUNT_MODE": "real",
            "ENABLE_TRADING": "true",
        }
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ConfigurationError, "Live trading requires"):
                Settings.from_env()

    def test_live_trading_accepts_explicit_acknowledgment(self):
        environment = {
            "DERIV_APP_ID": "test-app",
            "DERIV_API_TOKEN": "test-token",
            "DERIV_ACCOUNT_MODE": "real",
            "ENABLE_TRADING": "true",
            "ALLOW_REAL_TRADING": "I_ACCEPT_THE_RISK",
        }
        with patch.dict(os.environ, environment, clear=True):
            self.assertTrue(Settings.from_env().enable_trading)

    def test_signal_only_mode_does_not_require_a_token(self):
        with patch.dict(os.environ, {"DERIV_APP_ID": "test-app"}, clear=True):
            settings = Settings.from_env()
        self.assertFalse(settings.enable_trading)
        self.assertEqual(settings.api_token, "")


if __name__ == "__main__":
    unittest.main()
