# OpenBlend theme - charcoal + orange, applied on every launch.
import bpy
import json
import os
import time
from pathlib import Path

_AI_ACTIVITY = {
    "client": "",
    "tool": "",
    "status": "idle",
    "message": "Idle - no AI job running",
    "progress": 0.0,
    "total": 0,
    "ts": 0.0,
}
_AI_ACTIVITY_FILE = None

ACCENT = (1.0, 0.48, 0.09)
ACCENT_DARK = (0.42, 0.20, 0.04)
CHARCOAL = (0.055, 0.065, 0.08)
PANEL = (0.09, 0.105, 0.13)
PANEL_ALT = (0.115, 0.13, 0.16)
OUTLINE = (0.20, 0.22, 0.26)
TEXT = (0.90, 0.93, 0.96)
TEXT_DIM = (0.62, 0.66, 0.72)

WCOL_GROUPS = (
    "wcol_regular", "wcol_tool", "wcol_toolbar_item", "wcol_radio", "wcol_text",
    "wcol_option", "wcol_toggle", "wcol_num", "wcol_numslider", "wcol_box",
    "wcol_curve", "wcol_menu", "wcol_pulldown", "wcol_menu_back", "wcol_pie_menu",
    "wcol_tooltip", "wcol_menu_item", "wcol_scroll", "wcol_progress",
    "wcol_list_item", "wcol_state", "wcol_tab",
)

AREA_THEMES = (
    "view_3d", "topbar", "properties", "outliner", "dopesheet_editor",
    "node_editor", "text_editor", "console", "info", "statusbar",
    "file_browser", "sequence_editor", "spreadsheet", "image_editor",
    "graph_editor", "clip_editor", "nla_editor", "preferences",
)


def _set(target, attr, value):
    if target is None or not hasattr(target, attr):
        return
    try:
        setattr(target, attr, value)
    except (TypeError, ValueError, AttributeError):
        pass


def style_widgets(ui):
    for name in WCOL_GROUPS:
        wcol = getattr(ui, name, None)
        if wcol is None:
            continue
        _set(wcol, "inner", PANEL)
        _set(wcol, "inner_sel", ACCENT_DARK)
        _set(wcol, "item", ACCENT)
        _set(wcol, "text", TEXT)
        _set(wcol, "text_sel", (1.0, 1.0, 1.0))
        _set(wcol, "outline", OUTLINE)
        _set(wcol, "outline_sel", ACCENT)
        _set(wcol, "shadetop", (0.02, 0.02, 0.02))
        _set(wcol, "shadedown", (-0.02, -0.02, -0.02))

    for attr, value in (
        ("panel_back", PANEL),
        ("panel_sub_back", PANEL_ALT),
        ("panel_header", CHARCOAL),
        ("panel_title", ACCENT),
        ("panel_text", TEXT),
        ("panel_outline", OUTLINE),
        ("panel_active", ACCENT_DARK),
        ("editor_border", OUTLINE),
        ("editor_outline", OUTLINE),
        ("editor_outline_active", ACCENT),
        ("axis_x", (0.95, 0.35, 0.20)),
        ("axis_y", (0.35, 0.80, 0.40)),
        ("axis_z", (0.30, 0.50, 0.95)),
        ("icon_saturation", 0.75),
    ):
        _set(ui, attr, value)


def style_area(area):
    space = getattr(area, "space", None)
    if space is None:
        return
    _set(space, "header", CHARCOAL)
    _set(space, "title", ACCENT)
    _set(space, "text", TEXT)
    _set(space, "text_hi", ACCENT)
    _set(space, "header_text", TEXT)
    _set(space, "header_text_hi", ACCENT)
    gradients = getattr(space, "gradients", None)
    if gradients is not None:
        _set(gradients, "high_gradient", (0.075, 0.085, 0.105))
        _set(gradients, "gradient", (0.045, 0.052, 0.065))


