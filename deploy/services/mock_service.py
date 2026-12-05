#!/usr/bin/env python3
"""三服务通用 Mock：纯标准库 HTTP 服务。

用法：python3 mock_service.py --name llm-gateway --port 8888
健康检查：GET /health -> 200 {"service": ..., "status": "ok"}
"""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

SERVICE_NAME = "mock"
START = time.time()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200, {
                "service": SERVICE_NAME,
                "status": "ok",
                "uptime_s": int(time.time() - START),
            })
        else:
            self._send(404, {"error": "not_found", "path": self.path})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = {}
        self._send(200, {
            "service": SERVICE_NAME,
            "echo": body,
            "note": "mock endpoint; real semantics per kernel registry",
        })

    def log_message(self, fmt, *args):  # noqa: A002
        pass  # 静默访问日志


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="mock")
    parser.add_argument("--port", type=int, default=8888)
    args = parser.parse_args()
    global SERVICE_NAME
    SERVICE_NAME = args.name
    server = HTTPServer(("0.0.0.0", args.port), Handler)
    print(f"[{args.name}] listening on :{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
