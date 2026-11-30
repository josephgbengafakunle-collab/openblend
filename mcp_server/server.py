# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Newline-delimited JSON-RPC stdio server for OpenBlend."""

from __future__ import annotations

import json
import sys

from .protocol import RpcError, parse_line
from .tools import build_dispatcher


def serve() -> int:
    dispatcher, _ = build_dispatcher()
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
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0
