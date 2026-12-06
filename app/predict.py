"""预测引擎：基于历史额度重置间隔分布与时段规律，估计下一次重置窗口与概率。

模型说明（可解释、非黑箱）：
1. 间隔分布：对相邻两次「额度重置」的间隔天数拟合对数正态分布，
   用条件生存概率 P(T ≤ elapsed+h | T > elapsed) 给出未来 24/48/72 小时与 7 天的概率。
2. 时段规律：Tibo 多在太平洋时间傍晚按下重置按钮，对应北京时间次日早上。
   据此把预测日收敛到一个具体的时间窗口（BJT 07:30–12:30，冬令时 08:30–13:30）。
3. 已宣布优先：若数据源显示存在等待生效的重置，则直接采用其窗口，标记为高置信。
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from statistics import mean, median, pstdev
from typing import Any

from .util import CST, now_cst, parse_date, us_pacific_offset

# 太平洋时间傍晚的“按按钮”时段（用于换算北京时间窗口）
_PST_PRESS_START = 16.5  # 16:30
_PST_PRESS_END = 21.5    # 21:30

# 数据源的“等待生效”记录超过这个时长仍未变化，视为页面未更新而非真实待生效
_ANNOUNCED_MAX_AGE_HOURS = 36.0


def _lognormal_cdf(x: float, mu: float, sigma: float) -> float:
    if x <= 0:
        return 0.0
    if sigma <= 1e-9:
        return 0.0 if x < math.exp(mu) else 1.0
    return 0.5 * (1.0 + math.erf((math.log(x) - mu) / (sigma * math.sqrt(2.0))))


def _press_window_cst(day: datetime) -> tuple[datetime, datetime]:
    """给定“北京时间的日期”，返回当天 Tibo 可能按下重置的北京时间窗口。

    aihot 的事件日期已是北京时间。Tibo 多在太平洋时间傍晚操作，
    对应北京时间次日早上：夏令时 07:30–12:30，冬令时 08:30–13:30。
    """
    probe_utc = day.replace(hour=12, minute=0).astimezone(timezone.utc)
    dst = us_pacific_offset(probe_utc) == -7
    start_h, end_h = (7.5, 12.5) if dst else (8.5, 13.5)
    base = day.replace(hour=0, minute=0, second=0, microsecond=0)
    return base + timedelta(hours=start_h), base + timedelta(hours=end_h)


def _phase(elapsed_days: float, med: float) -> str:
    if med <= 0:
        return "未知"
    r = elapsed_days / med
    if r < 0.5:
        return "早期"
    if r < 0.9:
        return "接近"
    if r <= 1.3:
        return "临近"
    return "超期"


def predict(events: list[dict[str, Any]], status: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    now = now or now_cst()

    reset_dates: list[datetime] = []
    for e in events:
        if "quota_reset" in (e.get("types") or []):
            d = parse_date(e["date"])
            if d:
                reset_dates.append(d)
    reset_dates.sort()

    result: dict[str, Any] = {
        "mode": "model",
        "sample_size": len(reset_dates),
        "intervals": [],
        "notes": [],
    }

    # ---- 已宣布优先（仅当窗口还没过期）----
    stale_announcement = False
    if status.get("pending") and status.get("window_from"):
        try:
            wf = datetime.fromisoformat(status["window_from"])
            if wf.tzinfo is None:
                wf = wf.replace(tzinfo=CST)
        except (TypeError, ValueError):
            wf = None
        if wf is not None:
            age_hours = (now - wf).total_seconds() / 3600.0
            if age_hours <= _ANNOUNCED_MAX_AGE_HOURS:
                result.update(
                    {
                        "mode": "announced",
                        "confidence": "high",
                        "window_start": wf.isoformat(),
                        "window_end": None,
                        "window_label": status.get("window_through") or wf.strftime("%m月%d日 %H:%M"),
                        "audience": status.get("audience"),
                        "scope": status.get("scope"),
                        "due_date": wf.date().isoformat(),
                        "notes": ["Tibo 已公布重置时间，直接采用其窗口。"],
                    }
                )
                return result
            stale_announcement = True

    stale_note = "数据源标为等待生效，但窗口早于当前时间超过 36 小时，未按已宣布重置采用。"
    if len(reset_dates) < 3:
        notes = ["历史样本不足，暂不给出可靠预测。"]
        if stale_announcement:
            notes.insert(0, stale_note)
        result.update(
            {
                "confidence": "low",
                "notes": notes,
            }
        )
        return result

    # ---- 间隔统计 ----
    intervals = [
        (reset_dates[i] - reset_dates[i - 1]).total_seconds() / 86400.0
        for i in range(1, len(reset_dates))
    ]
    intervals = [x for x in intervals if x > 0]
    med = median(intervals)
    avg = mean(intervals)
    sd = pstdev(intervals) if len(intervals) > 1 else 0.0
    logs = [math.log(x) for x in intervals]
    mu = mean(logs)
    sigma = pstdev(logs) if len(logs) > 1 else 0.25

    last_reset = reset_dates[-1]
    # 重置多发生在北京时间当天上午，用其窗口中点作为事件时刻，避免高估已过时间
    lw_start, lw_end = _press_window_cst(last_reset)
    last_reset_dt = lw_start + (lw_end - lw_start) / 2
    elapsed_days = max(0.0, (now - last_reset_dt).total_seconds() / 86400.0)

    # ---- 条件概率 P(T <= elapsed+h | T > elapsed) ----
    def cond_prob(hours: float) -> float:
        h = hours / 24.0
        f0 = _lognormal_cdf(elapsed_days, mu, sigma)
        f1 = _lognormal_cdf(elapsed_days + h, mu, sigma)
        denom = 1.0 - f0
        if denom <= 1e-6:
            return 0.99  # 已远超历史区间
        return max(0.0, min(1.0, (f1 - f0) / denom))

    probs = {
        "h24": round(cond_prob(24), 3),
        "h48": round(cond_prob(48), 3),
        "h72": round(cond_prob(72), 3),
        "d7": round(cond_prob(24 * 7), 3),
    }

    # ---- 预测窗口：取“中位剩余时间”（条件概率达 50% 的时刻） ----
    lo, hi = 0.0, 24.0 * 21
    for _ in range(42):
        mid = (lo + hi) / 2
        if cond_prob(mid) < 0.5:
            lo = mid
        else:
            hi = mid
    median_residual_h = (lo + hi) / 2
    due_dt = now + timedelta(hours=median_residual_h)
    w_start, w_end = _press_window_cst(due_dt)
    if w_end < now:
        w_start, w_end = _press_window_cst(due_dt + timedelta(days=1))

    # 置信度
    if len(intervals) >= 15 and sd <= max(1.5, 0.6 * med):
        confidence = "high"
    elif len(intervals) >= 8:
        confidence = "medium"
    else:
        confidence = "low"

    result.update(
        {
            "mode": "model",
            "confidence": confidence,
            "median_interval_days": round(med, 2),
            "mean_interval_days": round(avg, 2),
            "std_interval_days": round(sd, 2),
            "elapsed_days": round(elapsed_days, 2),
            "median_residual_hours": round(median_residual_h, 1),
            "last_reset": last_reset.date().isoformat(),
            "due_date": w_start.date().isoformat(),
            "due_in_days": round((w_start - now).total_seconds() / 86400.0, 2),
            "window_start": w_start.isoformat(),
            "window_end": w_end.isoformat(),
            "window_label": f"{w_start.strftime('%m月%d日')} {w_start.strftime('%H:%M')}–{w_end.strftime('%H:%M')}（北京时间）",
            "phase": _phase(elapsed_days, med),
            "probabilities": probs,
            "intervals": [round(x, 2) for x in intervals],
            "notes": [
                *([stale_note] if stale_announcement else []),
                f"基于最近 {len(intervals)} 次额度重置的间隔分布（中位数 {round(med, 1)} 天）。",
                "Tibo 多在太平洋时间傍晚操作，对应北京时间次日早上；窗口为经验推断，非官方承诺。",
            ],
        }
    )
    return result
