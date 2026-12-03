# Building OpenBlend Desktop on Windows

OpenBlend Desktop is a rebranded, performance-tuned build of **Blender 5.1.0**
(GPL-3.0-or-later). This document records how it was built and installed on this
machine, and what was changed. Upstream Blender source is **not** stored in this
repository; only the installer/theme/test helpers in `distribution/` are ours.

## Requirements

- Windows 10/11 x64
- Visual Studio 2022 Build Tools (MSVC v143) with the Windows 10/11 SDK
- CMake 3.31 or newer
- Ninja
- Git (or a source tarball of Blender 5.1.0)
- Blender 5.1.0 source tree (about 1 GB, build output about 5 GB)

On this machine the portable toolchain lives in `C:\obuild\tools` (git, cmake,
ninja) and the source in `C:\obuild\blender-5.1.0`.

## Build

Use the **full** target. The *Lite* build excludes Material Preview, and
switching to Material Preview in Lite crashes; full is required.

```powershell
$env:PATH = "C:\obuild\tools\git\cmd;C:\obuild\tools\cmake-3.31.5-windows-x86_64\bin;C:\obuild\tools\ninja;$env:PATH"
cd C:\obuild\blender-5.1.0
cmd /c "make.bat full ninja 2022b"
```

Build output: `C:\obuild\build_windows_Full_x64_vc17_Release\bin\blender.exe`
(about 92 MB). Subsequent incremental builds after changing scripts, the splash
or the icon take roughly 1-2 minutes.

## Install

```powershell
powershell -ExecutionPolicy Bypass -File "distribution\install_openblend.ps1"
```

The script:

1. Runs `cmake_install.cmake` with `CMAKE_INSTALL_PREFIX=C:\OpenBlend`.
2. Creates `C:\OpenBlend\portable` and `portable\config` so user data stays
   beside the app and never touches an installed Blender.
3. Installs `distribution\openblend_theme.py` as a startup script.
4. Installs `openblend.ico` for the executable/shortcut.
5. Patches `blender.exe`'s PE subsystem from **CONSOLE (3)** to **GUI (2)**
   (backup: `blender.exe.bak-console`). Blender's upstream Windows build is a
   console-subsystem binary, so launching `blender.exe` directly makes Windows
   11 open a PowerShell / Windows Terminal window every time. The patch removes
   that console; the app itself and `.blend` association are unaffected.
6. Creates Desktop and Start Menu shortcuts.
7. Registers `.blend` for the current user as **OpenBlend 3D File**, with the
   OpenBlend icon and `"C:\OpenBlend\blender.exe" "%1"` as the open command.
8. Refreshes the shell icon cache.

No admin rights are needed. Installed Blender 4.5/5.1 are left untouched; the
per-user `.blend` association simply takes precedence in Explorer.

The Blender-side MCP bridge (`blender_extension/bridge.py`) already launches the
Python MCP server with `CREATE_NO_WINDOW` on Windows, so AI-driven generation
never opens a console either.

### AI activity in Blender

OpenBlend Desktop installs the OpenBlend add-on (bridge) in
`portable\scripts\addons\openblend` and enables it on first run. Any MCP client
can launch `mcp_server/` (see `examples/opencode_mcp.json` and
`examples/mcp_config.json`). The server writes progress events to
`portable\config\openblend_activity.jsonl`, and the startup script polls that
file to show an **OpenBlend AI Activity** panel in the 3D View sidebar and
Render properties. Client name, current frame and a progress bar update live
while the AI generates frames.

### One-word connector for new chats

Copy `examples/connect_command.md` into your client's global command folder:

- OpenCode: `~/.config/opencode/commands/openblend.md` → run **`/openblend`** in any new chat.
- Claude Code: `~/.claude/commands/openblend.md` → run **`/openblend`** in any new chat.

The command checks MCP (both `openblend` and an optional `blender` server), the
local model gateway, and Blender, then reports a one-line status. The MCP
servers are configured globally, so every new chat already has the tools; the
command is just the one-word "connect and status" signal.

## Rebranding changes

### C++ / resources

| Area | File(s) | Change |
| --- | --- | --- |
| Window title | `source/blender/windowmanager/intern/wm_window.cc` (and related) | app name is `OpenBlend` |
| App identity | `intern/ghost/intern/GHOST_SystemWin32.cc` | `SetCurrentProcessExplicitAppUserModelID(L"openblend.5.1")` so Windows does not group it with Blender |
| Taskbar identity | `intern/ghost/intern/GHOST_WindowWin32.cc` | AUMID `openblend.5.1`, relaunch name `OpenBlend 5.1` |
| Executable resources | `release/windows/icons/winblender.rc` | Product/File/Company = OpenBlend, GPL copyright |
| App icon | `release/windows/icons/winblender.ico` | new multi-size emblem |
| `.blend` icon | `release/windows/icons/winblenderfile.ico` | new document icon |
| Splash | `release/datafiles/splash.png` | 1000x500 charcoal/orange OpenBlend lockup |
| About dialog | `source/blender/windowmanager/intern/wm_splash_screen.cc` | title/links rebranded |
| About panel | `scripts/startup/bl_operators/wm.py` | shows build date, hides empty git hash/branch |

