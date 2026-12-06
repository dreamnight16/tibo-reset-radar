"""通用工具：HTTP 抓取、时区换算、文本清洗。"""
from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 北京时间 UTC+8
CST = timezone(timedelta(hours=8), name="CST")


class FetchError(RuntimeError):
    pass


def http_get(url: str, timeout: int = 25, headers: dict | None = None, retries: int = 2) -> str:
    """抓取文本内容，带重试。失败抛出 FetchError。"""
    hdrs = {
        "User-Agent": UA,
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Cache-Control": "no-cache",
    }
    if headers:
        hdrs.update(headers)
    ctx = ssl.create_default_context()
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                raw = resp.read()
                charset = resp.headers.get_content_charset() or "utf-8"
                return raw.decode(charset, "replace")
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                time.sleep(1.0 + attempt)
    raise FetchError(f"GET {url} 失败: {last_err}")


def http_post_json(url: str, payload: dict, timeout: int = 15) -> str:
    """发送 JSON POST（用于可选 webhook 通知）。"""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json", "User-Agent": UA}
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read().decode("utf-8", "replace")


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> datetime:
    """返回某年某月的第 n 个 weekday（Mon=0..Sun=6）的日期。"""
    first = datetime(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return datetime(year, month, 1 + offset + (n - 1) * 7)


def us_pacific_offset(dt_utc: datetime) -> int:
    """返回美西相对 UTC 的偏移（PDT=-7 / PST=-8）。

    DST 在 3 月第二个周日 02:00 PST（10:00 UTC）开始，
    在 11 月第一个周日 02:00 PDT（09:00 UTC）结束。用当地午夜比较会把
    切换日 00:00–10:00 UTC 的时段算错一个偏移。
    """
    y = dt_utc.year
    dst_start = _nth_weekday(y, 3, 6, 2).replace(hour=10)  # 3 月第二个周日
    dst_end = _nth_weekday(y, 11, 6, 1).replace(hour=9)  # 11 月第一个周日
    naive = dt_utc.replace(tzinfo=None)
    return -7 if dst_start <= naive < dst_end else -8


def pacific_to_cst(dt_utc: datetime) -> datetime:
    """把 UTC 时间转换为北京时间。"""
    return dt_utc.astimezone(CST)


def now_cst() -> datetime:
    return datetime.now(CST)


def parse_date(text: str) -> datetime | None:
    """解析 YYYY-MM-DD。"""
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").replace(tzinfo=CST)
    except ValueError:
        return None


def clean_text(text: str) -> str:
    """压缩空白，去掉首尾空格。"""
    return " ".join(text.split()).strip()


def strip_tags(html: str) -> str:
    """粗粒度去标签，用于把 HTML 转成可读文本。"""
    import re

    text = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = (
        text.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )
    return clean_text(text)


def human_delta(dt: datetime, ref: datetime | None = None) -> str:
    """把时间差格式化为“X 天 Y 小时前”这类中文描述。"""
    ref = ref or now_cst()
    secs = (ref - dt).total_seconds()
    if secs < 0:
        secs = -secs
        prefix = "后"
    else:
        prefix = "前"
    days, rem = divmod(int(secs), 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days:
        return f"{days} 天 {hours} 小时{prefix}"
    if hours:
        return f"{hours} 小时 {mins} 分钟{prefix}"
    return f"{mins} 分钟{prefix}"
