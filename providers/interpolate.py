# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Free, offline in-between generator driven by locally rendered keyframes.

Blender renders only every Nth frame. This provider decodes the surrounding
keyframes and generates the missing frames by smooth cross-fade, so no paid
API, account or network connection is needed.
"""

from __future__ import annotations

import os
import re

from .base import FrameGenerator, FrameRequest, FrameResult
from .png import decode_rgb, encode_rgb, resize_rgb

_KEYFRAME = re.compile(r"^key_(\d+)\.png$")


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _load_keyframes(directory: str) -> dict[int, str]:
    if not directory or not os.path.isdir(directory):
        raise RuntimeError(
            f"Keyframe directory does not exist: {directory!r}. "
            "Render keyframes by setting a keyframe interval > 0."
        )
    found: dict[int, str] = {}
    for name in os.listdir(directory):
        match = _KEYFRAME.match(name)
        if match:
            found[int(match.group(1))] = os.path.join(directory, name)
    if not found:
        raise RuntimeError(f"No key_*.png keyframes found in {directory}")
    return found


class InterpolateProvider:
    name = "interpolate"

    def availability(self) -> dict[str, object]:
        return {
            "available": True,
            "kind": "offline",
            "requires_network": False,
            "requires_api_key": False,
            "requires_keyframes": True,
            "note": (
                "Free. Renders only keyframes locally and generates in-between "
                "frames by cross-fade interpolation."
            ),
        }

    def generate(self, request: FrameRequest, output_dir: str) -> FrameResult:
        keyframes = _load_keyframes(request.reference_path or "")
        frame = request.frame
        numbers = sorted(keyframes)
        below = max((value for value in numbers if value <= frame), default=numbers[0])
        above = min((value for value in numbers if value >= frame), default=numbers[-1])

        upper = above
        alpha = (
            0.0
            if below == upper
            else _smoothstep((frame - below) / (upper - below))
        )

        width_source, height_source, lower_rows = decode_rgb(keyframes[below])
        _, _, upper_rows = decode_rgb(keyframes[upper])
        lower_rows = resize_rgb(
            lower_rows, width_source, height_source, request.width, request.height
        )
        upper_rows = resize_rgb(
            upper_rows, width_source, height_source, request.width, request.height
        )

        output_rows: list[bytes] = []
        for lower_row, upper_row in zip(lower_rows, upper_rows):
            row = bytearray(len(lower_row))
            for index, (low, high) in enumerate(zip(lower_row, upper_row)):
                row[index] = int(low + (high - low) * alpha + 0.5)
            output_rows.append(bytes(row))

        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, f"frame_{frame:06d}.png")
        if os.path.exists(path):
            raise FileExistsError(f"Refusing to overwrite existing frame: {path}")
        with open(path, "wb") as handle:
            handle.write(encode_rgb(request.width, request.height, output_rows))

        return FrameResult(
            path=os.path.abspath(path),
            width=request.width,
            height=request.height,
            provider=self.name,
            frame=frame,
            metadata={
                "keyframe_below": below,
                "keyframe_above": upper,
                "alpha": round(alpha, 4),
                "prompt": request.prompt,
            },
        )


PROVIDER: FrameGenerator = InterpolateProvider()
