import time

import httpx

USD, UAH = 840, 980


def parse_mono(data) -> tuple[float, float]:
    for item in data:
        if item["currencyCodeA"] == USD and item["currencyCodeB"] == UAH:
            return float(item["rateBuy"]), float(item["rateSell"])
    raise ValueError("USD/UAH pair not found")


def parse_nbu(data) -> tuple[float, float]:
    rate = float(data[0]["rate"])
    return rate, rate


def parse_privat(data) -> tuple[float, float]:
    for item in data:
        if item["ccy"] == "USD" and item["base_ccy"] == "UAH":
            return float(item["buy"]), float(item["sale"])
    raise ValueError("USD/UAH pair not found")


TARGETS = {
    "monobank": {
        "url": "https://api.monobank.ua/bank/currency",
        "parse": parse_mono,
    },
    "nbu": {
        "url": "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode=USD&json",
        "parse": parse_nbu,
    },
    "privatbank": {
        "url": "https://api.privatbank.ua/p24api/pubinfo?exchange&coursid=5",
        "parse": parse_privat,
    },
}


async def probe(client: httpx.AsyncClient, name: str) -> dict:
    target = TARGETS[name]
    result = {
        "target": name,
        "status_code": None,
        "latency_ms": 0.0,
        "ok": 0,
        "schema_ok": None,
        "usd_buy": None,
        "usd_sell": None,
        "error": None,
    }
    start = time.perf_counter()
    try:
        resp = await client.get(target["url"], timeout=10)
        result["latency_ms"] = (time.perf_counter() - start) * 1000
        result["status_code"] = resp.status_code
        if resp.status_code == 200:
            try:
                buy, sell = target["parse"](resp.json())
                result.update(ok=1, schema_ok=1, usd_buy=buy, usd_sell=sell)
            except (ValueError, KeyError, TypeError, IndexError) as e:
                result.update(schema_ok=0, error=f"schema: {e}")
        else:
            result["error"] = f"http {resp.status_code}"
    except httpx.HTTPError as e:
        result["latency_ms"] = (time.perf_counter() - start) * 1000
        result["error"] = type(e).__name__
    return result