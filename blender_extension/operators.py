# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend operators."""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty
from bpy.types import Operator

from . import preferences
from .bridge import McpClient, McpError

PROVIDERS = [
    (
        "interpolate",
        "Free: keyframe interpolation",
        "Render sparse keyframes locally; generate in-between frames offline, no key or network",
    ),
    ("mock", "Offline mock", "Deterministic procedural frames; no network"),
    ("http", "HTTP API", "Requires OPENBLEND_API_URL and optional OPENBLEND_API_KEY"),
]


def _openblend_output_dir(scene) -> str:
    base = bpy.path.abspath(scene.render.filepath) or bpy.path.abspath("//")
    if base and not os.path.isdir(base):
        base = os.path.dirname(base)
    return os.path.join(base or bpy.path.abspath("//"), "openblend_frames")


def _render_keyframes(scene, output_dir: str, start: int, end: int, interval: int) -> list[str]:
    os.makedirs(output_dir, exist_ok=True)
    old_path = scene.render.filepath
    old_format = scene.render.image_settings.file_format
    written: list[str] = []
    try:
        scene.render.image_settings.file_format = "PNG"
        for frame in range(start, end + 1, interval):
            path = os.path.join(output_dir, f"key_{frame:06d}.png")
            scene.frame_set(frame)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            written.append(path)
    finally:
        scene.render.filepath = old_path
        scene.render.image_settings.file_format = old_format
    return written


def _add_image_strip(scene, paths: list[str], start: int) -> bool:
    if not paths:
        return False
    scene.sequence_editor_create()
    editor = scene.sequence_editor
    strips = getattr(editor, "strips", None)
    if strips is None:
        strips = getattr(editor, "sequences", None)
    if strips is None:
        return False
    first = paths[0]
    strip = strips.new_image(
        name="OpenBlend",
        filepath=first,
        channel=2,
        frame_start=start,
    )
    for path in paths[1:]:
        strip.elements.append(filename=os.path.basename(path))
    strip.frame_final_duration = len(paths)
    return True


class OPENBLEND_OT_generate_sequence(Operator):
    """Generate frames through an MCP provider and load them into the sequencer."""

    bl_idname = "openblend.generate_sequence"
    bl_label = "Generate Frame Sequence"
    bl_options = {"REGISTER", "UNDO"}

    prompt: StringProperty(
        name="Prompt",
        description="Description sent to the generator for every frame",
        default="",
    )
    frame_start: IntProperty(name="Start", default=1, min=0)
    frame_end: IntProperty(name="End", default=24, min=0)
    width: IntProperty(name="Width", default=1920, min=16, max=8192)
    height: IntProperty(name="Height", default=1080, min=16, max=8192)
    provider: EnumProperty(name="Provider", items=PROVIDERS, default="mock")
    keyframe_interval: IntProperty(
        name="Keyframe interval",
        description="0 disables local keyframe rendering; otherwise render every Nth frame locally",
        default=0,
        min=0,
    )

    def execute(self, context):
        scene = context.scene
        if self.frame_end < self.frame_start:
            self.report({"ERROR"}, "End frame must be >= start frame")
            return {"CANCELLED"}
        if self.provider == "http" and not preferences.remote_allowed():
            self.report(
                {"ERROR"},
                "Enable 'Allow remote providers' in OpenBlend add-on preferences first.",
            )
            return {"CANCELLED"}
        if self.provider == "interpolate" and not self.keyframe_interval:
            self.report(
                {"ERROR"},
                "Interpolation needs local keyframes: set Keyframe interval to 2 or more.",
            )
            return {"CANCELLED"}

        output_dir = _openblend_output_dir(scene)
        if self.keyframe_interval:
            try:
                keys = _render_keyframes(
                    scene, output_dir, self.frame_start, self.frame_end, self.keyframe_interval
                )
                self.report({"INFO"}, f"Rendered {len(keys)} local keyframes")
            except Exception as exc:
                self.report({"ERROR"}, f"Local keyframe render failed: {exc}")
                return {"CANCELLED"}

        try:
            with McpClient() as client:
                result = client.call_tool(
                    "generate_sequence",
                    {
                        "prompt": self.prompt,
                        "frame_start": self.frame_start,
                        "frame_end": self.frame_end,
                        "width": self.width,
                        "height": self.height,
                        "provider": self.provider,
                        "output_dir": output_dir,
                        "keyframe_dir": (
                            output_dir if self.provider == "interpolate" else None
                        ),
                    },
                )
        except (McpError, OSError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        paths = [item["path"] for item in result.get("frames", []) if os.path.isfile(item["path"])]
        if not paths:
            self.report({"ERROR"}, "No frames were generated")
            return {"CANCELLED"}

        added = _add_image_strip(scene, paths, self.frame_start)
        message = f"Generated {len(paths)} frames into {output_dir}"
        if not added:
            message += " (sequencer strip could not be created; frames are on disk)"
        self.report({"INFO"}, message)
        return {"FINISHED"}


class OPENBLEND_OT_probe_provider(Operator):
    bl_idname = "openblend.probe_provider"
    bl_label = "Check OpenBlend Provider"
    bl_options = {"REGISTER"}

    provider: EnumProperty(name="Provider", items=PROVIDERS, default="mock")

    def execute(self, context):
        try:
            with McpClient() as client:
                info = client.call_tool("probe_provider", {"provider": self.provider})
        except (McpError, OSError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"{self.provider}: {info}")
        return {"FINISHED"}


CLASSES = (OPENBLEND_OT_generate_sequence, OPENBLEND_OT_probe_provider)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
