# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend MCP tools."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from providers.base import FrameRequest
from providers.registry import describe_providers, get_provider

from .jobs import JobStore

MAX_FRAMES = int(os.environ.get("OPENBLEND_MAX_FRAMES", "3600"))
MAX_PROMPT = 8000
MAX_OUTPUT_ROOT = os.environ.get("OPENBLEND_OUTPUT_ROOT", os.getcwd())
ACTIVITY_FILE = os.environ.get("OPENBLEND_ACTIVITY_FILE", "")

TOOLS: list[dict[str, Any]] = [
    {
        "name": "describe_capabilities",
        "description": "List OpenBlend providers, limits and version. No secrets are returned.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "probe_provider",
        "description": "Check whether a named generation provider is configured and usable.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "mock or http"}
            },
            "required": ["provider"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_frame",
        "description": "Generate one frame from a prompt and return its local file path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"},
                "frame": {"type": "integer", "minimum": 0},
                "width": {"type": "integer", "minimum": 16, "maximum": 8192},
                "height": {"type": "integer", "minimum": 16, "maximum": 8192},
                "seed": {"type": "integer"},
                "provider": {"type": "string"},
                "output_dir": {"type": "string"},
                "reference_path": {
                    "type": "string",
                    "description": "Keyframe directory for the interpolate provider",
                },
            },
            "required": ["prompt", "frame", "width", "height", "output_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_sequence",
        "description": (
            "Generate an inclusive frame range. Returns a manifest of local image paths. "
            "Existing paths are never overwritten silently."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"},
                "frame_start": {"type": "integer", "minimum": 0},
                "frame_end": {"type": "integer", "minimum": 0},
                "width": {"type": "integer", "minimum": 16, "maximum": 8192},
                "height": {"type": "integer", "minimum": 16, "maximum": 8192},
                "step": {"type": "integer", "minimum": 1, "default": 1},
                "seed": {"type": "integer"},
                "provider": {"type": "string"},
                "output_dir": {"type": "string"},
                "keyframe_dir": {
                    "type": "string",
                    "description": "Directory of key_*.png files for the interpolate provider",
                },
            },
            "required": ["prompt", "frame_start", "frame_end", "width", "height", "output_dir"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_job",
        "description": "Read the current state of one generation job.",
        "inputSchema": {
            "type": "object",
            "properties": {"job_id": {"type": "string"}},
            "required": ["job_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_jobs",
        "description": "List recent generation jobs, newest last.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100}},
            "additionalProperties": False,
        },
    },
]


class ToolContext:
    def __init__(self, store: JobStore | None = None, progress_callback=None) -> None:
        self.store = store or JobStore()
        self.progress_callback = progress_callback
        self.progress_token = None
        self.client_name = "AI"
        self.tool_name = ""

    def _emit_progress(self, job_id: str, status: str, progress: float, total: int | None = None, message: str | None = None) -> None:
        event = {
            "ts": time.time(),
            "client": self.client_name,
            "tool": self.tool_name,
            "job": job_id,
            "status": status,
            "progress": progress,
            "total": total,
            "message": message,
        }
        if ACTIVITY_FILE:
            try:
                from pathlib import Path

                path = Path(ACTIVITY_FILE)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            except Exception:
                pass
        if self.progress_callback is None:
            return
        self.progress_callback({
            "jsonrpc": "2.0",
            "method": "notifications/progress",
            "params": {
                "progressToken": self.progress_token,
                "progress": progress,
                "total": total,
                "message": message,
            },
        })

    # -- validation -------------------------------------------------
    @staticmethod
    def _string(args: dict[str, Any], key: str, maximum: int | None = None) -> str:
        value = args.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
        if maximum is not None and len(value) > maximum:
            raise ValueError(f"{key} exceeds {maximum} characters")
        return value

    @staticmethod
    def _int(args: dict[str, Any], key: str, low: int, high: int) -> int:
        value = args.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{key} must be an integer")
        if not low <= value <= high:
            raise ValueError(f"{key} must be between {low} and {high}")
        return value

    @staticmethod
    def _optional_string(
        args: dict[str, Any], key: str, maximum: int = 4096
    ) -> str | None:
        value = args.get(key)
        if value is None:
            return None
        if not isinstance(value, str) or len(value) > maximum:
            raise ValueError(f"{key} must be a string of at most {maximum} characters")
        return value

    @staticmethod
    def _safe_output_dir(value: str) -> str:
        path = os.path.abspath(os.path.expanduser(value))
        root = os.path.abspath(os.path.expanduser(MAX_OUTPUT_ROOT))
        try:
            inside = os.path.commonpath([root, path]) == root
        except ValueError:
            inside = False
        if not inside:
            raise ValueError(
                f"output_dir must be inside OPENBLEND_OUTPUT_ROOT ({root})"
            )
        return path

    @staticmethod
    def _provider(name: str | None):
        return get_provider(name)

    # -- handlers ---------------------------------------------------
    def describe_capabilities(self, args: dict[str, Any]) -> dict[str, Any]:
        return {
            "ok": True,
            "version": "0.1.0",
            "providers": describe_providers(),
            "limits": {
                "max_frames_per_sequence": MAX_FRAMES,
                "max_prompt_characters": MAX_PROMPT,
                "width": [16, 8192],
                "height": [16, 8192],
                "output_root": os.path.abspath(MAX_OUTPUT_ROOT),
            },
            "network": "Only the selected provider decides whether network is used.",
        }

    def probe_provider(self, args: dict[str, Any]) -> dict[str, Any]:
        name = self._string(args, "provider", 64).lower()
        provider = self._provider(name)
        return {"ok": True, "name": provider.name, **provider.availability()}

    def generate_frame(self, args: dict[str, Any]) -> dict[str, Any]:
        prompt = self._string(args, "prompt", MAX_PROMPT)
        frame = self._int(args, "frame", 0, MAX_FRAMES)
        width = self._int(args, "width", 16, 8192)
        height = self._int(args, "height", 16, 8192)
        output_dir = self._safe_output_dir(self._string(args, "output_dir", 4096))
        seed = args.get("seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise ValueError("seed must be an integer")
        provider_name = args.get("provider")
        if provider_name is not None and not isinstance(provider_name, str):
            raise ValueError("provider must be a string")

        reference = self._optional_string(args, "reference_path")
        provider = self._provider(provider_name)
        job = self.store.create(
            "generate_frame",
            {
                "prompt": prompt,
                "frame": frame,
                "width": width,
                "height": height,
                "output_dir": output_dir,
                "provider": provider.name,
            },
        )
        self._emit_progress(job.id, "queued", 0, 1, "Queued")
        try:
            started = time.monotonic()
            result = provider.generate(
                FrameRequest(prompt, frame, width, height, seed, reference), output_dir
            )
            payload = {
                "ok": True,
                "job": job.id,
                "frame": result.frame,
                "path": result.path,
                "width": result.width,
                "height": result.height,
                "provider": result.provider,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
                "metadata": result.metadata,
            }
            self.store.update(job, status="succeeded", result=payload)
            self._emit_progress(job.id, "succeeded", 1, 1, "Completed")
            return payload
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            self.store.update(job, status="failed", error=message)
            self._emit_progress(job.id, "failed", 1, 1, message)
            return {"ok": False, "job": job.id, "error": message}

    def generate_sequence(self, args: dict[str, Any]) -> dict[str, Any]:
        prompt = self._string(args, "prompt", MAX_PROMPT)
        start = self._int(args, "frame_start", 0, MAX_FRAMES)
        end = self._int(args, "frame_end", 0, MAX_FRAMES)
        if end < start:
            raise ValueError("frame_end must be >= frame_start")
        step = args.get("step", 1)
        if isinstance(step, bool) or not isinstance(step, int) or step < 1:
            raise ValueError("step must be a positive integer")
        if (end - start) // step + 1 > MAX_FRAMES:
            raise ValueError(f"sequence exceeds {MAX_FRAMES} frames")
        width = self._int(args, "width", 16, 8192)
        height = self._int(args, "height", 16, 8192)
        output_dir = self._safe_output_dir(self._string(args, "output_dir", 4096))
        seed = args.get("seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise ValueError("seed must be an integer")
        provider_name = args.get("provider")
        if provider_name is not None and not isinstance(provider_name, str):
            raise ValueError("provider must be a string")
        keyframe_dir = self._optional_string(args, "keyframe_dir")
        provider = self._provider(provider_name)

        frames = list(range(start, end + 1, step))
        job = self.store.create(
            "generate_sequence",
            {
                "prompt": prompt,
                "frames": [frames[0], frames[-1]],
                "count": len(frames),
                "output_dir": output_dir,
                "provider": provider.name,
            },
        )
        self._emit_progress(job.id, "queued", 0, len(frames), "Queued")
        completed: list[dict[str, Any]] = []
        failures: list[dict[str, Any]] = []
        started = time.monotonic()
        try:
            for frame in frames:
                result = provider.generate(
                    FrameRequest(prompt, frame, width, height, seed, keyframe_dir),
                    output_dir,
                )
                completed.append(
                    {
                        "frame": frame,
                        "path": result.path,
                        "width": result.width,
                        "height": result.height,
                    }
                )
                self._emit_progress(
                    job.id,
                    "running",
                    len(completed) / len(frames),
                    len(frames),
                    f"Generated frame {frame}/{end}",
                )
            payload = {
                "ok": not failures,
                "job": job.id,
                "provider": provider.name,
                "requested": len(frames),
                "completed": len(completed),
                "failed": len(failures),
                "frames": completed,
                "failures": failures,
                "output_dir": output_dir,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
            }
            self.store.update(
                job,
                status="succeeded" if not failures else "partial",
                result=payload,
            )
            self._emit_progress(job.id, "succeeded", 1, len(frames), "Completed")
            return payload
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            self.store.update(job, status="failed", error=message)
            self._emit_progress(job.id, "failed", 1, len(frames), message)
            return {"ok": False, "job": job.id, "error": message}

    def get_job(self, args: dict[str, Any]) -> dict[str, Any]:
        job_id = self._string(args, "job_id", 128)
        job = self.store.get(job_id)
        if job is None:
            raise ValueError(f"Unknown job: {job_id}")
        return {"ok": True, "job": job.public()}

    def list_jobs(self, args: dict[str, Any]) -> dict[str, Any]:
        limit = args.get("limit", 20)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        return {"ok": True, "jobs": [job.public() for job in self.store.list(limit)]}


def build_dispatcher(progress_callback=None) -> tuple[Any, ToolContext]:
    from .protocol import Dispatcher

    context = ToolContext(progress_callback=progress_callback)
    handlers = {
        "describe_capabilities": context.describe_capabilities,
        "probe_provider": context.probe_provider,
        "generate_frame": context.generate_frame,
        "generate_sequence": context.generate_sequence,
        "get_job": context.get_job,
        "list_jobs": context.list_jobs,
    }
    dispatcher = Dispatcher(TOOLS, handlers, context)
    return dispatcher, context
