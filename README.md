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

<p align="center">
  <img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo Reset Radar dashboard (DNDL 4.0): ink header, 90-day stats, next-reset forecast and current status panels" width="100%">
</p>
<p align="center"><sub>Current DNDL 4.0 build at 1440 px. The next-reset window is the subject; the ink header carries source facts, live status and refresh, and the heuristic confidence label stays next to the forecast.</sub></p>

---

## Features

| Feature | Description |
| --- | --- |
| **Real-time detection** | Polls every 5 minutes; flags new reset events, status changes and quota-related posts. |
| **Event classification** | Separates *quota reset*, *reset confirmation*, *reset card*, and the source's *inferred reset/card* markers, archived by day. Inferred events never enter the confirmed-reset sample. |
| **Probability forecast** | Conditional probabilities for the next 24h / 48h / 72h / 7 days. |
| **Window forecast** | Narrows the prediction to a concrete Beijing-time window, e.g. `Oct 15, 07:30–12:30`. |
| **Held-out evaluation** | A reproducible walk-forward script reports sample count, an empirical baseline, Brier/MAE and bootstrap intervals; the current snapshot is explicitly descriptive, not an accuracy claim. |
| **Dashboard** | Live web UI with forecast, status, 90-day stats, timeline, original posts and event log. |
| **Zero dependencies** | Backend is Python standard library only; frontend is plain HTML/CSS/JS with no build step. |

---

## Data Source

Data comes from the third-party aggregator **AIHOT · Tibo Reset Monitor** (`https://aihot.news/codex-reset`), which updates every 10 minutes and consolidates Tibo's public X posts, inferred Beijing-time effective windows, audience scope and a historical calendar.

- No X API token required, no scraping of X, no login.
- One fetch yields roughly 90 days of event history plus per-day event types.
- It is a third-party page, not an official OpenAI page; Tibo's public statements remain authoritative.

> Note: the community project `orange90/tibo_reset_reminder_skill` ships a public feed, but that feed was unavailable during this project's initial build. This project therefore builds its own collection and prediction pipeline and only borrows the domain ideas.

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

# Run the test suite (standard library only)
python -m unittest discover -s tests -v

# Reproduce the walk-forward evaluation on the bundled snapshot
python tools/evaluate_forecast.py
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
├── docs/             # DNDL object table and current-build screenshots
├── tools/            # Walk-forward evaluation (evaluate_forecast.py)
├── tests/            # Standard-library unit tests + bundled 2026-12-06 snapshot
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
2. **Median residual time** — use the moment the conditional probability reaches 50% as the reference day, so a single long gap (35 days in the current snapshot) cannot skew the estimate.
3. **Time-of-day model** — Tibo usually presses the button in the Pacific evening (16:30–21:30), which lands on the following Beijing morning: `07:30–12:30` during DST, `08:30–13:30` otherwise. The predicted day is narrowed to that window.

If the source reports an **announced, not-yet-effective reset** whose window began no more than 36 hours ago, it is used directly and marked *announced · high confidence*. Older pending windows are treated as stale source state: the forecast falls back to the model with a note instead of emitting a past-dated high-confidence prediction.

### Limitations

- Reset intervals are highly dispersed: the 2026-12-06 snapshot has 19 intervals with a population standard deviation of about 7.7 days, and resets often arrive on consecutive days. Probabilities are indicative, not promises.
- History covers roughly 90 days. Fewer than 3 confirmed resets produces no probability; 3–7 intervals is low confidence, 8–14 medium, and 15+ only reaches high confidence when dispersion is also low.
- The confidence label reflects sample size and interval dispersion only; it is not a calibrated probability.
- The walk-forward evaluation has 16 forecasts, below the script's 30-sample threshold. It is descriptive evidence about one snapshot, not a measured production accuracy.
- Point forecasts miss the actual reset date by 4.0 days MAE (baseline 4.25), and the Brier difference from the baseline has a 95% interval that includes zero. We do not claim the model beats the baseline.
- Planned resets that Tibo has not announced cannot be anticipated.

