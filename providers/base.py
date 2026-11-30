# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Provider contracts for OpenBlend frame generation.

A provider turns a FrameRequest into an image file on the local machine.
Providers never log credentials and never mutate the caller's scene.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class FrameRequest:
    prompt: str
    frame: int
    width: int
    height: int
    seed: int | None = None
    reference_path: str | None = None


@dataclass(frozen=True)
class FrameResult:
    path: str
    width: int
    height: int
    provider: str
    frame: int
    metadata: dict[str, Any] = field(default_factory=dict)


class FrameGenerator(Protocol):
    name: str

    def generate(self, request: FrameRequest, output_dir: str) -> FrameResult:
        """Generate one frame and return its local path."""
        ...

    def availability(self) -> dict[str, Any]:
        """Describe availability without exposing secrets."""
        ...
