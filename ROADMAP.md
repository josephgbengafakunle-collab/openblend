# OpenBlend - foundation and build plan

## The decision

You suggested taking Blender's **structure** and refining it instead of
inventing everything from scratch. That is the right call.

We copy the *layout and workflow ideas*, not Blender's code:

- workspaces/tabs (Layout, Modeling, Sculpting, UV Editing, Texture Paint,
  Shading, Animation, Rendering, Compositing, Scripting)
- top menus (File, Edit, Render, Window, Help)
- outliner (scene tree), properties panel, toolbar, timeline
- generate/render mode switch

Every one of those is a UI feature we can implement ourselves, lightly.

## Why this is feasible but still large

Blender is ~30 years of work and millions of lines. We are not rebuilding it.
We are building a **lightweight 3D creation app** with the same *shape*, in
layers, where each layer works before the next begins.

The rule: **no fake features**. A tab exists only when it does something.

## Current foundation (done)

`openblend_3d.py` is a real OpenGL viewport:

- grid, axes, orbit/pan/zoom camera
- multiple cube objects, selection, solid/wireframe shading
- add/delete/move/rotate/scale, save/load scene JSON
- F12 "lite render" saves a PNG framebuffer capture
- custom icon, ~small dependency footprint (pygame + PyOpenGL)

Verified: window opens as `OpenBlend 3D` and is responsive.

## Layer plan

### Layer 1 - Application shell (next)
Goal: the Blender-like frame around the viewport.

- menu bar: File, Edit, Render, Window, Help (working dropdowns for app actions)
- workspace tab row: Layout, Modeling, Sculpting, UV, Paint, Shading,
  Animation, Rendering, Compositing, Scripting
- left tool shelf: Select, Move, Rotate, Scale, Add
- right panel: Outliner (object tree) + Properties (transform, shading)
- bottom timeline: frame range, current frame, play/pause stub
- clicking a tab changes which panels/tools are visible

### Layer 2 - Scene model and commands
- scene graph with objects, meshes, materials, transforms
- command stack with undo/redo for every edit
- stable object IDs and selection state

### Layer 3 - Modeling
- primitives: cube, plane, sphere, cylinder
- vertex/edge/face selection modes
- extrude, bevel (simple), delete, duplicate
- import/export OBJ and glTF (subset)

### Layer 4 - Shading and UV
- material slots, base colour, simple preview shading
- UV unwrap basics and a UV editor panel

### Layer 5 - Animation
- keyframes on transform properties
- timeline scrubbing and interpolation
- playback in the viewport

### Layer 6 - Render modes
- **Viewport / Lite**: instant shaded preview, low CPU/GPU
- **Generate**: sparse keyframes + generated in-betweens (already built)
- **Final**: higher-quality offline render to image sequence

Switching modes must not stall the app: generation runs in a worker thread.

### Layer 7 - Scripting and plugins
- Python console workspace
- command API mirroring UI actions
- plugin folder with discovery

### Layer 8 - Packaging
- desktop shortcut and icon (done)
- optional single-file installer later
- project file format `.obproject`

## Architecture

```
UI shell (menus, workspaces, outliner, properties, timeline)
        |
   command stack (undo/redo)
        |
   scene model (objects, meshes, materials, keyframes)
        |
   viewport renderer (OpenGL)  <-->  render/generate providers
        |
   file I/O (.obproject, OBJ, glTF) + plugin API
```

Performance rule: the viewport stays responsive. Anything slow (generation,
final renders, imports) runs off the UI thread with progress reported back.

## Honest scope

This is a multi-month project if done properly. That is fine — the point is
that every layer above is real and usable when it lands. We will not claim a
feature until it works.