---

## Evaluation (held-out, chronological)

`tools/evaluate_forecast.py` replays the production predictor without look-ahead:

- For every confirmed reset after the first three, the origin is that day at 12:00 Beijing time. Only events dated on or before the origin enter the model.
- The target is the next confirmed reset date; its time is proxied as 12:00 Beijing time because the source publishes dates, not timestamps.
- The baseline is the empirical conditional frequency `P(elapsed < T ≤ elapsed + h | T > elapsed)` estimated on the same training intervals.
- Uncertainty comes from a paired bootstrap over forecasts: 2,000 resamples, seed `20261206`.

Bundled snapshot `tests/fixtures/aihot_events_2026-12-06.json` (fetched 2026-12-06 20:46 +08): 37 events, 20 confirmed resets, 19 intervals, 16 forecasts.

| Metric | Model | Baseline | Difference (95% CI) |
| --- | --- | --- | --- |
| Pooled Brier (24/48/72h/7d) | 0.1861 | 0.1964 | −0.0103 (−0.0519 to +0.0327) |
| Point MAE (days) | 4.000 | 4.250 | −0.250 (−0.688 to +0.188) |
| Exact date hit | 3/16 (18.8%) | 3/16 (18.8%) | — |
| Within 1 day | 7/16 (43.8%) | 6/16 (37.5%) | — |

![Brier score by forecast horizon and point forecast error](docs/evaluation.png)

*Left: Brier score by forecast horizon, model vs empirical baseline. Right: mean absolute error of the predicted reset date. Both come from the single 2026-12-06 snapshot (N=16); the sample verdict is below.*

Median-residual coverage is 10/16 = 0.625 (95% CI 0.386–0.815; target 0.5), and the pooled Brier skill score is 0.0525. The script's verdict is `INSUFFICIENT_SAMPLE` (N=16 < 30): these numbers describe this snapshot and do not establish online accuracy.

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # collect a fresh snapshot
```

## Design

The frontend consumes **DNDL 4.0 (Arknights interface language)** from `dreamnight-design` without editing the fixed layer:

- `public/vendor/dndl4/` holds the fixed layer copied from `dreamnight-design` branch `dndl-4.0` at commit `44ae52b` (`tokens.css`, `dndl.css`, `js/dndl.js`, `assets/icons.svg`, `mark.svg`, `favicon.svg`, `assets/fonts`), byte-identical to upstream. The old vendor tree is removed.
- The page uses the DNDL 4.0 shell (ink topbar, ink page header, paper body, ink footer) and DNDL components; product layout lives in `rr-` classes and consumes only `var(--dndl-*)` roles.
- Square corners (radius 0), three type roles (Noto Sans SC / Saira / IBM Plex Mono), control heights 24/30/36/44/48, no gradients, glass, blur or shadows; motion only explains state and honours `prefers-reduced-motion`.
- Paper is the main surface; the topbar, page header and footer are explicit ink surfaces. There is no theme toggle.
- Objects come first: the next-reset window is the single subject, with forecast and status side by side; stats, the 30-day timeline, the event ledger and model evidence support it (`docs/dndl-objects.md`; 4.0 decisions: `docs/DNDL-DECISIONS.md`).
- Loading, insufficient-sample and connection-failure states clear or withhold the affected objects; a failed request never leaves the previous response on screen.
- Event rows expand in place from a button with `aria-expanded` by toggling `hidden`; there is no modal, and Esc closes the row and returns focus. The 30-day sweep keeps all 30 days as a grid and needs no horizontal scrolling at 390 px.
- Refresh updates values in place without replaying a page entrance.
- This is a visual-language migration, not a claim of new forecast accuracy.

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

---

## Disclaimer

This is a third-party monitoring tool and is **not affiliated with OpenAI**. All forecasts are empirical inferences from public history — defer to Tibo's official statements and your actual usage inside Codex.

---

## Related

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — the personal portal this project is listed on
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL 4.0 specification

---

## License

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
