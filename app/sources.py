"""数据源采集：抓取并解析 aihot.news 的 Codex 额度重置监控数据。

aihot.news 每 10 分钟更新一次，聚合了 Tibo(@thsottiaux) 的公开 X 帖子，
提供：90 天事件日期、每日事件类型、当前等待状态、Tibo 原帖与聚合统计。
本项目只读取公开页面，不抓取 X、不索取任何 Token。
"""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Any

from .util import CST, FetchError, clean_text, http_get, now_cst, strip_tags

# 事件类型（中文标签 -> 内部枚举）
TYPE_MAP = {
    "额度重置": "quota_reset",
    "重置确认": "confirmed",
    "发重置卡": "reset_card",
    # 站点自行推算、尚未落地的事件；与已确认重置分开，避免污染间隔样本
    "推算重置": "inferred_reset",
    "推算发卡": "inferred_card",
}
TYPE_LABEL = {
    "quota_reset": "额度重置",
    "confirmed": "重置确认",
    "reset_card": "重置卡",
    "inferred_reset": "推算重置",
    "inferred_card": "推算发卡",
}

_HISTORY_NAV_RE = re.compile(
    r'<nav[^>]*aria-label="历史重置记录"[^>]*>([\s\S]*?)</nav>', re.I
)
_HISTORY_LINK_RE = re.compile(r'/codex-reset/history/(\d{4}-\d{2}-\d{2})')
_DAY_LABEL_RE = re.compile(r'data-day="(\d{4}-\d{2}-\d{2})"[^>]*aria-label="([^"]*)"')
_STATUS_SUFFIX_RE = re.compile(r"[（(][^）)]*[）)]\s*$")


def _esc(key: str, html: str) -> list[str]:
    """在 RSC flight 负载里取出 \\"key\\",\\"value\\" 形式的字符串值。"""
    pat = re.compile(r'\\"' + re.escape(key) + r'\\",\\"([^"\\]*)\\"')
    return pat.findall(html)


def normalize_types(label: str) -> list[str]:
    """把 “额度重置、重置确认” 这样的标签拆成内部枚举列表。

    线上 aria-label 带状态后缀，如 “额度重置（已生效）”；后缀不是类型的一部分。
    """
    out: list[str] = []
    for part in re.split(r"[、,，/]", label or ""):
        key = _STATUS_SUFFIX_RE.sub("", part).strip()
        if key in TYPE_MAP and TYPE_MAP[key] not in out:
            out.append(TYPE_MAP[key])
    return out


def fetch_page(base: str, path: str) -> str:
    return http_get(base.rstrip("/") + path)


def parse_event_dates(html: str) -> list[str]:
    """从 noscript 导航里取出全部事件日期（覆盖约 90 天）。"""
    m = _HISTORY_NAV_RE.search(html)
    scope = m.group(1) if m else html
    dates = sorted(set(_HISTORY_LINK_RE.findall(scope)), reverse=True)
    return dates


def parse_calendar_types(html: str) -> dict[str, list[str]]:
    """解析当前可见月份的日历，返回 {日期: [类型]}（仅含当天有事件的日期）。"""
    out: dict[str, list[str]] = {}
    for date, label in _DAY_LABEL_RE.findall(html):
        # aria-label 形如 “2026-10-03，额度重置、重置确认”
        if "，" in label:
            types = normalize_types(label.split("，", 1)[1])
            if types:
                out[date] = types
    return out


def parse_stats(html: str) -> dict[str, Any]:
    """解析聚合统计（近 90 天次数、中位间隔、上次重置）。"""

    def grab(term: str) -> str | None:
        m = re.search(re.escape(term) + r"</dt>\s*<dd[^>]*>([^<]+)</dd>", html)
        return clean_text(m.group(1)) if m else None

    def num(text: str | None) -> float | None:
        if not text:
            return None
        m = re.search(r"(\d+(?:\.\d+)?)", text)
        return float(m.group(1)) if m else None

    resets = grab("近 90 天额度重置")
    cards = grab("近 90 天发重置卡")
    median = grab("重置间隔中位数")
    last = grab("上次额度重置")
    return {
        "resets_90d": num(resets),
        "cards_90d": num(cards),
        "median_interval_days": num(median),
        "last_reset_label": last,
        "resets_90d_label": resets,
        "cards_90d_label": cards,
    }


