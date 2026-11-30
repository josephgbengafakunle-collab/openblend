# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Small pure-stdlib PNG reader/writer for 8-bit non-interlaced images.

Supports colour types 0 (grey), 2 (RGB), 4 (grey+alpha) and 6 (RGBA).
Blender's PNG output and our own generator both fit these constraints.
"""

from __future__ import annotations

import struct
import zlib

MAX_PIXELS = 4_000_000

_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def encode_rgb(width: int, height: int, rows: list[bytes]) -> bytes:
    raw = b"".join(b"\x00" + row for row in rows)
    return (
        _SIGNATURE
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(raw, 6))
        + _chunk(b"IEND", b"")
    )


def _paeth(left: int, above: int, upper_left: int) -> int:
    prediction = left + above - upper_left
    distance_left = abs(prediction - left)
    distance_above = abs(prediction - above)
    distance_upper = abs(prediction - upper_left)
    if distance_left <= distance_above and distance_left <= distance_upper:
        return left
    if distance_above <= distance_upper:
        return above
    return upper_left


def decode_rgb(path: str) -> tuple[int, int, list[bytes]]:
    """Read a PNG and return (width, height, RGB rows)."""
    with open(path, "rb") as handle:
        data = handle.read()
    if not data.startswith(_SIGNATURE):
        raise ValueError(f"Not a PNG file: {path}")

    offset = 8
    header: tuple[int, int, int, int, int, int, int] | None = None
    compressed = bytearray()
    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if kind == b"IHDR":
            if length != 13:
                raise ValueError("Malformed IHDR")
            header = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            break
        if header is not None and kind == b"IEND":
            break

    if header is None:
        raise ValueError(f"No IHDR in PNG: {path}")
    width, height, depth, colour, compression, filt, interlace = header
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(colour)
    if channels is None or depth != 8 or compression or filt or interlace:
        raise ValueError(
            "Unsupported PNG format: need 8-bit, non-interlaced, colour type 0/2/4/6"
        )
    if width * height > MAX_PIXELS:
        raise ValueError(f"PNG exceeds {MAX_PIXELS} pixel safety limit")

    raw = zlib.decompress(bytes(compressed))
    stride = width * channels
    if len(raw) < (stride + 1) * height:
        raise ValueError("Truncated PNG image data")

    rows: list[bytes] = []
    previous = bytearray(stride)
    position = 0
    for _ in range(height):
        filter_type = raw[position]
        position += 1
        scanline = bytearray(raw[position : position + stride])
        position += stride
        if filter_type == 1:
            for i in range(channels, stride):
                scanline[i] = (scanline[i] + scanline[i - channels]) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                scanline[i] = (scanline[i] + previous[i]) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                left = scanline[i - channels] if i >= channels else 0
                scanline[i] = (scanline[i] + ((left + previous[i]) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                left = scanline[i - channels] if i >= channels else 0
                upper_left = previous[i - channels] if i >= channels else 0
                scanline[i] = (
                    scanline[i] + _paeth(left, previous[i], upper_left)
                ) & 0xFF
        elif filter_type != 0:
            raise ValueError(f"Unsupported PNG filter: {filter_type}")

        rgb = bytearray(width * 3)
        for x in range(width):
            src = x * channels
            dst = x * 3
            if colour == 2:
                rgb[dst : dst + 3] = scanline[src : src + 3]
            elif colour == 6:
                rgb[dst : dst + 3] = scanline[src : src + 3]
            elif colour == 0:
                value = scanline[src]
                rgb[dst] = rgb[dst + 1] = rgb[dst + 2] = value
            else:  # grey + alpha, composited over black
                value = scanline[src]
                alpha = scanline[src + 1]
                shaded = (value * alpha) >> 8
                rgb[dst] = rgb[dst + 1] = rgb[dst + 2] = shaded
        rows.append(bytes(rgb))
        previous = scanline

    return width, height, rows


def resize_rgb(
    rows: list[bytes], src_width: int, src_height: int, width: int, height: int
) -> list[bytes]:
    """Nearest-neighbour resize; sufficient for in-between keyframe generation."""
    output: list[bytes] = []
    for y in range(height):
        source_y = min(src_height - 1, (y * src_height) // height)
        source = rows[source_y]
        row = bytearray(width * 3)
        for x in range(width):
            source_x = min(src_width - 1, (x * src_width) // width)
            dst = x * 3
            src = source_x * 3
            row[dst : dst + 3] = source[src : src + 3]
        output.append(bytes(row))
    return output
