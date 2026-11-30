# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline procedural generator.

This provider exists so the whole OpenBlend pipeline can be exercised without
an API key or network access. It writes deterministic PNG files with the
standard library only; the frame number is encoded in the gradient so a
sequence of generated frames is visibly different.
"""

from __future__ import annotations

import os
import struct
import zlib

from .base import FrameGenerator, FrameRequest, FrameResult


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def _encode_png(width: int, height: int, rgb_rows: list[bytes]) -> bytes:
    raw = b"".join(b"\x00" + row for row in rgb_rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(raw, 6))
        + _chunk(b"IEND", b"")
    )


def _clamp(value: int) -> int:
    return max(0, min(255, value))


class MockProvider:
    name = "mock"

    def availability(self) -> dict[str, object]:
        return {
            "available": True,
            "kind": "offline",
            "requires_network": False,
            "requires_api_key": False,
            "note": "Deterministic procedural frames; for pipeline testing only.",
        }

    def generate(self, request: FrameRequest, output_dir: str) -> FrameResult:
        width, height = request.width, request.height
        seed = request.seed if request.seed is not None else 0
        phase = (request.frame * 17 + seed) % 256

        rows: list[bytes] = []
        for y in range(height):
            row = bytearray()
            for x in range(width):
                row.extend(
                    (
                        _clamp((x * 255) // max(1, width - 1)),
                        _clamp((y * 255) // max(1, height - 1)),
                        _clamp((phase + (x + y) // 4) % 256),
                    )
                )
            rows.append(bytes(row))

        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, f"frame_{request.frame:06d}.png")
        if os.path.exists(path):
            raise FileExistsError(f"Refusing to overwrite existing frame: {path}")
        with open(path, "wb") as handle:
            handle.write(_encode_png(width, height, rows))

        return FrameResult(
            path=os.path.abspath(path),
            width=width,
            height=height,
            provider=self.name,
            frame=request.frame,
            metadata={"phase": phase, "seed": seed, "prompt": request.prompt},
        )


PROVIDER: FrameGenerator = MockProvider()
