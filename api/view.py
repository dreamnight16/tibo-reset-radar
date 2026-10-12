"""Vercel Serverless Function: GET /api/view"""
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
    def _respond(self, code: int, payload: dict, max_age: int = 60) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", f"public, max-age={max_age}, s-maxage={max_age * 2}")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        try:
            self._respond(200, get_payload())
        except Exception as exc:  # noqa: BLE001
            self._respond(502, {"error": str(exc), "generated_at": now_cst().isoformat()}, max_age=0)
