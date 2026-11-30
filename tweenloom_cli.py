#!/usr/bin/env python3
# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend command-line app.

Examples:
  python openblend_cli.py providers
  python openblend_cli.py generate --prompt "a cube" --frame 1 --out ./output
  python openblend_cli.py sequence --prompt "a spinning cube" --start 1 --end 8 \
      --provider interpolate --keyframes ./output/openblend_frames --out ./output
  python openblend_cli.py serve
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from providers.base import FrameRequest
from providers.registry import describe_providers, get_provider


def _provider(name: str):
    try:
        return get_provider(name)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


def _dimensions(args) -> tuple[int, int]:
    for label, value in (("width", args.width), ("height", args.height)):
        if not 16 <= value <= 8192:
            raise SystemExit(f"{label} must be between 16 and 8192")
    return args.width, args.height


def cmd_providers(args) -> None:
    print(json.dumps(describe_providers(), indent=2))


def cmd_generate(args) -> None:
    width, height = _dimensions(args)
    provider = _provider(args.provider)
    result = provider.generate(
        FrameRequest(args.prompt, args.frame, width, height, args.seed, args.reference),
        os.path.abspath(args.out),
    )
    print(json.dumps({
        "frame": result.frame,
        "path": result.path,
        "provider": result.provider,
        "width": result.width,
        "height": result.height,
        "metadata": result.metadata,
    }, indent=2))


def cmd_sequence(args) -> None:
    if args.end < args.start:
        raise SystemExit("end must be >= start")
    width, height = _dimensions(args)
    provider = _provider(args.provider)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    completed = []
    failures = []
    for frame in range(args.start, args.end + 1, args.step):
        try:
            result = provider.generate(
                FrameRequest(
                    args.prompt, frame, width, height, args.seed, args.keyframes
                ),
                out,
            )
            completed.append({"frame": frame, "path": result.path})
        except Exception as exc:
            failures.append({"frame": frame, "error": f"{type(exc).__name__}: {exc}"})
    manifest = {
        "provider": provider.name,
        "requested": len(range(args.start, args.end + 1, args.step)),
        "completed": len(completed),
        "failed": len(failures),
        "frames": completed,
        "failures": failures,
    }
    manifest_path = os.path.join(out, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    manifest["manifest"] = manifest_path
    print(json.dumps(manifest, indent=2))


def cmd_serve(args) -> None:
    from mcp_server.server import serve

    raise SystemExit(serve())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openblend",
        description="Generate animation frames without rendering every frame.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("providers", help="List generation providers").set_defaults(
        func=cmd_providers
    )

    generate = sub.add_parser("generate", help="Generate a single frame")
    generate.add_argument("--prompt", required=True)
    generate.add_argument("--frame", type=int, default=1)
    generate.add_argument("--width", type=int, default=640)
    generate.add_argument("--height", type=int, default=360)
    generate.add_argument("--seed", type=int)
    generate.add_argument("--provider", default="mock")
    generate.add_argument("--out", default="./output")
    generate.add_argument("--reference", help="Keyframe directory for interpolate")
    generate.set_defaults(func=cmd_generate)

    sequence = sub.add_parser("sequence", help="Generate a frame range")
    sequence.add_argument("--prompt", required=True)
    sequence.add_argument("--start", type=int, default=1)
    sequence.add_argument("--end", type=int, default=24)
    sequence.add_argument("--step", type=int, default=1)
    sequence.add_argument("--width", type=int, default=640)
    sequence.add_argument("--height", type=int, default=360)
    sequence.add_argument("--seed", type=int)
    sequence.add_argument("--provider", default="mock")
    sequence.add_argument("--out", default="./output")
    sequence.add_argument("--keyframes", help="Keyframe directory for interpolate")
    sequence.set_defaults(func=cmd_sequence)

    serve = sub.add_parser("serve", help="Start the MCP stdio server")
    serve.set_defaults(func=cmd_serve)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
