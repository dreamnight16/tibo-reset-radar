# Changelog

## v1.2.0 (2026-12-19)

### Changed
- **DNDL 4.0 migration**: the static frontend now consumes the unmodified `dreamnight-design` 4.0 fixed layer copied to `public/vendor/dndl4/` (`tokens.css`, `dndl.css`, `js/dndl.js`, `assets/`, `assets/fonts`); the previous vendor tree was removed
- **Shell rework**: ink topbar and page header, paper body, ink footer; no theme toggle; mobile navigation in a DNDL drawer
- **Timeline and event detail**: the 30-day sweep is a 30-column grid without horizontal scrolling; event rows toggle `hidden` in place instead of using `DNDL.motion.expand`
- **State handling**: neutral loading placeholders before the first response; empty and error states clear affected panels
- **Screenshots and docs**: current-build screenshots live in `docs/screenshots/dndl4/`, pre-migration captures in `docs/screenshots/before/`; `docs/DNDL-DECISIONS.md` and `docs/dndl-objects.md` describe the 4.0 decisions

## v1.1.0 (2026-12-07)

### Changed
- **DNDL 2 migration**: the dashboard now consumes the unmodified `dreamnight-design` 2.0 `dndl.css`, `dndl.js`, `tokens.json` and font assets; the 1.0 token/material/motion files were removed (`public/vendor/dndl/`)
- **Object-first UI**: the next-reset window is the single subject; status, 30-day sweep, event ledger and model evidence are supporting objects recorded in `docs/dndl-objects.md`
- **In-place event detail**: event rows expand without a modal and return to the same row; the forecast, sample count and heuristic confidence label remain visible together
- **Responsive sweep**: the 30-day timeline keeps all 30 columns and scrolls inside its own band on narrow screens
- **Current-build screenshots**: `docs/screenshots/main-1440.png`, `detail-1440.png`, `empty-1440.png`, `main-390.png`, `error-1440.png`; all four READMEs share the same image with localized captions

### Notes
- This is a visual-language migration. It does not add or claim new forecast accuracy; the evaluation limitations from v1.0.0 remain.

## v1.0.0 (2026-10-12)

### New Features
- **Real-time monitoring**: background poller with configurable interval (default 300s), alerting on new reset events, pending-status transitions and quota-related posts (`app/engine.py`)
- **Event classification**: normalises daily labels into `quota_reset` / `confirmed` / `reset_card` and archives events by day (`app/sources.py`)
- **Probability forecast**: lognormal fit over historical reset intervals with conditional survival probability for 24/48/72 hours and 7 days (`app/predict.py`)
- **Window forecast**: median residual time plus a Pacific-evening time-of-day model yields a concrete Beijing-time window (`app/predict.py`)
- **Dashboard**: DNDL v1.0 frontend with forecast block, status, 90-day stats, 30-day timeline, latest post, event log and forecast rationale (`public/`)
- **Serverless deployment**: static frontend plus Python functions reusing the core logic, with a 5-minute warm-instance cache (`api/`, `app/viewapi.py`)
- **Zero dependencies**: backend uses the Python standard library only; no build step for the frontend

### Improvements
- Historical month pages are fetched with a thread pool, cutting a full collection from ~10s to ~1.6s
- Local state is persisted to `data/state.json` with `first_seen` tracking, so the `NEW` badge reflects genuine discovery rather than mere recency
- Timezone handling for Pacific/Beijing conversion is DST-aware without third-party packages (`app/util.py`)

### Bug Fixes
- Reset windows are computed directly in Beijing time; aiaht dates are already UTC+8, so no extra offset is applied
- The `NEW` badge is suppressed on the very first poll, when there is no baseline to compare against

### Tooling
- Standard-library unit tests under `tests/`
- GitHub Actions CI running the test suite on Python 3.11, 3.12 and 3.13
- Vercel deployment notes documented in `README.md` (framework preset, ignore rules, `includeFiles`, deployment protection)

### Design
- Frontend implements DNDL v1.0 (DreamNight Design Language): right-angle geometry, bold brand colour fields, expressive typography, Acrylic top bar with an opaque fallback, and `prefers-reduced-motion` support
