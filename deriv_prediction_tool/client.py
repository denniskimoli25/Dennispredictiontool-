from __future__ import annotations

import asyncio
import json
from urllib.parse import quote

import websockets


class DerivAPIError(RuntimeError):
    """Raised when Deriv returns an API error."""


class DerivClient:
    def __init__(self, app_id: str, token: str = "") -> None:
        self.url = f"wss://ws.derivws.com/websockets/v3?app_id={quote(app_id)}"
        self.token = token
        self.socket = None
        self.request_id = 0
        self.is_virtual: bool | None = None

    async def __aenter__(self) -> DerivClient:
        self.socket = await websockets.connect(self.url, ping_interval=20)
        if self.token:
            response = await self.request({"authorize": self.token})
            account = response["authorize"]
            self.is_virtual = bool(int(account["is_virtual"]))
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        if self.socket is not None:
            await self.socket.close()

    async def request(self, payload: dict) -> dict:
        if self.socket is None:
            raise RuntimeError("Deriv websocket is not connected")

        self.request_id += 1
        request_id = self.request_id
        request = {**payload, "req_id": request_id}
        await self.socket.send(json.dumps(request))
        while True:
            message = json.loads(await self.socket.recv())
            if message.get("req_id") != request_id:
                continue
            if "error" in message:
                error = message["error"]
                raise DerivAPIError(f"{error.get('code', 'APIError')}: {error.get('message', 'Unknown error')}")
            return message

    async def candles(self, symbol: str, count: int, granularity: int) -> list[dict]:
        response = await self.request(
            {
                "ticks_history": symbol,
                "adjust_start_time": 1,
                "count": count,
                "end": "latest",
                "style": "candles",
                "granularity": granularity,
            }
        )
        return response["candles"]

    async def buy_contract(
        self,
        symbol: str,
        currency: str,
        contract_type: str,
        stake: float,
        duration: int,
        duration_unit: str,
    ) -> int:
        proposal_response = await self.request(
            {
                "proposal": 1,
                "amount": stake,
                "basis": "stake",
                "contract_type": contract_type,
                "currency": currency,
                "duration": duration,
                "duration_unit": duration_unit,
                "symbol": symbol,
            }
        )
        proposal = proposal_response["proposal"]
        buy_response = await self.request(
            {"buy": proposal["id"], "price": proposal["ask_price"]}
        )
        return int(buy_response["buy"]["contract_id"])

    async def contract_profit(self, contract_id: int, timeout: float) -> float:
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            response = await self.request(
                {"proposal_open_contract": 1, "contract_id": contract_id}
            )
            contract = response["proposal_open_contract"]
            if contract.get("is_sold") or contract.get("status") in {"won", "lost", "sold"}:
                return float(contract["profit"])
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError(
                    f"Timed out waiting for contract {contract_id}; check its status in Deriv"
                )
            await asyncio.sleep(2)
