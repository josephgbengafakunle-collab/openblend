#!/usr/bin/env python3
# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local browser app for OpenBlend. No dependencies, no network, no account."""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = ROOT / "output"
OUTPUT_ROOT.mkdir(exist_ok=True)
WEB_DIR = ROOT / "web"

# The tool layer reads these at import time, so configure it first.
os.environ["OPENBLEND_OUTPUT_ROOT"] = str(OUTPUT_ROOT)
os.environ.setdefault("OPENBLEND_PROVIDER", "mock")

from mcp_server.tools import ToolContext  # noqa: E402
from providers.registry import describe_providers  # noqa: E402

CONTEXT = ToolContext()
HOST = "127.0.0.1"
PORT = int(os.environ.get("OPENBLEND_WEB_PORT", "8765"))


def _json(payload: object, status: int = 200) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8"), status


def _safe_file(relative: str) -> Path | None:
    candidate = (OUTPUT_ROOT / unquote(relative)).resolve()
    try:
        if os.path.commonpath([str(OUTPUT_ROOT.resolve()), str(candidate)]) != str(
            OUTPUT_ROOT.resolve()
        ):
            return None
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, body: bytes, status: int = 200, content_type: str = "text/plain") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: object, status: int = 200) -> None:
        body, code = _json(payload, status)
        self._send(body, code, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            page = WEB_DIR / "index.html"
            if not page.is_file():
                self._send(b"index.html missing", 404)
                return
            self._send(page.read_bytes(), 200, "text/html; charset=utf-8")
            return

        if path == "/api/providers":
            self._send_json({"providers": describe_providers()})
            return

        if path == "/api/frames":
            frames = []
            for image in sorted(OUTPUT_ROOT.rglob("*.png")):
                relative = image.relative_to(OUTPUT_ROOT).as_posix()
                frames.append(
                    {
                        "name": image.name,
                        "url": "/output/" + relative,
                        "bytes": image.stat().st_size,
                    }
                )
            self._send_json({"frames": frames})
            return

        if path.startswith("/output/"):
            file = _safe_file(path[len("/output/") :])
            if file is None:
                self._send(b"Not found", 404)
                return
            content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            self._send(file.read_bytes(), 200, content_type)
            return

        self._send(b"Not found", 404)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            self._send_json({"ok": False, "error": f"Invalid JSON: {exc}"}, 400)
            return

        payload.setdefault("output_dir", str(OUTPUT_ROOT / "web"))
        try:
            if parsed.path == "/api/sequence":
                result = CONTEXT.generate_sequence(payload)
            elif parsed.path == "/api/generate":
                result = CONTEXT.generate_frame(payload)
            else:
                self._send(b"Not found", 404)
                return
        except Exception as exc:
            self._send_json({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, 400)
            return
        self._send_json(result)

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write("openblend-web: " + (fmt % args) + "\n")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"OpenBlend is running at {url}")
    print(f"Output folder: {OUTPUT_ROOT}")
    print("Press Ctrl+C to stop.")
    if os.environ.get("OPENBLEND_NO_BROWSER") != "1":
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
