import math


def percentile(values: list[float], p: float) -> float | None:
    """Nearest-rank percentile."""
    if not values:
        return None
    s = sorted(values)
    k = max(0, math.ceil(p / 100 * len(s)) - 1)
    return s[k]


def uptime_pct(oks: list[int]) -> float | None:
    if not oks:
        return None
    return round(sum(oks) / len(oks) * 100, 2)


def spread_pct(buy: float, sell: float) -> float:
    return round((sell - buy) / buy * 100, 3)