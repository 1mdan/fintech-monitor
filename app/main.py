import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

load_dotenv()

from . import db
from .alerts import AlertState, evaluate, load_config, send_telegram
from .probes import TARGETS, probe
from .stats import percentile, spread_pct, uptime_pct

INTERVAL_SEC = 65  # Monobank: ліміт 1 запит/60 с
STATIC_DIR = Path(__file__).parent / "static"


async def collector_loop():
    cfg = load_config()
    state = AlertState()
    async with httpx.AsyncClient() as client:
        while True:
            results = await asyncio.gather(*(probe(client, n) for n in TARGETS))
            for r in results:
                db.save_probe(r)
                for msg in evaluate(state, r, cfg):
                    await send_telegram(client, cfg, msg)
            await asyncio.sleep(INTERVAL_SEC)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    task = asyncio.create_task(collector_loop())
    yield
    task.cancel()


app = FastAPI(title="Fintech Monitor", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/summary")
def summary(hours: int = 24):
    out = {}
    for name in TARGETS:
        rows = db.fetch_probes(name, hours)
        lat = [r["latency_ms"] for r in rows]
        last_rate = next((r for r in reversed(rows) if r["usd_buy"]), None)
        out[name] = {
            "checks": len(rows),
            "uptime_pct": uptime_pct([r["ok"] for r in rows]),
            "p95_ms": percentile(lat, 95),
            "p99_ms": percentile(lat, 99),
            "error_5xx": sum(1 for r in rows if (r["status_code"] or 0) >= 500),
            "schema_failures": sum(1 for r in rows if r["schema_ok"] == 0),
            "usd_buy": last_rate["usd_buy"] if last_rate else None,
            "usd_sell": last_rate["usd_sell"] if last_rate else None,
            "spread_pct": spread_pct(last_rate["usd_buy"], last_rate["usd_sell"])
            if last_rate else None,
        }
    return out


@app.get("/api/history/{target}")
def history(target: str, hours: int = 24):
    if target not in TARGETS:
        raise HTTPException(404, "unknown target")
    return [dict(r) for r in db.fetch_probes(target, hours)]