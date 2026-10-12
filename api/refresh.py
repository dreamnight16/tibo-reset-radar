"""Vercel Serverless Function: POST /api/refresh

无后台常驻进程，这里强制重建缓存，供前端「立即刷新」调用。
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (_ROOT, os.getcwd()):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from app.util import now_cst  # noqa: E402
from app.viewapi import get_payload  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def _respond(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # noqa: N802
        try:
            view = get_payload(force=True)
            self._respond(
                200,
                {"refreshed": True, "at": now_cst().isoformat(), "generated_at": view["generated_at"]},
            )
        except Exception as exc:  # noqa: BLE001
            self._respond(502, {"refreshed": False, "error": str(exc)})

    def do_GET(self):  # noqa: N802
        self.do_POST()
