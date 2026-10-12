**Language:** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo Reset Radar

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="Zero dependencies">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/live-reset.dreamnight.net.cn-59AAA5" alt="Live">
</p>

Real-time monitor and predictor for **Tibo's Codex quota resets**.

Tibo is [Thibault Sottiaux](https://x.com/thsottiaux), the product lead for OpenAI Codex. He controls the quota reset button and frequently resets Codex usage limits globally with little warning. This project watches his public announcements, flags new resets, and estimates when the next one will land.

**Live:** <https://reset.dreamnight.net.cn>

---

## Features

| Feature | Description |
| --- | --- |
| **Real-time detection** | Polls every 5 minutes; flags new reset events, status changes and quota-related posts. |
| **Event classification** | Separates *quota reset*, *reset confirmation* and *reset card* events, archived by day. |
| **Probability forecast** | Conditional probabilities for the next 24h / 48h / 72h / 7 days. |
| **Window forecast** | Narrows the prediction to a concrete Beijing-time window, e.g. `Oct 15, 07:30–12:30`. |
| **Dashboard** | Live web UI with forecast, status, 90-day stats, timeline, original posts and event log. |
| **Zero dependencies** | Backend is Python standard library only; frontend is plain HTML/CSS/JS with no build step. |

---

## Data Source

Data comes from the third-party aggregator **AIHOT · Tibo Reset Monitor** (`https://aihot.news/codex-reset`), which updates every 10 minutes and consolidates Tibo's public X posts, inferred Beijing-time effective windows, audience scope and a historical calendar.

- No X API token required, no scraping of X, no login.
- One fetch yields roughly 90 days of event history plus per-day event types.
- It is a third-party page, not an official OpenAI page; Tibo's public statements remain authoritative.

> Note: the community project `orange90/tibo_reset_reminder_skill` ships a public feed, but it has been **non-functional since 2026-08-23** (28,594 consecutive failures at the time of writing). This project therefore builds its own collection and prediction pipeline and only borrows the domain ideas.

---

## Quick Start

Requires **Python 3.11+**. No third-party packages.

```bash
# Start the server (default http://127.0.0.1:8787)
python -m app.main

# Poll once and print a forecast summary
python -m app.main --once

# Offline: print a forecast from the local cache
python -m app.main --predict

# Custom port
python -m app.main --port 9000
```

On Windows, double-click `run.bat`; on macOS / Linux use `./run.sh`.

Then open **http://127.0.0.1:8787**.

---

## Project Structure

```
tibo/
├── app/
│   ├── main.py       # Local entry: config, serve / single poll
│   ├── server.py     # Local HTTP server + background poller + JSON API
│   ├── sources.py    # aihot.news collection and parsing (parallel month fetch)
│   ├── predict.py    # Forecast engine (lognormal interval + time-of-day model)
│   ├── engine.py     # Orchestration: collect -> detect -> predict -> persist
│   ├── viewapi.py    # Stateless view builder (reused by serverless)
│   ├── store.py      # Local JSON state persistence
│   └── util.py       # HTTP, timezone (Pacific/Beijing) and text helpers
├── api/              # Vercel serverless functions (view / health / refresh)
├── public/           # Static frontend (also served by the local server)
├── tests/            # Standard-library unit tests
├── data/             # Local runtime state (state.json, generated)
├── vercel.json       # Vercel deployment config
└── config.json       # Local configuration
```

---

## Deployment (Vercel)

Production: **https://reset.dreamnight.net.cn**

A static frontend (`public/`) plus Python serverless functions (`api/`). The functions reuse the collection and prediction logic in `app/`, hold no persistent state, treat events within the last 48 hours as "new", and cache results for 5 minutes per warm instance.

```bash
vercel deploy --prod
```

Gotchas worth remembering:

- The project **Framework Preset must be `Other`**. If it is detected as `Python`, Vercel demands a single application entrypoint and the build fails.
- `.vercelignore` must exclude `main.py`, `app/main.py` and `app/server.py` — the Python builder mistakes them for application entrypoints.
- `includeFiles` accepts a **string** glob only (an array is rejected): `app/{__init__,util,sources,predict,viewapi}.py`.
- Deployment protection must be disabled (`ssoProtection: null`), otherwise the link requires a Vercel login.

---

## HTTP API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/view` | Full view: forecast, status, stats, events, timeline, health |
| GET | `/api/health` | Service and polling health |
| POST | `/api/refresh` | Force a refresh |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

---

## Prediction Model

The forecast is explainable and lives entirely in `app/predict.py`:

1. **Interval distribution** — take every *quota reset* in the last ~90 days, compute the gaps between consecutive resets, fit a **lognormal distribution**, and use the conditional survival probability `P(T ≤ elapsed + h | T > elapsed)` for the next 24/48/72 hours and 7 days.
2. **Median residual time** — use the moment the conditional probability reaches 50% as the reference day, so a single long gap (e.g. 19 days) cannot skew the estimate.
3. **Time-of-day model** — Tibo usually presses the button in the Pacific evening (16:30–21:30), which lands on the following Beijing morning: `07:30–12:30` during DST, `08:30–13:30` otherwise. The predicted day is narrowed to that window.

If the source reports an **announced, not-yet-effective reset**, its window is used directly and marked *announced · high confidence*.

### Limitations

- Reset intervals are highly dispersed (historical standard deviation ≈ ±4.5 days) and often arrive in bursts of consecutive days, so probabilities are indicative rather than promises.
- Only ~90 days of history is covered; no forecast is produced when the sample is too small.
- Planned resets that Tibo has not announced cannot be anticipated.

---

## Design

The frontend follows **DNDL v1.0 (DreamNight Design Language)**:

- Right-angle geometry (`border-radius: 0`) — no rounded cards or pill buttons;
- Large brand colour fields (the forecast block uses brand Teal) with semantic `--dn-text-on-color` text;
- Expressive typography: 300-weight display, uppercase letter-spaced kickers;
- Elevation only for hierarchy (hover lift), Acrylic for the top bar with an opaque fallback;
- Motion explains state, honours `prefers-reduced-motion`, and never replays the page entrance on data refresh.

Design tokens live in `public/vendor/dndl/`, and no brand value has been modified.

---

## Disclaimer

This is a third-party monitoring tool and is **not affiliated with OpenAI**. All forecasts are empirical inferences from public history — defer to Tibo's official statements and your actual usage inside Codex.

---

## Related

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — the personal portal this project is listed on
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL v1.0 brand specification

---

## License

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