EXTRA_UI = (
    ("gizmo_hi", ACCENT),
    ("gizmo_primary", ACCENT),
    ("gizmo_secondary", PANEL_ALT),
    ("gizmo_view_align", ACCENT_DARK),
    ("gizmo_a", (0.95, 0.35, 0.20)),
    ("gizmo_b", (0.30, 0.50, 0.95)),
    ("icon_scene", ACCENT),
    ("icon_collection", ACCENT_DARK),
    ("icon_object", ACCENT),
    ("icon_object_data", ACCENT_DARK),
    ("icon_modifier", ACCENT),
    ("icon_shading", ACCENT),
    ("icon_folder", ACCENT_DARK),
    ("icon_autokey", (0.95, 0.25, 0.20)),
    ("widget_text_cursor", ACCENT),
    ("transparent_checker_primary", (0.10, 0.11, 0.13)),
    ("transparent_checker_secondary", (0.14, 0.15, 0.18)),
)

V3D_EXTRA = (
    ("grid", (0.13, 0.12, 0.12)),
    ("grid_major", (0.18, 0.15, 0.12)),
    ("wire", (0.55, 0.58, 0.63)),
    ("wire_edit", ACCENT),
    ("object_selected", ACCENT_DARK),
    ("object_active", ACCENT),
    ("vertex", (0.60, 0.64, 0.70)),
    ("vertex_select", ACCENT),
    ("edge", (0.55, 0.58, 0.63)),
    ("edge_select", ACCENT),
    ("face", (0.40, 0.43, 0.48)),
    ("face_select", ACCENT_DARK),
)

COLLECTION_COLOURS = (
    (1.0, 0.48, 0.09),
    (0.95, 0.62, 0.20),
    (0.85, 0.32, 0.12),
    (0.70, 0.70, 0.74),
    (0.35, 0.62, 0.95),
    (0.40, 0.80, 0.50),
    (0.85, 0.35, 0.55),
    (0.60, 0.50, 0.85),
)

for theme in bpy.context.preferences.themes:
    style_widgets(theme.user_interface)
    for attr, value in EXTRA_UI:
        _set(theme.user_interface, attr, value)
    for area_name in AREA_THEMES:
        style_area(getattr(theme, area_name, None))
    view = getattr(theme, "view_3d", None)
    for attr, value in V3D_EXTRA:
        _set(view, attr, value)

    collections = getattr(theme, "collection_color", None)
    if collections is not None:
        for index, colour in enumerate(collections):
            if index < len(COLLECTION_COLOURS):
                _set(colour, "color", COLLECTION_COLOURS[index])

    strips = getattr(theme, "strip_color", None)
    if strips is not None:
        for index, colour in enumerate(strips):
            base = COLLECTION_COLOURS[index % len(COLLECTION_COLOURS)]
            _set(colour, "color", tuple(c * 0.7 for c in base))

def _performance_defaults():
    """Apply the OpenBlend Lite or Quality performance mode, then respect user choices."""
    try:
        from pathlib import Path

        config = Path(bpy.utils.user_resource("CONFIG", create=True))
        mode_marker = config / "openblend_performance_mode"
        mode = "lite"
        if mode_marker.exists():
            try:
                mode = mode_marker.read_text(encoding="utf-8").strip().lower() or "lite"
            except Exception:
                mode = "lite"

        scene = bpy.context.scene
        if scene is not None:
            # Blender 5.1 only offers Material Preview when the scene engine is
            # EEVEE. Keep EEVEE active with light settings so the preview modes
            # stay usable on integrated GPUs; startup shading remains Solid.
            if scene.render.engine != "BLENDER_EEVEE":
                scene.render.engine = "BLENDER_EEVEE"
            eevee = getattr(scene, "eevee", None)

            if mode == "quality":
                scene.render.resolution_percentage = 100
                _set(scene.render, "use_compositing", True)
                if eevee is not None:
                    _set(eevee, "use_raytracing", True)
                    _set(eevee, "use_volumetric_lights", True)
                    _set(eevee, "use_fast_gi", True)
                    _set(eevee, "use_shadows", True)
                    _set(eevee, "taa_samples", 16)
                    _set(eevee, "taa_render_samples", 64)
            else:
                scene.render.resolution_percentage = 25
                _set(scene.render, "use_compositing", False)
                if eevee is not None:
                    _set(eevee, "use_raytracing", False)
                    _set(eevee, "use_volumetric_lights", False)
                    _set(eevee, "use_fast_gi", False)
                    _set(eevee, "use_shadows", False)
                    _set(eevee, "taa_samples", 1)
                    _set(eevee, "taa_render_samples", 4)

        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type != "VIEW_3D":
                    continue
                space = area.spaces.active
                _set(space.shading, "type", "SOLID")
                _set(space.shading, "light", "STUDIO")
                _set(space.shading, "show_cavity", False)
                _set(space.shading, "show_shadows", False)

        mode_marker.write_text(mode, encoding="utf-8")
    except Exception as error:
        print("OpenBlend performance profile skipped:", error)
    return None


