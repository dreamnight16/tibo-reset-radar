**Language:** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo Reset Radar

<img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"> <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="Zero dependencies"> <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License"> <img src="https://img.shields.io/badge/site-reset.dreamnight.net.cn-59AAA5" alt="Site">

A third-party dashboard and statistical forecast for Codex quota resets announced by Tibo ([Thibault Sottiaux](https://x.com/thsottiaux), product lead for OpenAI Codex). The project reads a third-party aggregator of his public X posts, classifies reset events, and estimates the probability and time window of the next quota reset. It is not an OpenAI product and is not affiliated with OpenAI.

Production: <https://reset.dreamnight.net.cn> (HTTP 200 on 2026-12-20).

<img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo Reset Radar dashboard at 1440 px: ink header, 90-day statistics, next-reset forecast and current status panels" width="100%">

*Dashboard at 1440 px (DNDL 4.0 build). The header shows source status and refresh control; the forecast sits beside the current status and keeps its confidence label.*

## What it does

| Feature | Behavior |
| --- | --- |
| Source collection | Reads the third-party page AIHOT · Tibo Reset Monitor. Local mode polls it every 5 minutes in a background task; production (Vercel) fetches on demand with a 5-minute per-instance cache and edge caching (see [Update and caching behavior](#update-and-caching-behavior)). |
| Event classification | Separates `quota_reset`, `reset_card`, and the source's inferred `inferred_reset` / `inferred_card` markers by day. Inferred markers are excluded from the confirmed-reset sample. |
| Probability forecast | Conditional probabilities that the next reset occurs within 24 h, 48 h, 72 h and 7 days, from a lognormal fit of intervals between confirmed resets. |
| Window forecast | Narrows the predicted date to a Beijing-time window (07:30–12:30 during US daylight saving time, otherwise 08:30–13:30), or uses a recently announced, not-yet-effective window. |
| Held-out evaluation | `tools/evaluate_forecast.py` replays the predictor chronologically and reports sample counts, an empirical baseline, Brier and MAE scores, and bootstrap intervals. The bundled snapshot is below the 30-sample threshold; its numbers are descriptive, not an accuracy claim. |
| Dashboard | Static web UI showing forecast, current status, 90-day statistics, a 30-day timeline, source event log and original post links. |
| Minimal runtime | Python 3.11+ standard library only; plain HTML/CSS/JS frontend with no build step and no third-party packages. |

## Data source

Data comes from the third-party aggregator **AIHOT · Tibo Reset Monitor** (<https://aihot.news/codex-reset>), which updates every 10 minutes and consolidates Tibo's public X posts, inferred Beijing-time effective windows, audience scope and a historical calendar.

- No X API token, no scraping of X, no login.
- One fetch returns roughly 90 days of event history plus per-day event types. The model reads up to 120 days of history from the feed.
- The page is third-party, not an official OpenAI page. Tibo's public statements remain authoritative.

## Quick start

Requires Python 3.11+. No third-party packages.

```bash
# Start the local server (default http://127.0.0.1:8787)
python -m app.main

# Poll once and print a forecast summary
python -m app.main --once

# Offline: print a forecast from the local cache
python -m app.main --predict

# Custom port
python -m app.main --port 9000

# Run the test suite
python -m unittest discover -s tests -v

# Reproduce the walk-forward evaluation on the bundled snapshot
python tools/evaluate_forecast.py
```

On Windows, run `run.bat`; on macOS / Linux, run `./run.sh`. Then open <http://127.0.0.1:8787>.

The test suite contains 33 standard-library tests using bundled fixtures; it does not call live sources.

## Project structure

```
tibo/
├── app/
│   ├── main.py       # Local entry: config, serve / single poll / offline predict
│   ├── server.py     # Local HTTP server + background poller + JSON API
│   ├── sources.py    # aihot.news collection and parsing (parallel month fetch)
│   ├── predict.py    # Forecast engine (lognormal interval + time-of-day model)
│   ├── engine.py     # Event detection and local state persistence
│   ├── viewapi.py    # Stateless view builder (reused by serverless)
│   ├── store.py      # Local JSON state persistence
│   └── util.py       # HTTP, timezone (Pacific/Beijing) and text helpers
├── api/              # Vercel serverless functions (view / health / refresh)
├── public/           # Static frontend (also served by the local server)
├── docs/             # DNDL object table and current-build screenshots
├── tools/            # Walk-forward evaluation (evaluate_forecast.py)
├── tests/            # Standard-library unit tests + bundled 2026-12-06 snapshot
├── data/             # Local runtime state (state.json, generated)
├── vercel.json       # Vercel deployment config
└── config.json       # Local configuration
```

## Update and caching behavior

**Local server** (`app/server.py`): a background poller runs every 5 minutes (`poll_interval` 300 s), fetches the source, detects new events and status changes against `data/state.json`, and stores state locally. `/api/view` serves the current view; `/api/health` reports polling health and consecutive failures; `/api/refresh` starts a background poll and returns HTTP 202.

**Production (Vercel)**: static frontend plus Python serverless functions. Functions keep no persistent state:

- A cold instance fetches the source when asked for a view; a warm instance reuses its cached view for 5 minutes (`CACHE_TTL` 300 s).
- HTTP responses carry `max-age=60` and `s-maxage=120` edge cache headers.
- Events dated within the last 48 hours are marked as new. There are no alerts and no stored "first seen" state.
- `/api/refresh` performs a live refresh and returns the updated view with HTTP 200.
- `/api/health` returns a static `{"ok": true, "runtime": "vercel-serverless"}` response; it does not check the upstream source.
- `/api/view` returns HTTP 502 if the upstream fetch fails.

The upstream page itself updates every 10 minutes. Freshness is therefore bounded by the source refresh interval, the 5-minute warm-instance cache and the 60/120-second HTTP cache; the service is polling-based, not a real-time stream.

## Deployment (Vercel)

Production: <https://reset.dreamnight.net.cn>

A static frontend (`public/`) plus Python serverless functions (`api/`). The functions reuse the collection and prediction logic in `app/`.

```bash
vercel deploy --prod
```

Deployment notes:

- The project **Framework Preset must be `Other`**. If it is detected as `Python`, Vercel requires a single application entrypoint and the build fails.
- `.vercelignore` must exclude `main.py`, `app/main.py` and `app/server.py`; the Python builder otherwise mistakes them for application entrypoints.
- `includeFiles` accepts a **string** glob only (an array is rejected): `app/{__init__,util,sources,predict,viewapi}.py`.
- Deployment protection must be disabled (`ssoProtection: null`), otherwise the site requires a Vercel login.

## HTTP API

| Method | Path | Local server | Production (Vercel) |
| --- | --- | --- | --- |
| GET | `/api/view` | Current view: forecast, status, stats, events, timeline, health | Same view built on request; 502 if the upstream fetch fails |
| GET | `/api/health` | Polling health including `poll_count` and consecutive failures | Static OK response; does not check upstream |
| POST | `/api/refresh` | Starts a background poll, returns HTTP 202 | Performs a live refresh, returns updated view with HTTP 200 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

## Prediction model

The forecast lives in `app/predict.py`:

1. **Interval distribution** — take confirmed `quota_reset` events from the lookback window, compute gaps between consecutive resets, fit a lognormal distribution, and evaluate the conditional survival probability `P(T ≤ elapsed + h | T > elapsed)` for the next 24/48/72 hours and 7 days.
2. **Median residual time** — find the elapsed time at which the conditional probability reaches 50% (bisection, up to 21 days). A single long gap therefore does not determine the point estimate on its own.
3. **Time-of-day window** — the model uses the Pacific evening press window (16:30–21:30), which maps to Beijing 07:30–12:30 during US daylight saving time and 08:30–13:30 otherwise. The predicted day is narrowed to that window.
4. **Announcement override** — if the source reports an announced, not-yet-effective reset whose window began no more than 36 hours ago, that window is used directly in `announced` mode with a high confidence label. Older pending windows are treated as stale; the forecast falls back to the model with a note instead of emitting a past-dated high-confidence prediction.

Confidence labels depend on the number of intervals (resets minus one) and their dispersion:

- 0–2 confirmed resets: no probability forecast, low confidence.
- 3–7 intervals: low.
- 8–14 intervals: medium.
- 15 or more intervals: high only when the population standard deviation is no more than `max(1.5, 0.6 × median)`; otherwise medium.

The label reflects sample size and dispersion only. It is not a calibrated probability.

## Limitations

- **Empirical and noisy.** Reset intervals are highly dispersed: the 2026-12-06 snapshot has 19 intervals with a population standard deviation of about 7.7 days (mean 6.1 days), including consecutive-day resets (1- and 2-day gaps) and a 35-day gap. Probabilities are indicative, not promises.
- **Third-party relay.** The service depends on AIHOT · Tibo Reset Monitor, a third-party page that relays Tibo's public posts. If that page changes, lags or is unavailable, the dashboard is affected. The project is not official and has no OpenAI affiliation.
- **Short history.** The feed covers roughly 90 days (the model reads up to 120 days). Forecasts need at least 3 confirmed resets; the confidence label is heuristic.
- **Evaluation is underpowered.** The walk-forward evaluation has 16 forecasts, below the script's threshold of 30. Its Brier difference from the baseline has a 95% interval that includes zero; the project does not claim the model beats the baseline.
- **Announced resets only.** A pending reset is shown directly only when the source already reports it. Resets Tibo has not announced cannot be anticipated.
- **Production freshness and features.** Production is stateless and fetch-on-request: no background polling, no stored event history, no alerts, and freshness depends on the source (10-minute refresh), the 5-minute warm cache and the 60/120-second edge cache. The bundled walk-forward numbers come from the 2026-12-06 snapshot; live output on 2026-12-20 reported an announced pending window and no confirmed sample for the current interval.
- **Time proxies.** The source publishes dates, not timestamps; evaluation proxies target reset times as 12:00 Beijing time.

## Evaluation (held-out, chronological)

`tools/evaluate_forecast.py` replays the production predictor without look-ahead:

- For every confirmed reset after the first three, the origin is that day at 12:00 Beijing time. Only events dated on or before the origin enter the model.
- The target is the next confirmed reset date; its time is proxied as 12:00 Beijing time.
- The baseline is the empirical conditional frequency `P(elapsed < T ≤ elapsed + h | T > elapsed)` estimated on the same training intervals.
- Uncertainty comes from a paired bootstrap over forecasts: 2,000 resamples, seed `20261206`.

Bundled snapshot `tests/fixtures/aihot_events_2026-12-06.json` (fetched 2026-12-06 20:46 +08): 37 events — 20 confirmed resets, 10 reset cards, 5 inferred resets, 2 inferred cards; 19 intervals, 16 forecasts.

| Metric | Model | Baseline | Difference (95% CI) |
| --- | --- | --- | --- |
| Pooled Brier (24/48/72h/7d) | 0.1861 | 0.1964 | −0.0103 (−0.0519 to +0.0327) |
| Point MAE (days) | 4.000 | 4.250 | −0.250 (−0.688 to +0.188) |
| Exact date hit | 3/16 (18.8%) | 3/16 (18.8%) | — |
| Within 1 day | 7/16 (43.8%) | 6/16 (37.5%) | — |

The probability baseline is the empirical conditional frequency; the point-forecast baseline is the median interval (4.250 days MAE).

![Brier score by forecast horizon and point forecast error](docs/evaluation.png)

*Left: Brier score by forecast horizon, model vs empirical baseline. Right: mean absolute error of the predicted reset date. Both come from the single 2026-12-06 snapshot (N=16).*

Median-residual coverage is 10/16 = 0.625 (95% CI 0.386–0.815; target 0.5), and the pooled Brier skill score is 0.0525. The script's verdict is `INSUFFICIENT_SAMPLE` (N=16 < 30): these numbers describe this snapshot and do not establish online accuracy.

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # collect a fresh snapshot
```

## Design

The frontend consumes **DNDL 4.0 (Arknights interface language)** from `dreamnight-design` without editing the fixed layer:

- `public/vendor/dndl4/` holds the fixed layer copied from `dreamnight-design` branch `dndl-4.0` at commit `44ae52b` (`tokens.css`, `dndl.css`, `js/dndl.js`, `assets/icons.svg`, `mark.svg`, `favicon.svg`, `assets/fonts`), byte-identical to upstream. The previous vendor tree was removed.
- The page uses the DNDL 4.0 shell (ink topbar, ink page header, paper body, ink footer) and DNDL components; product layout lives in `rr-` classes and consumes only `var(--dndl-*)` roles.
- Square corners (radius 0), three type roles (Noto Sans SC / Saira / IBM Plex Mono), control heights 24/30/36/44/48, no gradients, glass, blur or shadows; motion only explains state and honours `prefers-reduced-motion`.
- Paper is the main surface; the topbar, page header and footer are explicit ink surfaces. There is no theme toggle.
- Objects come first: the next-reset window is the single subject, with forecast and status side by side; stats, the 30-day timeline, the event ledger and model evidence support it (`docs/dndl-objects.md`; 4.0 decisions: `docs/DNDL-DECISIONS.md`).
- Loading, insufficient-sample and connection-failure states clear or withhold the affected objects; a failed request never leaves the previous response on screen.
- Event rows expand in place from a button with `aria-expanded` by toggling `hidden`; there is no modal, and Esc closes the row and returns focus. The 30-day sweep keeps all 30 days as a grid and needs no horizontal scrolling at 390 px.
- Refresh updates values in place without replaying a page entrance.

Current-build screenshots (`docs/screenshots/dndl4/`):

- `tibo-1440.png` — 1440 px first screen; ink header, stats row, forecast and status panels.
- `tibo-full-1440.png` — 1440 px full page; evidence panels, event ledger and ink footer.
- `tibo-390.png` — 390 px layout; single column, no horizontal overflow.
- `tibo-events-1440.png` — event row expanded in place.
- `tibo-loading-1440.png` — first request pending: neutral loading state and placeholders.
- `tibo-empty-1440.png` — zero-sample state: no window and no probabilities; no placeholder event.
- `tibo-error-1440.png` — `/api/view` failure; every panel is cleared, with retry and no stale data.
- `tibo-menu-390.png` — 390 px drawer navigation.
- `docs/screenshots/before/` keeps the pre-migration screenshots (1440/390) from the previous design language for comparison.

## Disclaimer

This is a third-party monitoring and forecasting project and is **not affiliated with, endorsed by, or connected to OpenAI**. All forecasts are empirical inferences from the third-party source's public history. Defer to Tibo's official statements and your actual usage inside Codex.

## Related

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — personal portal that lists this project
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL 4.0 specification

## License

[MIT](LICENSE)
