
"""按时间顺序的留出评估（walk-forward），不接触未来事件。

每次以一次已确认的额度重置为起点，只用该日期及之前的事件拟合生产预测器，
再与下一次重置的实际日期对比。目标不是证明模型准确，而是给出可复现的
样本数、基线、Brier/MAE 与不确定性，避免把经验规则包装成高精度预测。

用法：
    python tools/evaluate_forecast.py
    python tools/evaluate_forecast.py --input tests/fixtures/aihot_events_2026-12-06.json
    python tools/evaluate_forecast.py --fetch
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from datetime import timedelta
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.predict import predict
from app.util import parse_date

HORIZONS = {"h24": 24.0, "h48": 48.0, "h72": 72.0, "d7": 168.0}
MIN_HISTORY_RESETS = 3
MIN_FORECASTS_FOR_SIGNAL = 30
DEFAULT_SEED = 20261206
DEFAULT_FIXTURE = ROOT / "tests" / "fixtures" / "aihot_events_2026-12-06.json"
EVAL_HOUR = 12  # 实际事件时刻代理：北京时间当天 12:00


def load_snapshot(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        snapshot = json.load(handle)
    if not snapshot.get("events"):
        raise ValueError(f"{path} 没有 events 数据")
    return snapshot


def _parsed_events(snapshot: dict):
    parsed = []
    for raw in snapshot["events"]:
        dt = parse_date(raw["date"])
        if dt is not None:
            parsed.append((dt, list(raw.get("types") or [])))
    parsed.sort(key=lambda item: item[0])
    return parsed


def empirical_hazard(intervals: list[float], elapsed_days: float, horizon_days: float) -> float:
    """训练间隔上的经验条件频率 P(elapsed < T <= elapsed+h | T > elapsed)。"""
    at_risk = [x for x in intervals if x > elapsed_days]
    if not at_risk:
        return 0.99
    hits = sum(1 for x in at_risk if x <= elapsed_days + horizon_days)
    return hits / len(at_risk)


def build_forecasts(snapshot: dict) -> list[dict]:
    """对每次重置生成一个只用过去数据的预测，并与下一次重置对比。"""
    parsed = _parsed_events(snapshot)
    resets = [dt for dt, types in parsed if "quota_reset" in types]
    forecasts: list[dict] = []

    for index in range(MIN_HISTORY_RESETS, len(resets)):
        origin_reset = resets[index]
        future_resets = resets[index + 1:]
        if not future_resets:
            break
        actual = future_resets[0]
        origin = origin_reset.replace(hour=EVAL_HOUR, minute=0)

        history = [
            {"date": dt.date().isoformat(), "types": types}
            for dt, types in parsed
            if dt <= origin_reset
        ]
        assert all(parse_date(item["date"]) <= origin_reset for item in history)
        pred = predict(history, {}, origin)
        probs = pred.get("probabilities")
        if not probs:
            continue

        gap_hours = (actual.replace(hour=EVAL_HOUR) - origin).total_seconds() / 3600.0
        within = {key: int(gap_hours <= hours) for key, hours in HORIZONS.items()}
        train_intervals = [
            (resets[j] - resets[j - 1]).total_seconds() / 86400.0
            for j in range(1, index + 1)
        ]
        baseline = {
            key: empirical_hazard(train_intervals, 0.0, hours / 24.0)
            for key, hours in HORIZONS.items()
        }
        model_due = parse_date(pred["due_date"])
        median_interval = median(train_intervals)
        baseline_due = origin_reset.date() + timedelta(days=round(median_interval))
        persistence_due = origin_reset.date() + timedelta(days=round(train_intervals[-1]))
        median_residual = float(pred.get("median_residual_hours") or 0.0)
        model_error_days = (model_due.date() - actual.date()).days
        baseline_error_days = (baseline_due - actual.date()).days
        persistence_error_days = (persistence_due - actual.date()).days

        forecasts.append(
            {
                "origin": origin_reset.date().isoformat(),
                "actual": actual.date().isoformat(),
                "gap_hours": round(gap_hours, 1),
                "within": within,
                "model": probs,
                "baseline": baseline,
                "model_due": pred["due_date"],
                "model_offset_days": (model_due.date() - origin_reset.date()).days,
                "baseline_due": baseline_due.isoformat(),
                "baseline_offset_days": (baseline_due - origin_reset.date()).days,
                "persistence_due": persistence_due.isoformat(),
                "persistence_offset_days": (persistence_due - origin_reset.date()).days,
                "model_error_days": model_error_days,
                "baseline_error_days": baseline_error_days,
                "persistence_error_days": persistence_error_days,
                "model_confidence": pred.get("confidence"),
                "median_residual_hours": round(median_residual, 1),
                "median_interval_days": round(median_interval, 2),
                "p50_covered": int(gap_hours <= median_residual),
            }
        )
    return forecasts


def brier_score(pairs: list[tuple[float, int]]) -> float:
    return mean((p - y) ** 2 for p, y in pairs)


def log_loss(pairs: list[tuple[float, int]], eps: float = 1e-6) -> float:
    total = 0.0
    for p, y in pairs:
        p = min(1.0 - eps, max(eps, p))
        total += -(y * math.log(p) + (1 - y) * math.log(1.0 - p))
    return total / len(pairs)


def pooled_pairs(forecasts: list[dict], field: str) -> list[tuple[float, int]]:
    return [
        (forecast[field][key], forecast["within"][key])
        for forecast in forecasts
        for key in HORIZONS
    ]


def forecast_brier(forecast: dict, field: str) -> float:
    return mean((forecast[field][key] - forecast["within"][key]) ** 2 for key in HORIZONS)


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def bootstrap_mean_ci(values: list[float], seed: int, boot: int) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    samples = []
    for _ in range(boot):
        indices = [rng.randrange(n) for _ in range(n)]
        samples.append(mean(values[i] for i in indices))
    return percentile(samples, 0.025), percentile(samples, 0.975)


def wilson_interval(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return 0.0, 1.0
    p = hits / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def summarize(snapshot: dict, forecasts: list[dict], boot: int, seed: int) -> dict:
    parsed = _parsed_events(snapshot)
    resets = [dt for dt, types in parsed if "quota_reset" in types]
    n = len(forecasts)

    horizon_rows = []
    for key, hours in HORIZONS.items():
        model_pairs = [(f["model"][key], f["within"][key]) for f in forecasts]
        base_pairs = [(f["baseline"][key], f["within"][key]) for f in forecasts]
        horizon_rows.append(
            {
                "horizon": key,
                "hours": hours,
                "n": n,
                "positives": sum(y for _, y in model_pairs),
                "observed_rate": round(mean(y for _, y in model_pairs), 3),
                "mean_pred_model": round(mean(p for p, _ in model_pairs), 3),
                "mean_pred_baseline": round(mean(p for p, _ in base_pairs), 3),
                "brier_model": round(brier_score(model_pairs), 4),
                "brier_baseline": round(brier_score(base_pairs), 4),
            }
        )

    model_brier = brier_score(pooled_pairs(forecasts, "model"))
    base_brier = brier_score(pooled_pairs(forecasts, "baseline"))
    per_forecast_diff = [
        forecast_brier(f, "model") - forecast_brier(f, "baseline") for f in forecasts
    ]
    brier_diff = mean(per_forecast_diff)
    brier_diff_ci = bootstrap_mean_ci(per_forecast_diff, seed + 1, boot)
    model_brier_ci = bootstrap_mean_ci(
        [forecast_brier(f, "model") for f in forecasts], seed + 2, boot
    )
    base_brier_ci = bootstrap_mean_ci(
        [forecast_brier(f, "baseline") for f in forecasts], seed + 3, boot
    )
    skill = 1.0 - model_brier / base_brier if base_brier > 0 else float("nan")

    point = {}
    for field in ("model", "baseline", "persistence"):
        errors = [abs(f[f"{field}_error_days"]) for f in forecasts]
        hits = sum(1 for f in forecasts if f[f"{field}_error_days"] == 0)
        within_one = sum(1 for f in forecasts if abs(f[f"{field}_error_days"]) <= 1)
        low, high = wilson_interval(hits, n)
        one_low, one_high = wilson_interval(within_one, n)
        point[field] = {
            "mae_days": round(mean(errors), 3),
            "exact_hits": hits,
            "exact_rate": round(hits / n, 3) if n else 0.0,
            "exact_ci95": [round(low, 3), round(high, 3)],
            "within_one_day_hits": within_one,
            "within_one_day_rate": round(within_one / n, 3) if n else 0.0,
            "within_one_day_ci95": [round(one_low, 3), round(one_high, 3)],
        }

    mae_diff = mean(
        abs(f["model_error_days"]) - abs(f["baseline_error_days"]) for f in forecasts
    )
    mae_diff_ci = bootstrap_mean_ci(
        [abs(f["model_error_days"]) - abs(f["baseline_error_days"]) for f in forecasts],
        seed + 4,
        boot,
    )
    point["mae_model_minus_baseline_days"] = round(mae_diff, 3)
    point["mae_diff_ci95"] = [round(mae_diff_ci[0], 3), round(mae_diff_ci[1], 3)]

    covered = sum(f["p50_covered"] for f in forecasts)
    cover_rate = covered / n if n else 0.0
    cover_low, cover_high = wilson_interval(covered, n)
    coverage = {
        "target": 0.5,
        "covered": covered,
        "n": n,
        "rate": round(cover_rate, 3),
        "ci95": [round(cover_low, 3), round(cover_high, 3)],
    }

    if n < MIN_FORECASTS_FOR_SIGNAL:
        verdict = "INSUFFICIENT_SAMPLE"
        verdict_note = (
            f"N={n} 条预测 < {MIN_FORECASTS_FOR_SIGNAL}：只作描述性评估，"
            "不能据此宣称准确率或上线效果。"
        )
    elif brier_diff_ci[0] > 0:
        verdict = "MODEL_WORSE_THAN_BASELINE"
        verdict_note = "模型 Brier 高于经验基线，且 95% 区间不含 0；仅代表本快照。"
    elif brier_diff_ci[1] < 0:
        verdict = "MODEL_BETTER_THAN_BASELINE"
        verdict_note = "模型 Brier 低于经验基线，且 95% 区间不含 0；仅代表本快照。"
    else:
        verdict = "NO_MEASURABLE_DIFFERENCE"
        verdict_note = "模型与经验基线的 Brier 差异 95% 区间含 0，无法区分优劣。"

    return {
        "data": {
            "source": snapshot.get("source", {}),
            "fetched_at": snapshot.get("fetched_at")
            or snapshot.get("source", {}).get("fetched_at"),
            "events": len(parsed),
            "quota_resets": len(resets),
            "intervals": max(0, len(resets) - 1),
            "first_event": parsed[0][0].date().isoformat() if parsed else None,
            "last_event": parsed[-1][0].date().isoformat() if parsed else None,
        },
        "protocol": {
            "origin": "每次已确认重置当天 12:00（北京时间），仅用该日及以前的事件",
            "actual": "下一次已确认重置的日期，事件时刻代理为当天 12:00（北京时间）",
            "baseline": "训练间隔上的经验条件频率 P(elapsed<T<=elapsed+h|T>elapsed)",
            "resampling": f"按预测样本配对 bootstrap，{boot} 次，seed={seed}",
            "limitations": [
                "单一快照；事件来自第三方聚合页。",
                "实际重置时刻未知，用北京 12:00 代理；同日多次重置只保留一个日期。",
                "连续日期重置使部分预测目标区间不独立，置信区间可能偏窄。",
                "推算事件（inferred_*）不进入训练样本。",
            ],
        },
        "forecasts": n,
        "horizons": horizon_rows,
        "pooled": {
            "brier_model": round(model_brier, 4),
            "brier_model_ci95": [round(x, 4) for x in model_brier_ci],
            "brier_baseline": round(base_brier, 4),
            "brier_baseline_ci95": [round(x, 4) for x in base_brier_ci],
            "brier_diff_model_minus_baseline": round(brier_diff, 4),
            "brier_diff_ci95": [round(x, 4) for x in brier_diff_ci],
            "brier_skill_score": round(skill, 4) if math.isfinite(skill) else None,
            "log_loss_model": round(log_loss(pooled_pairs(forecasts, "model")), 4),
            "log_loss_baseline": round(log_loss(pooled_pairs(forecasts, "baseline")), 4),
        },
        "point": point,
        "median_residual_coverage": coverage,
        "verdict": verdict,
        "verdict_note": verdict_note,
        "samples": forecasts,
    }


def format_report(summary: dict) -> str:
    lines = [
        "Tibo Reset Radar — walk-forward evaluation",
        "=" * 58,
        f"source          : {summary['data']['source'].get('url')}",
        f"fetched_at      : {summary['data']['fetched_at']}",
        f"events          : {summary['data']['events']}",
        f"quota resets    : {summary['data']['quota_resets']}",
        f"intervals       : {summary['data']['intervals']}",
        f"forecast samples: {summary['forecasts']}",
        "",
        "horizon    n  pos  mean_pred  observed  Brier(model)  Brier(base)",
        "-" * 70,
    ]
    for row in summary["horizons"]:
        lines.append(
            f"{row['horizon']:<9} {row['n']:>2}  {row['positives']:>3}  "
            f"{row['mean_pred_model']:>9.3f}  {row['observed_rate']:>8.3f}  "
            f"{row['brier_model']:>12.4f}  {row['brier_baseline']:>11.4f}"
        )
    pooled = summary["pooled"]
    lines += [
        "",
        f"pooled Brier model    : {pooled['brier_model']:.4f} "
        f"(95% CI {pooled['brier_model_ci95'][0]:.4f}–{pooled['brier_model_ci95'][1]:.4f})",
        f"pooled Brier baseline : {pooled['brier_baseline']:.4f} "
        f"(95% CI {pooled['brier_baseline_ci95'][0]:.4f}–{pooled['brier_baseline_ci95'][1]:.4f})",
        f"diff model-baseline   : {pooled['brier_diff_model_minus_baseline']:+.4f} "
        f"(95% CI {pooled['brier_diff_ci95'][0]:+.4f}–{pooled['brier_diff_ci95'][1]:+.4f})",
        f"Brier skill score     : {pooled['brier_skill_score']}",
        "",
        "point forecast (date)   MAE(days)  exact hits/rate (95% CI)      within 1 day (95% CI)",
        "-" * 96,
    ]
    for field, label in (
        ("model", "model"),
        ("baseline", "median interval"),
        ("persistence", "persistence"),
    ):
        row = summary["point"][field]
        lines.append(
            f"{label:<22} {row['mae_days']:>8.3f}  {row['exact_hits']:>2}/{summary['forecasts']:<3} "
            f"{row['exact_rate']:.3f} ({row['exact_ci95'][0]:.3f}–{row['exact_ci95'][1]:.3f})  "
            f"{row['within_one_day_hits']:>2}/{summary['forecasts']:<3} "
            f"{row['within_one_day_rate']:.3f} "
            f"({row['within_one_day_ci95'][0]:.3f}–{row['within_one_day_ci95'][1]:.3f})"
        )
    point = summary["point"]
    lines += [
        f"MAE diff model-baseline: {point['mae_model_minus_baseline_days']:+.3f} days "
        f"(95% CI {point['mae_diff_ci95'][0]:+.3f}–{point['mae_diff_ci95'][1]:+.3f})",
        "",
        f"median-residual coverage: {summary['median_residual_coverage']['covered']}/"
        f"{summary['median_residual_coverage']['n']} = "
        f"{summary['median_residual_coverage']['rate']:.3f} "
        f"(95% CI {summary['median_residual_coverage']['ci95'][0]:.3f}–"
        f"{summary['median_residual_coverage']['ci95'][1]:.3f}, target 0.5)",
        "",
        f"VERDICT: {summary['verdict']}",
        summary["verdict_note"],
        "",
        "notes:",
    ]
    lines += [f"- {note}" for note in summary["protocol"]["limitations"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tibo reset forecast walk-forward evaluation")
    parser.add_argument("--input", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--fetch", action="store_true", help="fetch a fresh snapshot from aihot.news")
    parser.add_argument("--save", type=Path, help="save fetched snapshot to this path")
    parser.add_argument("--boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)

    if args.fetch:
        from app.sources import collect

        raw = collect("https://aihot.news", "/codex-reset", lookback_days=120)
        snapshot = {
            "fixture_version": 0,
            "source": raw["source"],
            "fetched_at": raw["fetched_at"],
            "events": raw["events"],
            "stats": raw["stats"],
            "status": raw["status"],
        }
        if args.save:
            args.save.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        snapshot = load_snapshot(args.input)

    forecasts = build_forecasts(snapshot)
    if not forecasts:
        raise SystemExit("没有可评估的预测样本（至少需要 4 次额度重置）")
    summary = summarize(snapshot, forecasts, args.boot, args.seed)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(format_report(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
