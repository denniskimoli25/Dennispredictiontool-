from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class DailyRisk:
    path: Path
    max_trades: int
    max_loss: float
    trades: int = 0
    net_profit: float = 0.0
    pending_contract_id: int | None = None

    @classmethod
    def load(cls, path: Path, max_trades: int, max_loss: float) -> DailyRisk:
        risk = cls(path=path, max_trades=max_trades, max_loss=max_loss)
        if not path.exists():
            return risk

        state = json.loads(path.read_text(encoding="utf-8"))
        today = datetime.now(timezone.utc).date().isoformat()
        if state.get("date") == today:
            risk.trades = int(state["trades"])
            risk.net_profit = float(state["net_profit"])
        pending = state.get("pending_contract_id")
        risk.pending_contract_id = int(pending) if pending is not None else None
        return risk

    def may_open_trade(self) -> bool:
        return (
            self.pending_contract_id is None
            and self.trades < self.max_trades
            and self.net_profit > -self.max_loss
        )

    def mark_pending(self, contract_id: int) -> None:
        if self.pending_contract_id is not None:
            raise RuntimeError("Cannot open a trade while another contract is pending")
        self.pending_contract_id = contract_id
        self._save()

    def record_result(self, profit: float) -> None:
        self.trades += 1
        self.net_profit += profit
        self.pending_contract_id = None
        self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "date": datetime.now(timezone.utc).date().isoformat(),
            "trades": self.trades,
            "net_profit": self.net_profit,
            "pending_contract_id": self.pending_contract_id,
        }
        temporary_path = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary_path.replace(self.path)
