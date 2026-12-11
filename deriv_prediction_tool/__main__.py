from __future__ import annotations

import asyncio
import logging
import os

from .client import DerivClient
from .config import ConfigurationError, Settings
from .risk import DailyRisk
from .strategy import crossover_signal

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def load_dotenv() -> None:
    path = ".env"
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def verify_account_mode(client: DerivClient, settings: Settings) -> None:
    if not settings.enable_trading:
        return
    expected_virtual = settings.account_mode == "demo"
    if client.is_virtual != expected_virtual:
        actual = "demo" if client.is_virtual else "real"
        raise ConfigurationError(
            f"Selected {settings.account_mode} mode but the token authorized a {actual} account"
        )


async def run() -> None:
    load_dotenv()
    settings = Settings.from_env()
    risk = DailyRisk.load(
        settings.risk_state_path,
        settings.max_daily_trades,
        settings.max_daily_loss,
    )
    if risk.pending_contract_id is not None:
        logger.info("Checking pending contract %s", risk.pending_contract_id)

    async with DerivClient(settings.app_id, settings.api_token) as client:
        verify_account_mode(client, settings)
        if risk.pending_contract_id is not None:
            profit = await client.contract_profit(
                risk.pending_contract_id,
                timeout=max(settings.contract_duration * 60 + 120, 180),
            )
            risk.record_result(profit)
            logger.info("Recovered contract result: profit=%.2f", profit)

        last_candle_epoch: int | None = None
        while True:
            candles = await client.candles(
                settings.symbol,
                count=settings.slow_window + 3,
                granularity=settings.candle_granularity,
            )
            # The final candle may still be forming; do not use it as a signal.
            completed = candles[:-1]
            closes = [float(candle["close"]) for candle in completed]
            signal = crossover_signal(
                closes, settings.fast_window, settings.slow_window
            )
            candle_epoch = int(completed[-1]["epoch"]) if completed else None

            if (
                signal is not None
                and candle_epoch is not None
                and candle_epoch != last_candle_epoch
            ):
                last_candle_epoch = candle_epoch
                logger.info(
                    "Signal=%s symbol=%s candle_epoch=%s",
                    signal,
                    settings.symbol,
                    candle_epoch,
                )
                if settings.enable_trading:
                    if not risk.may_open_trade():
                        logger.warning(
                            "Risk limit reached; no further trades will be opened today"
                        )
                    else:
                        contract_id = await client.buy_contract(
                            symbol=settings.symbol,
                            currency=settings.currency,
                            contract_type=signal,
                            stake=settings.stake,
                            duration=settings.contract_duration,
                            duration_unit=settings.contract_duration_unit,
                        )
                        risk.mark_pending(contract_id)
                        profit = await client.contract_profit(
                            contract_id,
                            timeout=max(settings.contract_duration * 60 + 120, 180),
                        )
                        risk.record_result(profit)
                        logger.info(
                            "Contract %s settled; profit=%.2f daily_net=%.2f",
                            contract_id,
                            profit,
                            risk.net_profit,
                        )
            elif signal is None:
                logger.info("No crossover signal for %s", settings.symbol)

            await asyncio.sleep(settings.poll_seconds)


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("Stopped")


if __name__ == "__main__":
    main()
