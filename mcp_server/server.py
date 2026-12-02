# Copyright (c) 2026 OpenBlend contributors
"""Newline-delimited JSON-RPC stdio server for OpenBlend."""

from __future__ import annotations

import json
import sys

from .protocol import RpcError, parse_line
from .tools import build_dispatcher


def _emit(message: dict) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve() -> int:
    dispatcher, context = build_dispatcher(progress_callback=_emit)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = parse_line(line)
        except RpcError as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": exc.code, "message": exc.message}}
        else:
            response = dispatcher.handle(message)
        if response is not None:
            _emit(response)
    return 0
