# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend Blender extension entry point."""

from __future__ import annotations

import bpy

from . import operators, preferences, settings, ui

bl_info = {
    "name": "OpenBlend",
    "version": (0, 1, 0),
    "blender": (5, 1, 0),
    "category": "Render",
    "description": "Generate animation frames through an MCP provider",
}


def register():
    preferences.register()
    operators.register()
    settings.register()
    ui.register()


def unregister():
    ui.unregister()
    settings.unregister()
    operators.unregister()
    preferences.unregister()


if __name__ == "__main__":
    register()
