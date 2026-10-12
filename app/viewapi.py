"""无状态视图构建：供 Vercel Serverless 复用（无持久化）。

与本地 server 的区别：
- 不写入 data/state.json；
- 「新事件」以事件日期距今 48 小时内判定；
- 结果在热实例内做 TTL 缓存，减少对数据源的请求。
"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta
from typing import Any

from . import predict as predict_mod
from . import sources
from .util import CST, now_cst

CACHE_TTL = 300
_lock = threading.Lock()
_cache: dict[str, Any] = {"at": 0.0, "payload": None, "month_cache": {}}

AIHOT_BASE = "https://aihot.news"
AIHOT_PATH = "/codex-reset"


def build_payload() -> dict[str, Any]:
    data = sources.collect(
        AIHOT_BASE,
        AIHOT_PATH,
        lookback_days=120,
        history_delay=0.0,
        month_cache=_cache["month_cache"],
    )
    now = now_cst()

    events = []
    for e in data["events"]:
        item = dict(e)
        try:
            d = datetime.strptime(e["date"], "%Y-%m-%d").replace(tzinfo=CST)
            item["is_new"] = (now - d) < timedelta(hours=48)
        except (TypeError, ValueError):
            item["is_new"] = False
        events.append(item)

    status = data["status"]
    pred = predict_mod.predict(events, status, now)

    today = now.date()
    timeline = []
    for i in range(29, -1, -1):
        ds = (today - timedelta(days=i)).isoformat()
        m = next((e for e in events if e["date"] == ds), None)
        timeline.append(
            {"date": ds, "types": m["types"] if m else [], "is_new": m["is_new"] if m else False}
        )

    return {
        "generated_at": now.isoformat(),
        "prediction": pred,
        "status": status,
        "stats": data["stats"],
        "latest_post": data["latest_post"],
        "events": events,
        "timeline": timeline,
        "alerts": [],
        "health": {
            "state": "ok",
            "last_poll": now.isoformat(),
            "last_success": now.isoformat(),
            "last_error": None,
            "consecutive_failures": 0,
            "poll_count": 0,
        },
        "source": data["source"],
        "config": {"poll_interval_seconds": CACHE_TTL},
    }


def get_payload(force: bool = False) -> dict[str, Any]:
    with _lock:
        fresh = _cache["payload"] is not None and (time.time() - _cache["at"]) < CACHE_TTL
        if force or not fresh:
            _cache["payload"] = build_payload()
            _cache["at"] = time.time()
        return _cache["payload"]
