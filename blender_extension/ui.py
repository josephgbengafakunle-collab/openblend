# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend UI panel in the Render properties tab."""

from __future__ import annotations

from bpy.types import Panel


class OPENBLEND_PT_generate(Panel):
    bl_label = "OpenBlend Generation"
    bl_idname = "OPENBLEND_PT_generate"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.openblend

        layout.prop(settings, "prompt")
        row = layout.row(align=True)
        row.prop(settings, "frame_start", text="Start")
        row.prop(settings, "frame_end", text="End")
        row = layout.row(align=True)
        row.prop(settings, "width", text="Width")
        row.prop(settings, "height", text="Height")
        layout.prop(settings, "provider")
        layout.prop(settings, "keyframe_interval")

        operation = layout.operator("openblend.generate_sequence", text="Generate Frames")
        operation.prompt = settings.prompt
        operation.frame_start = settings.frame_start
        operation.frame_end = settings.frame_end
        operation.width = settings.width
        operation.height = settings.height
        operation.provider = settings.provider
        operation.keyframe_interval = settings.keyframe_interval

        layout.operator("openblend.probe_provider", text="Check Provider").provider = (
            settings.provider
        )
        layout.label(
            text="Remote providers require explicit approval in add-on preferences.",
            icon="INFO",
        )


def register():
    from bpy.utils import register_class

    register_class(OPENBLEND_PT_generate)


def unregister():
    from bpy.utils import unregister_class

    unregister_class(OPENBLEND_PT_generate)
