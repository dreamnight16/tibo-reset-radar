"""本地 HTTP 服务：提供 JSON API 与静态仪表盘，并驱动后台轮询。"""
from __future__ import annotations

import json
import mimetypes
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import engine, store
from .util import now_cst

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")


class State:
    """进程内共享状态。"""

    def __init__(self, state: dict[str, Any], config: dict[str, Any]):
        self.data = state
        self.config = config
        self.lock = threading.RLock()


def _json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def make_handler(app: State):
    class Handler(BaseHTTPRequestHandler):
        server_version = "TiboResetRadar/1.0"

        # ---- 工具 ----
        def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8", extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _serve_file(self, rel: str):
            rel = rel.lstrip("/") or "index.html"
            path = os.path.normpath(os.path.join(WEB_DIR, rel))
            if not path.startswith(WEB_DIR) or not os.path.isfile(path):
                self._send(404, b'{"error":"not found"}')
                return
            ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype += "; charset=utf-8"
            with open(path, "rb") as fh:
                self._send(200, fh.read(), ctype)

        # ---- 路由 ----
        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/api/view":
                with app.lock:
                    view = engine.build_view(app.data)
                view["config"]["poll_interval_seconds"] = app.config.get("poll_interval_seconds")
                self._send(200, _json_bytes(view))
                return
            if path == "/api/health":
                with app.lock:
                    body = {
                        "ok": app.data.get("consecutive_failures", 0) == 0,
                        "state": app.data.get("last_poll"),
                        "consecutive_failures": app.data.get("consecutive_failures", 0),
                        "poll_count": app.data.get("poll_count", 0),
                    }
                self._send(200, _json_bytes(body))
                return
            self._serve_file(path)

        def do_HEAD(self):  # noqa: N802
            self.do_GET()

        def do_POST(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/api/refresh":
                t = threading.Thread(target=_safe_poll, args=(app,), daemon=True)
                t.start()
                self._send(202, _json_bytes({"accepted": True, "at": now_cst().isoformat()}))
                return
            self._send(404, b'{"error":"not found"}')

        def log_message(self, fmt, *args):  # 静默访问日志
            return

    return Handler


def _safe_poll(app: State) -> None:
    with app.lock:
        try:
            engine.poll(app.data, app.config)
        except Exception as exc:  # noqa: BLE001
            app.data["last_error"] = f"poll crashed: {exc}"
            store.save_state(app.data)


def _poller(app: State, interval: int, stop: threading.Event) -> None:
    # 启动后立即轮询一次
    _safe_poll(app)
    while not stop.wait(interval):
        _safe_poll(app)


def serve(config: dict[str, Any], state: dict[str, Any]) -> None:
    app = State(state, config)

    # 云部署：沙箱注入 PORT，并要求绑定 0.0.0.0；
    # 本地运行：无 PORT 时用 config.json 的 host/port，默认只监听本机。
    env_port = os.environ.get("PORT")
    host = os.environ.get("HOST") or ("0.0.0.0" if env_port else config.get("host", "127.0.0.1"))
    port = int(env_port or config.get("port", 8787))
    interval = int(config.get("poll_interval_seconds", 300))

    stop = threading.Event()
    thread = threading.Thread(target=_poller, args=(app, interval, stop), daemon=True)
    thread.start()

    httpd = ThreadingHTTPServer((host, port), make_handler(app))
    shown = "127.0.0.1" if host == "0.0.0.0" else host
    print(f"Tibo Reset Radar 已启动 -> http://{shown}:{port}  (bind {host}:{port})")
    print(f"后台轮询间隔：{interval}s  数据源：{config.get('sources', {}).get('aihot_base')}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n正在关闭…")
    finally:
        stop.set()
        httpd.shutdown()
        with app.lock:
            store.save_state(app.data)
