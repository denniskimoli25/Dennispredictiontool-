from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigurationError(ValueError):
    """Raised when required bot settings are missing or invalid."""


def _read_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer") from exc


def _read_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a number") from exc


@dataclass(frozen=True)
class Settings:
    app_id: str
    api_token: str
    symbol: str
    currency: str
    account_mode: str
    enable_trading: bool
    allow_real_trading: str
    stake: float
    max_stake: float
    contract_duration: int
    contract_duration_unit: str
    fast_window: int
    slow_window: int
    candle_granularity: int
    poll_seconds: int
    max_daily_trades: int
    max_daily_loss: float
    risk_state_path: Path

    @classmethod
    def from_env(cls) -> Settings:
        app_id = os.getenv("DERIV_APP_ID", "").strip()
        if not app_id:
            raise ConfigurationError("DERIV_APP_ID is required")

        mode = os.getenv("DERIV_ACCOUNT_MODE", "demo").strip().lower()
        if mode not in {"demo", "real"}:
            raise ConfigurationError("DERIV_ACCOUNT_MODE must be 'demo' or 'real'")

        enable_trading = os.getenv("ENABLE_TRADING", "false").strip().lower() in {
            "1",
            "true",
            "yes",
        }
        api_token = os.getenv("DERIV_API_TOKEN", "").strip()
        real_ack = os.getenv("ALLOW_REAL_TRADING", "").strip()
        stake = _read_float("STAKE", 1.0)
        max_stake = _read_float("MAX_STAKE", 5.0)
        fast_window = _read_int("FAST_WINDOW", 5)
        slow_window = _read_int("SLOW_WINDOW", 20)
        contract_duration = _read_int("CONTRACT_DURATION", 5)
        granularity = _read_int("CANDLE_GRANULARITY", 60)
        poll_seconds = _read_int("POLL_SECONDS", 30)
        max_daily_trades = _read_int("MAX_DAILY_TRADES", 10)
        max_daily_loss = _read_float("MAX_DAILY_LOSS", 10.0)

        if stake <= 0 or max_stake <= 0 or stake > max_stake:
            raise ConfigurationError("STAKE must be positive and no greater than MAX_STAKE")
        if fast_window < 1 or slow_window <= fast_window:
            raise ConfigurationError("SLOW_WINDOW must be greater than FAST_WINDOW")
        if contract_duration < 1 or granularity < 1 or poll_seconds < 1:
            raise ConfigurationError("Duration, granularity, and poll interval must be positive")
        if max_daily_trades < 1 or max_daily_loss <= 0:
            raise ConfigurationError("Daily trade and loss limits must be positive")
        if enable_trading and not api_token:
            raise ConfigurationError("DERIV_API_TOKEN is required when ENABLE_TRADING=true")
        if enable_trading and mode == "real" and real_ack != "I_ACCEPT_THE_RISK":
            raise ConfigurationError(
                "Live trading requires ALLOW_REAL_TRADING=I_ACCEPT_THE_RISK"
            )

        unit = os.getenv("CONTRACT_DURATION_UNIT", "m").strip().lower()
        if unit not in {"t", "s", "m", "h", "d"}:
            raise ConfigurationError("CONTRACT_DURATION_UNIT must be t, s, m, h, or d")

        return cls(
            app_id=app_id,
            api_token=api_token,
            symbol=os.getenv("DERIV_SYMBOL", "R_100").strip(),
            currency=os.getenv("DERIV_CURRENCY", "USD").strip(),
            account_mode=mode,
            enable_trading=enable_trading,
            allow_real_trading=real_ack,
            stake=stake,
            max_stake=max_stake,
            contract_duration=contract_duration,
            contract_duration_unit=unit,
            fast_window=fast_window,
            slow_window=slow_window,
            candle_granularity=granularity,
            poll_seconds=poll_seconds,
            max_daily_trades=max_daily_trades,
            max_daily_loss=max_daily_loss,
            risk_state_path=Path(os.getenv("RISK_STATE_PATH", "data/daily_state.json")),
        )
