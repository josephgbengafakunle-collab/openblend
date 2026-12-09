# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add-on preferences for the OpenBlend extension."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy.types import AddonPreferences


class OpenBlendPreferences(AddonPreferences):
    bl_idname = "openblend"

    openblend_root: StringProperty(
        name="OpenBlend root",
        description="Folder containing the openblend Python package (providers/ and mcp_server/)",
        subtype="DIR_PATH",
        default="",
    )
    python_executable: StringProperty(
        name="Python executable",
        description="Python used to launch the MCP server (must be able to import openblend)",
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
        layout.label(text="OpenBlend runtime", icon="PLUGIN")
        layout.prop(self, "openblend_root")
        layout.prop(self, "python_executable")
        layout.prop(self, "allow_remote")
        layout.label(
            text="Set OpenBlend root to the folder that contains mcp_server/ and providers/.",
            icon="INFO",
        )


def get_preferences() -> OpenBlendPreferences | None:
    addon = bpy.context.preferences.addons.get("openblend")
    if addon is None:
        return None
    return addon.preferences  # type: ignore[return-value]


def server_root() -> str:
    prefs = get_preferences()
    root = prefs.openblend_root if prefs else ""
    if not root:
        root = os.environ.get("OPENBLEND_ROOT", "")
    if not root:
        # Portable release: mcp_server/ and providers/ ship beside blender.exe.
        app_dir = os.path.dirname(bpy.app.binary_path)
        bundled = os.path.join(app_dir, "openblend")
        if os.path.isdir(os.path.join(bundled, "mcp_server")):
            root = bundled
    if not root:
        raise RuntimeError(
            "Set OpenBlend root in Preferences > Add-ons > OpenBlend first, "
            "or set OPENBLEND_ROOT to the folder containing mcp_server/."
        )
    root = bpy.path.abspath(root) if root.startswith("//") else os.path.abspath(root)
    if not os.path.isdir(os.path.join(root, "mcp_server")):
        raise RuntimeError(f"No mcp_server/ package found in {root}")
    return root


def python_executable() -> str:
    prefs = get_preferences()
    executable = (prefs.python_executable if prefs else "") or os.environ.get("OPENBLEND_PYTHON", "")
    if executable:
        return executable
    # Prefer the Python bundled with the portable OpenBlend app.
    bundled = os.path.join(
        os.path.dirname(bpy.app.binary_path), "5.1", "python", "bin", "python.exe"
    )
    if os.path.isfile(bundled):
        return bundled
    return "python"


def remote_allowed() -> bool:
    prefs = get_preferences()
    return bool(prefs and prefs.allow_remote)


def register():
    bpy.utils.register_class(OpenBlendPreferences)


def unregister():
    bpy.utils.unregister_class(OpenBlendPreferences)
