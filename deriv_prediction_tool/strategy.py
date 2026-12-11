from __future__ import annotations

from collections.abc import Sequence


def crossover_signal(
    closes: Sequence[float], fast_window: int, slow_window: int
) -> str | None:
    """Return CALL/PUT only on a fast/slow SMA crossover."""
    if fast_window < 1 or slow_window <= fast_window:
        raise ValueError("slow_window must be greater than fast_window")
    if len(closes) < slow_window + 1:
        return None

    previous_fast = sum(closes[-fast_window - 1 : -1]) / fast_window
    previous_slow = sum(closes[-slow_window - 1 : -1]) / slow_window
    current_fast = sum(closes[-fast_window:]) / fast_window
    current_slow = sum(closes[-slow_window:]) / slow_window

    if previous_fast <= previous_slow and current_fast > current_slow:
        return "CALL"
    if previous_fast >= previous_slow and current_fast < current_slow:
        return "PUT"
    return None
