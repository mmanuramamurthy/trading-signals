import numpy as np
from dataclasses import dataclass
from typing import Literal

OverallSignal = Literal["STRONG BUY", "BUY", "NEUTRAL", "SELL", "STRONG SELL"]


@dataclass
class AggregatedSignal:
    overall: OverallSignal
    confidence: float
    buy_count: int
    sell_count: int
    neutral_count: int
    summary: str
    score: float  # -1 to +1


def _score(signal_type: str) -> int:
    if signal_type == "BUY":
        return 1
    if signal_type == "SELL":
        return -1
    return 0


def aggregate_signals(all_signals: list) -> AggregatedSignal:
    if not all_signals:
        return AggregatedSignal("NEUTRAL", 0, 0, 0, 0, "No signals computed", 0.0)

    scores = [_score(s.signal) for s in all_signals]
    buy_count = scores.count(1)
    sell_count = scores.count(-1)
    neutral_count = scores.count(0)
    total = len(scores)

    avg = float(np.mean(scores))
    dominant = max(buy_count, sell_count, neutral_count)
    confidence = round((dominant / total) * 100, 1)

    if avg >= 0.6:
        overall = "STRONG BUY"
    elif avg >= 0.2:
        overall = "BUY"
    elif avg <= -0.6:
        overall = "STRONG SELL"
    elif avg <= -0.2:
        overall = "SELL"
    else:
        overall = "NEUTRAL"

    summary = f"{buy_count}↑ Buy  {sell_count}↓ Sell  {neutral_count}→ Neutral  ({total} signals)"

    return AggregatedSignal(overall, confidence, buy_count, sell_count, neutral_count, summary, avg)
