# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""JSON-RPC client that launches the OpenBlend MCP server as a child process."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

from . import preferences


class McpError(RuntimeError):
    pass


class McpClient:
    """One MCP session. Use as a context manager from an operator."""

    def __init__(self, root: str | None = None, python: str | None = None) -> None:
        self.root = root or preferences.server_root()
        self.python = python or preferences.python_executable()
        self._process: subprocess.Popen[str] | None = None
        self._next_id = 1

    def __enter__(self) -> "McpClient":
        kwargs: dict[str, Any] = {
            "cwd": self.root,
            "stdin": subprocess.PIPE,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._process = subprocess.Popen(
            [self.python, "-m", "mcp_server"], **kwargs
        )
        self._request("initialize", {"capabilities": {}})
        self._notify("notifications/initialized", {})
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._process is None:
            return
        process = self._process
        self._process = None
        try:
            if process.stdin:
                process.stdin.close()
            process.wait(timeout=5)
        except Exception:
            process.kill()
            process.wait(timeout=5)

    def _write(self, message: dict[str, Any]) -> None:
        assert self._process is not None and self._process.stdin is not None
        self._process.stdin.write(json.dumps(message) + "\n")
        self._process.stdin.flush()

    def _read(self) -> dict[str, Any]:
        assert self._process is not None and self._process.stdout is not None
        line = self._process.stdout.readline()
        if not line:
            stderr = ""
            if self._process.stderr:
                stderr = self._process.stderr.read(2000)
            raise McpError(f"MCP server exited unexpectedly: {stderr.strip()}")
        return json.loads(line)

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        message_id = self._next_id
        self._next_id += 1
        self._write(
            {"jsonrpc": "2.0", "id": message_id, "method": method, "params": params}
        )
        response = self._read()
        if response.get("id") != message_id:
            raise McpError(f"Unexpected response id: {response.get('id')}")
        if "error" in response:
            raise McpError(str(response["error"].get("message", response["error"])))
        return response.get("result", {})

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        self._write({"jsonrpc": "2.0", "method": method, "params": params})

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = self._request(
            "tools/call", {"name": name, "arguments": arguments}
        )
        content = result.get("content") or []
        if not content or content[0].get("type") != "text":
            raise McpError(f"Tool {name} returned no text content")
        payload = json.loads(content[0]["text"])
        if result.get("isError") or payload.get("ok") is False:
            raise McpError(payload.get("error", f"Tool {name} failed"))
        return payload
