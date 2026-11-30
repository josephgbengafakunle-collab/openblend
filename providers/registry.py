# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Provider selection. Imports stay lazy so missing keys never break startup."""

from __future__ import annotations

import os
from typing import Any

from .base import FrameGenerator

BUILTIN = ("interpolate", "mock", "http")


def get_provider(name: str | None = None) -> FrameGenerator:
    selected = (name or os.environ.get("OPENBLEND_PROVIDER", "interpolate")).strip().lower()
    if selected == "interpolate":
        from .interpolate import PROVIDER

        return PROVIDER
    if selected == "mock":
        from .mock import PROVIDER

        return PROVIDER
    if selected == "http":
        from .http import PROVIDER

        return PROVIDER
    raise ValueError(
        f"Unknown provider '{selected}'. Available: {', '.join(BUILTIN)}."
    )


def describe_providers() -> list[dict[str, Any]]:
    described: list[dict[str, Any]] = []
    for name in BUILTIN:
        try:
            provider = get_provider(name)
            described.append({"name": name, **provider.availability()})
        except Exception as exc:  # a broken optional provider must not hide the rest
            described.append(
                {"name": name, "available": False, "error": type(exc).__name__}
            )
    return described
