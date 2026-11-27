from app.stats import percentile, spread_pct, uptime_pct


def test_percentile_basic():
    assert percentile(list(range(1, 101)), 95) == 95
    assert percentile(list(range(1, 101)), 99) == 99


def test_percentile_empty():
    assert percentile([], 95) is None


def test_percentile_single():
    assert percentile([42], 99) == 42


def test_uptime():
    assert uptime_pct([1, 1, 0, 1]) == 75.0
    assert uptime_pct([]) is None


def test_spread():
    assert spread_pct(40.0, 40.4) == 1.0