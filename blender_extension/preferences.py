# Copyright (c) 2026 Tweenloom contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add-on preferences for the Tweenloom extension."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy.types import AddonPreferences


class TweenloomPreferences(AddonPreferences):
    bl_idname = "tweenloom"

    tweenloom_root: StringProperty(
        name="Tweenloom root",
        description="Folder containing the tweenloom Python package (providers/ and mcp_server/)",
        subtype="DIR_PATH",
        default="",
    )
    python_executable: StringProperty(
        name="Python executable",
        description="Python used to launch the MCP server (must be able to import tweenloom)",
        default="python",
    )
    allow_remote: BoolProperty(
        name="Allow remote providers",
        description=(
            "Permit providers that use the network. Scene-derived prompts may leave "
            "this machine. The offline mock provider is always allowed."
        ),
        default=False,
    )

    def draw(self, context):
        layout = self.layout
        layout.label(text="Tweenloom runtime", icon="PLUGIN")
        layout.prop(self, "tweenloom_root")
        layout.prop(self, "python_executable")
        layout.prop(self, "allow_remote")
        layout.label(
            text="Set Tweenloom root to the folder that contains mcp_server/ and providers/.",
            icon="INFO",
        )


def get_preferences() -> TweenloomPreferences | None:
    addon = bpy.context.preferences.addons.get("tweenloom")
    if addon is None:
        return None
    return addon.preferences  # type: ignore[return-value]


def server_root() -> str:
    prefs = get_preferences()
    root = prefs.tweenloom_root if prefs else ""
    if not root:
        raise RuntimeError(
            "Set Tweenloom root in Preferences > Add-ons > Tweenloom first."
        )
    root = bpy.path.abspath(root) if root.startswith("//") else os.path.abspath(root)
    if not os.path.isdir(os.path.join(root, "mcp_server")):
        raise RuntimeError(f"No mcp_server/ package found in {root}")
    return root


def python_executable() -> str:
    prefs = get_preferences()
    return (prefs.python_executable if prefs else "python") or "python"


def remote_allowed() -> bool:
    prefs = get_preferences()
    return bool(prefs and prefs.allow_remote)


def register():
    bpy.utils.register_class(TweenloomPreferences)


def unregister():
    bpy.utils.unregister_class(TweenloomPreferences)
