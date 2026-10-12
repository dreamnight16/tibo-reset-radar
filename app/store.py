"""状态持久化：把采集结果、历史缓存、告警写入本地 JSON。"""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Any

from .util import CST, now_cst

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STATE_PATH = os.path.join(DATA_DIR, "state.json")

_lock = threading.RLock()

DEFAULT_STATE: dict[str, Any] = {
    "events": [],          # [{date, types:[], posts:[], first_seen, is_new}]
    "history_cache": {},   # {date: {types, posts, fetched_at}}
    "stats": {},           # 聚合统计（来自数据源）
    "status": {},          # 当前状态（是否有等待生效的重置、上次重置等）
    "alerts": [],          # 最近告警
    "last_poll": None,
    "last_success": None,
    "last_error": None,
    "consecutive_failures": 0,
    "poll_count": 0,
}


def _ensure_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def load_state() -> dict[str, Any]:
    _ensure_dir()
    with _lock:
        if not os.path.exists(STATE_PATH):
            return json.loads(json.dumps(DEFAULT_STATE))
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return json.loads(json.dumps(DEFAULT_STATE))
        merged = json.loads(json.dumps(DEFAULT_STATE))
        merged.update(data)
        return merged


def save_state(state: dict[str, Any]) -> None:
    _ensure_dir()
    with _lock:
        tmp = STATE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_PATH)


def mark_poll(state: dict[str, Any], success: bool, error: str | None = None) -> None:
    state["last_poll"] = now_cst().isoformat()
    state["poll_count"] = int(state.get("poll_count", 0)) + 1
    if success:
        state["last_success"] = state["last_poll"]
        state["consecutive_failures"] = 0
        state["last_error"] = None
    else:
        state["consecutive_failures"] = int(state.get("consecutive_failures", 0)) + 1
        state["last_error"] = error


def add_alert(state: dict[str, Any], level: str, title: str, detail: str, link: str | None = None) -> None:
    """追加一条告警（去重：同 title+detail 24h 内不重复）。"""
    key = f"{title}|{detail}"
    recent = state.get("alerts", [])[:50]
    now = now_cst()
    for a in recent:
        if f"{a.get('title')}|{a.get('detail')}" == key:
            try:
                prev = datetime.fromisoformat(a["at"])
                if (now - prev).total_seconds() < 86400:
                    return
            except (KeyError, ValueError):
                pass
    state.setdefault("alerts", []).insert(
        0,
        {
            "at": now.isoformat(),
            "level": level,
            "title": title,
            "detail": detail,
            "link": link,
        },
    )
    del state["alerts"][80:]
