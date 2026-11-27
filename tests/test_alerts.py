from app.alerts import AlertState, Config, evaluate


def res(ok=1, latency=100.0, schema_ok=1, usd_sell=None, error=None, target="monobank"):
    return {
        "target": target, "status_code": 200 if ok else None, "latency_ms": latency,
        "ok": ok, "schema_ok": schema_ok if ok or schema_ok == 0 else None,
        "usd_buy": None, "usd_sell": usd_sell, "error": error,
    }


def test_healthy_no_alerts():
    assert evaluate(AlertState(), res(), Config()) == []


def test_down_alert_after_threshold_once_and_recovery():
    s, cfg = AlertState(), Config(fail_threshold=3)
    down = res(ok=0, schema_ok=None, error="ConnectTimeout")
    assert evaluate(s, down, cfg) == []
    assert evaluate(s, down, cfg) == []
    assert len(evaluate(s, down, cfg)) == 1       # 3-тя підряд -> алерт
    assert evaluate(s, down, cfg) == []           # без дублювання
    msgs = evaluate(s, res(), cfg)
    assert len(msgs) == 1 and "відновився" in msgs[0]


def test_failure_streak_resets_on_success():
    s, cfg = AlertState(), Config(fail_threshold=3)
    down = res(ok=0, schema_ok=None, error="x")
    evaluate(s, down, cfg)
    evaluate(s, down, cfg)
    evaluate(s, res(), cfg)
    assert evaluate(s, down, cfg) == []           # лічильник почався заново


def test_slow_alert_once_then_clears():
    s, cfg = AlertState(), Config(latency_ms=2000)
    assert len(evaluate(s, res(latency=2500), cfg)) == 1
    assert evaluate(s, res(latency=3000), cfg) == []
    assert len(evaluate(s, res(latency=100), cfg)) == 1   # повідомлення про норму


def test_schema_failure_alert():
    s = AlertState()
    msgs = evaluate(s, res(ok=0, schema_ok=0, error="schema: x"), Config())
    assert len(msgs) == 1 and "схема" in msgs[0]


def test_rate_alert_threshold():
    s, cfg = AlertState(), Config(usd_above=45.0)
    assert evaluate(s, res(usd_sell=44.9), cfg) == []
    assert len(evaluate(s, res(usd_sell=45.1), cfg)) == 1
    assert evaluate(s, res(usd_sell=45.2), cfg) == []


def test_rate_alert_disabled_by_default():
    assert evaluate(AlertState(), res(usd_sell=999), Config()) == []