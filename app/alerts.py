import os
from dataclasses import dataclass, field

import httpx


@dataclass
class Config:
    token: str = ""
    chat_id: str = ""
    latency_ms: float = 2000
    fail_threshold: int = 3
    usd_above: float | None = None


def load_config() -> Config:
    usd = os.getenv("USD_ALERT_ABOVE", "").strip()
    return Config(
        token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
        latency_ms=float(os.getenv("LATENCY_THRESHOLD_MS", "2000")),
        fail_threshold=int(os.getenv("FAIL_THRESHOLD", "3")),
        usd_above=float(usd) if usd else None,
    )


@dataclass
class AlertState:
    fails: dict = field(default_factory=dict)   # target -> підряд збоїв
    active: set = field(default_factory=set)    # {(target, kind)} активні алерти


def evaluate(state: AlertState, r: dict, cfg: Config) -> list[str]:
    """Чиста функція: приймає результат перевірки, повертає список повідомлень."""
    msgs: list[str] = []
    t = r["target"]

    def raise_(kind: str, text: str) -> None:
        if (t, kind) not in state.active:
            state.active.add((t, kind))
            msgs.append(text)

    def clear(kind: str, text: str | None = None) -> None:
        if (t, kind) in state.active:
            state.active.discard((t, kind))
            if text:
                msgs.append(text)

    # 1. Недоступність (мережа або HTTP-помилка; збій схеми окремо)
    if r["ok"] or r["schema_ok"] == 0:
        state.fails[t] = 0
        clear("down", f"✅ {t}: API відновився")
    else:
        state.fails[t] = state.fails.get(t, 0) + 1
        if state.fails[t] >= cfg.fail_threshold:
            msgs_text = f"🔴 {t}: API недоступний ({state.fails[t]} перевірок поспіль). {r['error']}"
            raise_("down", msgs_text)

    # 2. Збій схеми JSON
    if r["schema_ok"] == 0:
        raise_("schema", f"⚠️ {t}: змінилась схема відповіді. {r['error']}")
    elif r["ok"]:
        clear("schema", f"✅ {t}: схема відповіді знову коректна")

    # 3. Висока латентність
    if r["ok"]:
        if r["latency_ms"] > cfg.latency_ms:
            raise_("slow", f"🐢 {t}: відповідь {r['latency_ms']:.0f} мс (поріг {cfg.latency_ms:.0f} мс)")
        else:
            clear("slow", f"✅ {t}: латентність у нормі ({r['latency_ms']:.0f} мс)")

    # 4. Курс USD вище порога
    if cfg.usd_above is not None and r["usd_sell"] is not None:
        if r["usd_sell"] > cfg.usd_above:
            raise_("rate", f"💵 {t}: USD продаж {r['usd_sell']} > {cfg.usd_above}")
        else:
            clear("rate", f"💵 {t}: USD продаж {r['usd_sell']} знову нижче {cfg.usd_above}")

    return msgs


async def send_telegram(client: httpx.AsyncClient, cfg: Config, text: str) -> None:
    if not cfg.token or not cfg.chat_id:
        print(f"[ALERT] {text}")  # без токена просто друкуємо в консоль
        return
    try:
        await client.post(
            f"https://api.telegram.org/bot{cfg.token}/sendMessage",
            json={"chat_id": cfg.chat_id, "text": text},
            timeout=10,
        )
    except httpx.HTTPError as e:
        # не друкуємо сам виняток: в URL є токен
        print(f"[ALERT] telegram send failed: {type(e).__name__}")