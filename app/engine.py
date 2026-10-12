"""编排引擎：一次轮询 = 采集 -> 检测新重置 -> 预测 -> 持久化。"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta
from typing import Any

from . import predict as predict_mod
from . import sources, store
from .util import FetchError, now_cst

_poll_lock = threading.Lock()


def _event_key(e: dict) -> str:
    return e["date"]


def detect(state: dict[str, Any], data: dict[str, Any]) -> list[dict[str, Any]]:
    """对比新旧数据，识别新增事件、状态变化与新帖，并写入告警。返回本轮新增事件。"""
    old_by_date = {_event_key(e): e for e in state.get("events", [])}
    baseline_exists = bool(old_by_date)
    now = now_cst()
    new_events: list[dict[str, Any]] = []
    discovered = state.setdefault("discovered", {})

    for e in data["events"]:
        prev = old_by_date.get(e["date"])
        if prev:
            e["first_seen"] = prev.get("first_seen") or now.isoformat()
        else:
            e["first_seen"] = now.isoformat()
            # 只有在已建立基线后“新出现”的事件才算发现；首次采集不算
            if baseline_exists:
                new_events.append(e)
                discovered[e["date"]] = now.isoformat()

    # 清理过期的发现记录（保留 30 天）
    keep = (now - timedelta(days=30)).isoformat()
    for d in [d for d, ts in discovered.items() if ts < keep]:
        discovered.pop(d, None)

    # 新事件告警
    for e in new_events:
        types = e.get("types") or []
        labels = "、".join(sources.TYPE_LABEL.get(t, t) for t in types) or "重置相关"
        store.add_alert(
            state,
            level="high" if "quota_reset" in types else "info",
            title=f"发现新的重置事件 · {e['date']}",
            detail=f"类型：{labels}",
            link=data.get("source", {}).get("url"),
        )

    # 等待状态变化
    old_status = state.get("status") or {}
    new_status = data.get("status") or {}
    if new_status.get("pending") and not old_status.get("pending"):
        lp = data.get("latest_post") or {}
        store.add_alert(
            state,
            level="high",
            title="Tibo 宣布了新的额度重置",
            detail=new_status.get("window_through") or new_status.get("record_title") or "已宣布，等待生效",
            link=lp.get("url"),
        )
    if old_status.get("pending") and not new_status.get("pending"):
        store.add_alert(
            state,
            level="info",
            title="等待中的重置已生效",
            detail=new_status.get("card_title") or "状态已更新",
        )

    # 新帖告警
    old_post = state.get("latest_post") or {}
    new_post = data.get("latest_post") or {}
    if new_post.get("url") and new_post.get("url") != old_post.get("url") and old_post.get("url"):
        text = new_post.get("text") or ""
        if any(k in text for k in ("重置", "额度", "reset", "Reset")):
            store.add_alert(
                state,
                level="info",
                title="Tibo 发布新帖（涉及额度）",
                detail=text[:80],
                link=new_post.get("url"),
            )

    return new_events


def poll(state: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    """执行一次轮询。网络失败时保留上次数据并记录错误。"""
    with _poll_lock:
        src = config.get("sources", {})
        try:
            data = sources.collect(
                src.get("aihot_base", "https://aihot.news"),
                src.get("aihot_path", "/codex-reset"),
                lookback_days=int(config.get("history_lookback_days", 120)),
                history_delay=float(config.get("history_fetch_delay_seconds", 1.2)),
                month_cache=state.setdefault("month_cache", {}),
            )
        except FetchError as exc:
            store.mark_poll(state, False, str(exc))
            store.save_state(state)
            return state

        detect(state, data)
        state["events"] = data["events"]
        state["stats"] = data["stats"]
        state["status"] = data["status"]
        state["latest_post"] = data["latest_post"]
        state["source"] = data["source"]
        store.mark_poll(state, True)
        store.save_state(state)
        return state


def build_view(state: dict[str, Any]) -> dict[str, Any]:
    """组装给前端的完整视图。"""
    events = state.get("events", [])
    status = state.get("status", {})
    now = now_cst()
    pred = predict_mod.predict(events, status, now)

    # 事件装饰：是否“新发现”（基线之后出现且距今 48h 内）
    discovered = state.get("discovered", {})
    decorated = []
    for e in events:
        item = dict(e)
        is_new = False
        ts = discovered.get(e["date"])
        if ts:
            try:
                is_new = (now - datetime.fromisoformat(ts)) < timedelta(hours=48)
            except (TypeError, ValueError):
                is_new = False
        item["is_new"] = is_new
        decorated.append(item)

    # 30 天事件密度（供时间轴使用）
    today = now.date()
    timeline = []
    for i in range(29, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        match = next((e for e in decorated if e["date"] == d), None)
        timeline.append(
            {
                "date": d,
                "types": match["types"] if match else [],
                "is_new": match["is_new"] if match else False,
            }
        )

    failures = int(state.get("consecutive_failures", 0))
    if failures == 0:
        health = "ok"
    elif failures < 3:
        health = "degraded"
    else:
        health = "down"

    return {
        "generated_at": now.isoformat(),
        "prediction": pred,
        "status": status,
        "stats": state.get("stats", {}),
        "latest_post": state.get("latest_post"),
        "events": decorated,
        "timeline": timeline,
        "alerts": state.get("alerts", [])[:20],
        "health": {
            "state": health,
            "last_poll": state.get("last_poll"),
            "last_success": state.get("last_success"),
            "last_error": state.get("last_error"),
            "consecutive_failures": failures,
            "poll_count": state.get("poll_count", 0),
        },
        "source": state.get("source", {}),
        "config": {
            "poll_interval_seconds": None,  # 由 server 注入
        },
    }
