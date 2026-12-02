"""Switch through every workspace and viewport shading mode to catch crashes."""
import bpy

ENGINE = "BLENDER_EEVEE"
scene = bpy.context.scene
scene.render.engine = ENGINE
scene.eevee.taa_samples = 8
scene.eevee.taa_render_samples = 16
scene.eevee.use_raytracing = False
print(f"ENGINE_SET {scene.render.engine}", flush=True)

STEPS = []

for workspace in bpy.data.workspaces:
    STEPS.append(("workspace", workspace.name))


def advance():
    if not STEPS:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.shading.type = "SOLID"
        window = bpy.context.window
        if window is not None:
            window.workspace = bpy.data.workspaces["Layout"]
        print("ALL_MODES_OK", flush=True)
        return None

    kind, name = STEPS.pop(0)
    try:
        if kind == "workspace":
            window = bpy.context.window
            if window is not None:
                window.workspace = bpy.data.workspaces[name]
            print(f"WORKSPACE_OK {name}", flush=True)
            return 0.5
        else:
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type == "VIEW_3D":
                        area.spaces.active.shading.type = name
            current = None
            for area in bpy.context.screen.areas:
                if area.type == "VIEW_3D":
                    current = area.spaces.active.shading.type
                    break
            print(f"SHADING_OK {name} actual={current} engine={scene.render.engine}", flush=True)
            return 6.0 if name in {"MATERIAL", "RENDERED"} else 0.8
    except Exception as error:
        print(f"STEP_FAILED {kind} {name}: {error}", flush=True)
        return 0.8


for mode in ("WIREFRAME", "SOLID", "MATERIAL", "RENDERED", "SOLID"):
    STEPS.append(("shading", mode))

bpy.app.timers.register(advance, first_interval=4.0)
