# Fintech Monitor

<div align="center">

**Real-time SLA, latency, schema integrity, and USD/UAH FX monitor for Ukrainian banking APIs.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4.7-FF6384?style=flat-square&logo=chartdotjs&logoColor=white)
<<<<<<< HEAD
=======
![CI](https://github.com/1mdan/fintech-monitor/actions/workflows/ci.yml/badge.svg)
>>>>>>> b93424a (docs: add CI badge and dashboard screenshot)

</div>

---

<<<<<<< HEAD
<img width="1362" height="886" alt="image" src="https://github.com/user-attachments/assets/2f578473-1b49-48e6-ba0a-e13a722abceb" />

=======
<div>

![Dashboard](docs/dashboard.png)

</div>
>>>>>>> b93424a (docs: add CI badge and dashboard screenshot)

**Fintech Monitor** is a lightweight observability service that continuously probes public currency endpoints of **Monobank**, **NBU (National Bank of Ukraine)**, and **PrivatBank**. It records latency, HTTP availability, JSON schema health, and USD/UAH exchange rates in SQLite, visualizes them on a live dark-mode dashboard, and dispatches deduplicated alerts with recovery notifications to Telegram.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Running the App](#running-the-app)
- [API Reference](#api-reference)
- [Alerting Logic](#alerting-logic)
- [Project Structure](#project-structure)
- [Testing](#testing)

---

## Features

- **Concurrent Multi-Provider Probing** — Polls Monobank, NBU, and PrivatBank asynchronously every `65s` (respecting Monobank's 1 req/60s rate limit).
- **SLA & Latency Analytics** — Calculates availability (`uptime_pct`), `P95` / `P99` latency (nearest-rank percentile), `5xx` error counts, and JSON schema failure counts over configurable time windows (`1h`, `6h`, `24h`).
- **USD/UAH Rate & Spread Tracking** — Parses buy/sell rates from each provider and computes the bid-ask spread (`spread_pct`).
- **Stateful Telegram Alerting** — Triggers alerts for consecutive outages, high latency, schema drift, and optional USD sell-rate thresholds, with automatic deduplication and recovery notifications (`✅`). Falls back to console logging when Telegram credentials are omitted.
- **Zero-Build Web Dashboard** — Responsive dark-themed UI served directly by FastAPI with Chart.js time-series & bar charts and 30-second auto-refresh.
- **Self-Contained Storage** — Persists probe history in a local SQLite database (`data/monitor.db`) with indexed `(target, ts)` lookups.

---

## Architecture

```mermaid
flowchart LR
    C["collector_loop (65s)"] -->|async GET| M["Monobank API"]
    C -->|async GET| N["NBU API"]
    C -->|async GET| P["PrivatBank API"]

    C -->|save_probe| DB[("SQLite<br/>data/monitor.db")]
    C -->|evaluate| A["AlertState"]
    A -->|send_telegram| TG["Telegram Bot API / stdout"]

    UI["Web Dashboard<br/>(Chart.js)"] -->|GET /api/summary<br/>GET /api/history/:target| API["FastAPI<br/>(app/main.py)"]
    API -->|fetch_probes| DB
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, HTTPX (`asyncio`), `python-dotenv` |
| **Database** | SQLite (`sqlite3`) |
| **Frontend** | HTML5, CSS3, Vanilla JS, Chart.js 4.4.7 (CDN) |
| **Testing** | `pytest`, `pytest-asyncio` |

---

## Getting Started

### Prerequisites

- **Python 3.11+**

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/1mdan/fintech-monitor.git
   cd fintech-monitor
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   ```

   - **Windows (PowerShell):**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
<<<<<<< HEAD
   pip install python-dotenv
=======
>>>>>>> b93424a (docs: add CI badge and dashboard screenshot)
   ```

### Configuration

Copy `.env.example` to `.env` and adjust the values as needed:

```bash
cp .env.example .env
```

| Variable | Description | Default |
| :--- | :--- | :--- |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token for alert delivery (logs to stdout if empty) | `""` |
| `TELEGRAM_CHAT_ID` | Target Telegram chat or channel ID | `""` |
| `LATENCY_THRESHOLD_MS` | Latency threshold in milliseconds before triggering a slow alert | `2000` |
| `FAIL_THRESHOLD` | Consecutive failed checks required before triggering a down alert | `3` |
| `USD_ALERT_ABOVE` | Optional USD sell-rate threshold; triggers an alert when exceeded | *disabled* |

### Running the App

Start the FastAPI server with Uvicorn:

```bash
uvicorn app.main:app --reload
```

Once running, open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser to view the live dashboard, or **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)** for interactive OpenAPI documentation.

---

## API Reference

### `GET /api/summary`

Returns aggregated SLA metrics and the latest USD/UAH rates for all monitored targets.

**Query Parameters:**
- `hours` (`int`, default `24`) — Lookback window in hours.

**Example Response:**

```json
{
  "monobank": {
    "checks": 120,
    "uptime_pct": 100.0,
    "p95_ms": 215.4,
    "p99_ms": 310.8,
    "error_5xx": 0,
    "schema_failures": 0,
    "usd_buy": 41.2,
    "usd_sell": 41.8,
    "spread_pct": 1.456
  },
  "nbu": { ... },
  "privatbank": { ... }
}
```

### `GET /api/history/{target}`

Returns raw chronological probe records for a specific target over the requested window.

**Path Parameters:**
- `target` — One of `monobank`, `nbu`, `privatbank` (returns `404` for unknown targets).

**Query Parameters:**
- `hours` (`int`, default `24`) — Lookback window in hours.

---

## Alerting Logic

Alerts are evaluated as a pure state machine (`app/alerts.py`) per `(target, kind)` pair so notifications fire **once on state transition** and **once on recovery**:

| Alert Kind | Trigger Condition | Recovery Condition |
| :--- | :--- | :--- |
| `down` | `FAIL_THRESHOLD` consecutive non-schema failures | Probe succeeds (`ok == 1`) or fails only on schema |
| `schema` | JSON parser raises `ValueError`, `KeyError`, `TypeError`, or `IndexError` | Probe succeeds (`ok == 1`) |
| `slow` | `latency_ms > LATENCY_THRESHOLD_MS` | `latency_ms <= LATENCY_THRESHOLD_MS` |
| `rate` | `usd_sell > USD_ALERT_ABOVE` (when configured) | `usd_sell <= USD_ALERT_ABOVE` |

---

## Project Structure

```text
fintech-monitor/
├── app/
│   ├── static/
│   │   └── index.html      # Chart.js live dashboard
│   ├── __init__.py
│   ├── alerts.py           # Stateful alert evaluation & Telegram sender
│   ├── db.py               # SQLite schema initialization & queries
│   ├── main.py             # FastAPI app, collector loop & REST endpoints
│   ├── probes.py           # Async HTTP probes & provider-specific parsers
│   └── stats.py            # Percentile, uptime & spread calculations
├── tests/
│   ├── test_alerts.py      # Alert state-machine & deduplication tests
│   ├── test_probes.py      # Provider JSON parser tests
│   └── test_stats.py       # Math & SLA metric tests
├── .env.example            # Environment variable template
├── .gitignore
├── pytest.ini              # Pytest configuration
└── requirements.txt        # Python dependencies
```

---

## Testing

Run the unit test suite with `pytest`:

```bash
pytest -v
```
