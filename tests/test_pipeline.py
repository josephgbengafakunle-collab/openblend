# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end tests for the provider and MCP layers (stdlib only)."""

from __future__ import annotations

import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_TEMP = tempfile.TemporaryDirectory()
os.environ["OPENBLEND_OUTPUT_ROOT"] = _TEMP.name
os.environ.setdefault("OPENBLEND_PROVIDER", "mock")

from mcp_server.protocol import parse_line  # noqa: E402
from mcp_server.tools import build_dispatcher  # noqa: E402
from providers.base import FrameRequest  # noqa: E402
from providers.interpolate import InterpolateProvider  # noqa: E402
from providers.mock import MockProvider  # noqa: E402
from providers.png import decode_rgb, encode_rgb  # noqa: E402
from providers.registry import describe_providers, get_provider  # noqa: E402


class MockProviderTests(unittest.TestCase):
    def test_writes_valid_png_with_requested_dimensions(self):
        with tempfile.TemporaryDirectory() as folder:
            result = MockProvider().generate(
                FrameRequest("test", 7, 32, 24, seed=3), folder
            )
            data = Path(result.path).read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual((width, height), (32, 24))
            self.assertEqual(result.frame, 7)


class InterpolateProviderTests(unittest.TestCase):
    def test_blends_surrounding_keyframes(self):
        with tempfile.TemporaryDirectory() as folder:
            keys = os.path.join(folder, "keys")
            output = os.path.join(folder, "out")
            os.makedirs(keys)
            for number, colour in ((1, (0, 0, 0)), (5, (200, 100, 50))):
                rows = [bytes(colour) * 8 for _ in range(8)]
                with open(os.path.join(keys, f"key_{number:06d}.png"), "wb") as handle:
                    handle.write(encode_rgb(8, 8, rows))
            result = InterpolateProvider().generate(
                FrameRequest("x", 3, 8, 8, reference_path=keys), output
            )
            width, height, rows = decode_rgb(result.path)
            self.assertEqual((width, height), (8, 8))
            # smoothstep(0.5) == 0.5, so the midpoint colour is the average.
            self.assertEqual(tuple(rows[0][0:3]), (100, 50, 25))

    def test_missing_keyframes_raise(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                InterpolateProvider().generate(
                    FrameRequest("x", 1, 8, 8, reference_path=folder), folder
                )


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.dispatcher, _ = build_dispatcher()

    def _call(self, message):
        return self.dispatcher.handle(message)

    def test_initialize_and_tools_list(self):
        init = self._call(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        )
        self.assertEqual(init["result"]["serverInfo"]["name"], "openblend")
        listing = self._call({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [tool["name"] for tool in listing["result"]["tools"]]
        self.assertIn("generate_sequence", names)
        self.assertIn("describe_capabilities", names)

    def test_generate_sequence_through_mcp(self):
        with tempfile.TemporaryDirectory(dir=_TEMP.name) as folder:
            raw = self._call(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "generate_sequence",
                        "arguments": {
                            "prompt": "a rotating cube",
                            "frame_start": 10,
                            "frame_end": 12,
                            "width": 16,
                            "height": 16,
                            "output_dir": folder,
                            "provider": "mock",
                        },
                    },
                }
            )
            payload = json.loads(raw["result"]["content"][0]["text"])
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["completed"], 3)
            self.assertEqual(len(list(Path(folder).glob("frame_*.png"))), 3)

    def test_rejects_output_dir_outside_root(self):
        raw = self._call(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "generate_frame",
                    "arguments": {
                        "prompt": "x",
                        "frame": 0,
                        "width": 16,
                        "height": 16,
                        "output_dir": os.path.join(_TEMP.name, "..", "elsewhere"),
                        "provider": "mock",
                    },
                },
            }
        )
        self.assertIn("error", raw)

    def test_parse_error(self):
        with self.assertRaises(Exception):
            parse_line("not json")


class ProviderRegistryTests(unittest.TestCase):
    def test_free_providers_available_http_not_configured(self):
        described = {item["name"]: item for item in describe_providers()}
        self.assertTrue(described["interpolate"]["available"])
        self.assertTrue(described["mock"]["available"])
        self.assertFalse(described["http"]["available"])
        self.assertEqual(get_provider("interpolate").name, "interpolate")

    def test_unknown_provider_raises(self):
        with self.assertRaises(ValueError):
            get_provider("nope")


if __name__ == "__main__":
    unittest.main()
