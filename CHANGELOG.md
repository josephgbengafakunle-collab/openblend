# Changelog

## 1.1.0 (2026-12-09)

- Fixed: launching OpenBlend no longer opens a PowerShell / Windows Terminal
  window (`blender.exe` PE subsystem patched from CONSOLE to GUI; installer
  applies the patch automatically).
- Performance: Lite mode defaults (EEVEE TAA 1 viewport / 4 render, 25%
  render resolution, no compositing/shadows/GI/volumetrics/raytracing), with
  a Quick Setup > Performance > Toggle Lite / Quality switch.
- MCP: server now emits live `notifications/progress` and writes a shared
  activity feed; OpenBlend shows an **OpenBlend AI Activity** panel in the
  3D View sidebar and Render properties.
- MCP: Blender bridge is bundled and enabled on first run; it uses the Python
  and `openblend/` package shipped inside the portable app, so no separate
  Python install is needed.
- Added `/openblend` connector commands for OpenCode and Claude Code, and
  registered the MCP server in Claude Desktop.
- Published a portable Windows build as a GitHub release asset.

## 1.0.0

- First public release: rebranded, performance-tuned Blender 5.1.0 build,
  Desktop/Start Menu shortcuts, `.blend` association, GPL-3.0 compliance.