### Python / presets

| Area | File(s) | Change |
| --- | --- | --- |
| Default keymap | `scripts/modules/bpy/utils/__init__.py` | `default_config = "OpenBlend"`; falls back to the new default if a saved preset is missing |
| Keymap presets | `scripts/presets/keyconfig/OpenBlend.py`, `OpenBlend_27x.py` | renamed from Blender presets |
| Theme presets | `scripts/presets/interface_theme/OpenBlend_Dark.xml`, `OpenBlend_Light.xml` | renamed |
| Quick Setup | `scripts/startup/bl_operators/wm.py` | "OpenBlend Dark" theme, "OpenBlend" keymap labels |
| Help links | `scripts/startup/bl_operators/wm.py`, `bl_ui/space_topbar.py` | Bug/Release Notes/Support/Community links point at the OpenBlend GitHub; upstream manual/credits kept for attribution |

### Runtime profile

`distribution/openblend_theme.py` runs at startup. It:

- applies the charcoal + orange theme,
- sets EEVEE as the scene engine (needed for Material Preview),
- Lite mode: disables raytracing, volumetric lighting, fast GI and shadows,
  uses 1 viewport sample / 4 final render samples, 25% render resolution, and
  disables compositing for low-end GPUs,
  keeps Solid shading at startup.
- Quality mode restores higher-quality EEVEE settings: TAA 16, final TAA 64, 100%
  resolution, compositing and shadows enabled, raytracing/volumetrics/GI on.

The active mode is stored in `portable\config\openblend_performance_mode`
(`lite` or `quality`) and defaults to `lite`. It can be switched live with the
Quick Setup > Performance > **Toggle Lite / Quality** operator.

Delete the mode marker to reset to the Lite default on the next GUI launch.

Benchmark notes: on the Intel UHD 620, EEVEE Material Preview redraws were about
1.4 FPS with the old TAA=16 profile, 3.7 FPS at TAA=8, and roughly 12 FPS at
TAA=4. The Lite mode therefore uses TAA=1 for the viewport and TAA=4 for final
renders. The Solid and Wireframe paths use Workbench and remain the fastest options.

Final Lite-mode benchmark (Intel UHD 620, GUI redraw with live Lite settings:
EEVEE, TAA=1 viewport, render TAA=4, 25% resolution, no compositing, no shadows/GI/volumetrics):

| Mode | FPS | Frame time |
| --- | --- | --- |
| SOLID (Workbench) | ~17 | ~59 ms |
| WIREFRAME (Workbench) | ~18 | ~56 ms |
| MATERIAL (EEVEE Lite) | ~0.5 on first switch (shader compile), settles after warm-up | - |
| RENDERED (EEVEE Lite) | ~15.7 | ~64 ms |

Solid and Wireframe are the smooth editing paths; Material Preview / Rendered run
EEVEE at the tightened Lite settings (TAA=1 / 4, 25% resolution) and stay responsive
for light scenes.

## Verification

```powershell
powershell -ExecutionPolicy Bypass -File "distribution\verify_install.ps1"
```

Expected output includes:

```
SHADING_OK WIREFRAME  actual=WIREFRAME  engine=BLENDER_EEVEE
SHADING_OK SOLID      actual=SOLID      engine=BLENDER_EEVEE
SHADING_OK MATERIAL   actual=MATERIAL   engine=BLENDER_EEVEE
SHADING_OK RENDERED   actual=RENDERED   engine=BLENDER_EEVEE
ALL_MODES_OK
```

The script also switches through all 11 workspaces and saves screenshots of
Material Preview and Rendered. Verified on Intel UHD 620 at roughly 400-750 MB
RAM with no crash.

## Notes and gotchas

- Blender 5.1 only exposes `MATERIAL` shading when `scene.render.engine` is
  `BLENDER_EEVEE`; with Workbench the enum has only WIREFRAME/SOLID/RENDERED.
- GUI keyconfig setup does not run under `--background`, so background checks
  can misleadingly report the old keymap name. Verify branding in a GUI launch.
- Startup on this low-end machine takes 8-12 s; a screenshot taken too early
  catches a blank pre-splash window.
- Build metadata shows `1970-01-01 / unknown` when the source tree is not a git
  checkout. The About panel was changed to show the real build date and hide
  empty hash/branch fields.
