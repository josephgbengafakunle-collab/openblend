# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Minimal MCP JSON-RPC 2.0 dispatcher over newline-delimited stdio.

Only the method set needed by OpenBlend is implemented. It has no third-party
dependencies so it runs both in system Python and inside a Blender add-on
workspace.
"""

from __future__ import annotations

import json
from typing import Any, Callable

PROTOCOL_VERSION = "2025-06-18"
SERVER_NAME = "openblend"
SERVER_VERSION = "0.1.0"

ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


class RpcError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _ok(message_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _error(message_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    }


class Dispatcher:
    def __init__(
        self,
        tools: list[dict[str, Any]],
        handlers: dict[str, ToolHandler],
        context: Any = None,
    ) -> None:
        self.tools = tools
        self.handlers = handlers
        self.context = context

    def handle(self, message: Any) -> dict[str, Any] | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _error(None, -32600, "Invalid Request")

        message_id = message.get("id")
        is_notification = "id" not in message
        method = message.get("method")
        params = message.get("params") or {}

        try:
            if method == "initialize":
                client_info = params.get("clientInfo") or {}
                if self.context is not None and isinstance(client_info, dict):
                    name = client_info.get("name")
                    if isinstance(name, str) and name.strip():
                        self.context.client_name = name.strip()
                result = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                    "instructions": (
                        "OpenBlend generates animation frames through a configurable "
                        "provider and returns local file paths. Use generate_sequence "
                        "for whole ranges; inspect capabilities first."
                    ),
                }
            elif method in ("notifications/initialized", "initialized"):
                return None
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tools}
            elif method == "tools/call":
                name = params.get("name")
                arguments = params.get("arguments") or {}
                if not isinstance(name, str) or name not in self.handlers:
                    raise RpcError(-32602, f"Unknown tool: {name!r}")
                if not isinstance(arguments, dict):
                    raise RpcError(-32602, "arguments must be an object")
                context = self.context
                progress_token = params.get("progressToken")
                if context is not None:
                    context.tool_name = name
                    if isinstance(progress_token, str):
                        context.progress_token = progress_token
                tool_result = self.handlers[name](arguments)
                result = {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(tool_result, ensure_ascii=False),
                        }
                    ],
                    "isError": bool(tool_result.get("ok") is False),
                }
            else:
                raise RpcError(-32601, f"Method not found: {method}")
        except RpcError as exc:
            return None if is_notification else _error(message_id, exc.code, exc.message)
        except Exception as exc:  # tool failures are reported as JSON-RPC errors
            return None if is_notification else _error(
                message_id, -32000, f"{type(exc).__name__}: {exc}"
            )

        return None if is_notification else _ok(message_id, result)


def parse_line(line: str) -> Any:
    try:
        return json.loads(line)
    except json.JSONDecodeError as exc:
        raise RpcError(-32700, f"Parse error: {exc.msg}") from exc
