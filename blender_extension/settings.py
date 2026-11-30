# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Scene-level OpenBlend settings shown in the Render properties panel."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty
from bpy.types import PropertyGroup

from .operators import PROVIDERS


class OpenBlendSettings(PropertyGroup):
    prompt: StringProperty(
        name="Prompt",
        description="Description sent to the generator for each frame",
        default="",
    )
    frame_start: IntProperty(name="Start", default=1, min=0)
    frame_end: IntProperty(name="End", default=24, min=0)
    width: IntProperty(name="Width", default=1920, min=16, max=8192)
    height: IntProperty(name="Height", default=1080, min=16, max=8192)
    provider: EnumProperty(name="Provider", items=PROVIDERS, default="interpolate")
    keyframe_interval: IntProperty(
        name="Keyframe interval",
        description="Render every Nth frame locally; 0 disables local keyframes",
        default=8,
        min=0,
    )


def register():
    bpy.utils.register_class(OpenBlendSettings)
    bpy.types.Scene.openblend = bpy.props.PointerProperty(type=OpenBlendSettings)


def unregister():
    del bpy.types.Scene.openblend
    bpy.utils.unregister_class(OpenBlendSettings)