def parse_status(html: str) -> dict[str, Any]:
    """解析当前状态：是否有等待生效的重置，以及最新记录的排期信息。

    顶部卡片只有两种文案：等待生效的重置，或上一次额度重置。不能用
    “当前没有等待生效的重置” 是否出现来判断 pending——该提示已从线上页面移除，
    否则任何正常页面都会被当成等待中，并触发过期的“已宣布”预测。
    """
    pending = False
    card_title = None
    m = re.search(r"等待生效的重置[^<]*</p>\s*<h2[^>]*>([^<]+)</h2>", html)
    if m:
        pending = True
        card_title = clean_text(m.group(1))
    else:
        m = re.search(r"上一次额度重置：([^<]+)</h2>", html)
        if m:
            card_title = clean_text(m.group(1))
        elif "当前没有等待生效的重置" not in html:
            pending = "等待生效" in html

    # 最新一条记录（RSC 负载里的当前记录）
    titles = _esc("title", html)
    stages = _esc("stage", html)
    precisions = _esc("precision", html)
    froms = _esc("from", html)
    throughs = _esc("through", html)
    scopes = _esc("scopeLabel", html)
    audiences = _esc("audienceZh", html)
    updated = _esc("updatedAt", html)
    confirmed = _esc("confirmedAt", html)

    return {
        "pending": pending,
        "card_title": card_title,
        "record_title": titles[0] if titles else None,
        "stage": stages[0] if stages else None,
        "precision": precisions[0] if precisions else None,
        "window_from": froms[0] if froms else None,
        "window_through": throughs[0] if throughs else None,
        "scope": scopes[0] if scopes else None,
        "audience": audiences[0] if audiences else None,
        "updated_at": updated[0] if updated else None,
        "confirmed_at": confirmed[0] if confirmed else None,
    }


def parse_latest_post(html: str) -> dict[str, Any] | None:
    """解析最新一条 Tibo 原帖（中文正文、引用、时间与链接）。"""
    # 取第一个 blockquote（中文翻译正文）
    m = re.search(r"<blockquote[^>]*>([\s\S]*?)</blockquote>", html)
    text = clean_text(strip_tags(m.group(1))) if m else None
    if not text:
        return None
    tail = html[m.end(): m.end() + 2000]
    tm = re.search(r'<time[^>]*dateTime="([^"]+)"[^>]*>([^<]*)</time>', tail)
    lm = re.search(r'href="(https://x\.com/thsottiaux/status/\d+)"', tail)
    badge = re.search(r'text-ink-4[^>]*>([^<]{2,12})</span></header>', html[: m.start()])
    quote = re.search(r'<div[^>]*>引用[\s\S]*?</div>\s*<p[^>]*>([\s\S]*?)</p>', tail)
    return {
        "text": text,
        "quoted": clean_text(strip_tags(quote.group(1))) if quote else None,
        "time": tm.group(2).strip() if tm else None,
        "datetime": tm.group(1) if tm else None,
        "url": lm.group(1) if lm else None,
        "badge": clean_text(badge.group(1)) if badge else None,
    }


def fetch_month_types(base: str, path: str, date: str) -> dict[str, list[str]]:
    """抓取某日期所在月份的历史页，返回该月全部已标注事件的类型。"""
    html = fetch_page(base, f"/codex-reset/history/{date}")
    return parse_calendar_types(html)


def collect(
    base: str,
    path: str,
    lookback_days: int = 120,
    history_delay: float = 1.2,
    month_cache: dict[str, dict] | None = None,
) -> dict[str, Any]:
    """执行一次完整采集，返回标准化结果。

    month_cache: 形如 {YYYY-MM: {date: [types]}} 的按月缓存，用于减少请求。
    """
    html = fetch_page(base, path)
    now = now_cst()

    event_dates = parse_event_dates(html)
    cutoff = (now - timedelta(days=lookback_days)).date().isoformat()
    event_dates = [d for d in event_dates if d >= cutoff]

    # 当前可见月份的日历类型（零成本）
    types_by_date: dict[str, list[str]] = parse_calendar_types(html)

    # 为历史月份补充类型：每月抓一次代表页
    months: dict[str, str] = {}
    for d in event_dates:
        months.setdefault(d[:7], d)
    cache = month_cache if month_cache is not None else {}
    current_month = now.date().isoformat()[:7]
    to_fetch: list[tuple[str, str]] = []
    for month, rep_date in months.items():
        if month in types_by_date and month == current_month:
            continue
        if month in cache and month != current_month:
            types_by_date.update(cache[month])
            continue
        to_fetch.append((month, rep_date))

    if to_fetch:
        # 并行抓取各月代表页，避免串行等待（serverless 环境尤其重要）
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {
                pool.submit(fetch_month_types, base, path, rep): month
                for month, rep in to_fetch
            }
            for fut in as_completed(futures):
                month = futures[fut]
                try:
                    got = fut.result()
                except Exception:  # noqa: BLE001 - 单月失败不影响整体
                    continue
                cache[month] = got
                types_by_date.update(got)

    # 组装事件列表（保序：新 -> 旧）
    events: list[dict[str, Any]] = []
    for d in event_dates:
        types = types_by_date.get(d)
        if not types:
            types = []  # 类型未知，保留日期
        events.append({"date": d, "types": types, "types_known": bool(types)})

    stats = parse_stats(html)
    status = parse_status(html)
    latest_post = parse_latest_post(html)

    return {
        "fetched_at": now.isoformat(),
        "events": events,
        "stats": stats,
        "status": status,
        "latest_post": latest_post,
        "source": {
            "name": "AIHOT · Tibo重置监控",
            "url": base.rstrip("/") + path,
            "note": "第三方聚合站，每 10 分钟更新；非 OpenAI 官方页面",
        },
    }