def _poll_ai_activity():
    """Read the MCP activity feed so Blender shows live AI progress."""
    global _AI_ACTIVITY
    try:
        event = None
        if _AI_ACTIVITY_FILE is not None and _AI_ACTIVITY_FILE.exists():
            with _AI_ACTIVITY_FILE.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    line = line.strip()
                    if line:
                        event = line
        if event:
            data = json.loads(event)
            if time.time() - float(data.get("ts", 0)) <= 300:
                _AI_ACTIVITY = data
            else:
                _AI_ACTIVITY = dict(_AI_ACTIVITY, status="idle", message="Idle - no AI job running")
        elif _AI_ACTIVITY.get("status") not in (None, "idle"):
            _AI_ACTIVITY = dict(_AI_ACTIVITY, status="idle", message="Idle - no AI job running")
    except Exception:
        pass
    try:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type in {"VIEW_3D", "PROPERTIES"}:
                    area.tag_redraw()
    except Exception:
        pass
    return 0.5


def _draw_ai_activity(layout):
    status = _AI_ACTIVITY.get("status", "idle")
    message = _AI_ACTIVITY.get("message") or status
    client = _AI_ACTIVITY.get("client") or "AI"
    if status == "idle":
        layout.label(text="Idle - no AI job running", icon="INFO")
        layout.label(text="Connect Claude or OpenCode via MCP to generate frames.")
        return
    icon = "PLAY" if status == "running" else ("CHECKMARK" if status == "succeeded" else "TIME")
    layout.label(text="{}: {}".format(client, message), icon=icon)
    total = _AI_ACTIVITY.get("total")
    progress = float(_AI_ACTIVITY.get("progress", 0))
    if total:
        done = int(round(progress * int(total)))
        layout.progress(min(max(progress, 0.0), 1.0), text="{}/{}".format(done, total))


class OPENBLEND_PT_ai_activity(bpy.types.Panel):
    bl_label = "OpenBlend AI Activity"
    bl_idname = "OPENBLEND_PT_ai_activity"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "OpenBlend"

    def draw(self, context):
        _draw_ai_activity(self.layout)


class OPENBLEND_PT_ai_activity_render(bpy.types.Panel):
    bl_label = "OpenBlend AI Activity"
    bl_idname = "OPENBLEND_PT_ai_activity_render"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"

    def draw(self, context):
        _draw_ai_activity(self.layout)


def register():
    global _AI_ACTIVITY_FILE
    try:
        config = Path(bpy.utils.user_resource("CONFIG", create=True))
    except Exception:
        config = Path(os.getcwd())
    override = os.environ.get("OPENBLEND_ACTIVITY_FILE")
    _AI_ACTIVITY_FILE = Path(override) if override else config / "openblend_activity.jsonl"
    bpy.utils.register_class(OPENBLEND_PT_ai_activity)
    bpy.utils.register_class(OPENBLEND_PT_ai_activity_render)
    bpy.app.timers.register(_poll_ai_activity, first_interval=0.5, persistent=True)
    bpy.app.timers.register(_performance_defaults, first_interval=1.0)
    try:
        if "openblend" not in bpy.context.preferences.addons:
            bpy.ops.preferences.addon_enable(module="openblend")
    except Exception:
        pass


def unregister():
    if bpy.app.timers.is_registered(_poll_ai_activity):
        bpy.app.timers.unregister(_poll_ai_activity)
    if bpy.app.timers.is_registered(_performance_defaults):
        bpy.app.timers.unregister(_performance_defaults)
    bpy.utils.unregister_class(OPENBLEND_PT_ai_activity_render)
    bpy.utils.unregister_class(OPENBLEND_PT_ai_activity)


print("OpenBlend theme applied")
