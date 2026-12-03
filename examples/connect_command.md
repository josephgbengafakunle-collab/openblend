---
description: Connect this chat to OpenBlend MCP and show live progress in Blender
---

Connect this chat to OpenBlend before doing anything else.

1. Verify the OpenBlend MCP tools are available and call the capabilities tool. It should report providers `mock`, `interpolate`, and `http`. If the tools are missing, check that the MCP server is registered in this client's config and ask me to reload MCP.
2. If a `blender` MCP server is also registered (tools named like `mcp__blender__*`), verify those tools are available and report their status. Do not use Blender tools unless I ask for scene operations.
3. Confirm OpenBlend is open. Its **OpenBlend AI Activity** panel (3D View N-panel and Render properties) shows live progress from this chat's MCP generation jobs.
4. Reply with one short status line: `OpenBlend MCP: ok | Blender MCP: <ok/unavailable> | Blender: <open/closed>`, then ask what I want to generate.

For every generation request, use the OpenBlend MCP tools with an output directory inside the repository's `output/` folder, and tell me to watch the activity panel in Blender while the job runs.

$ARGUMENTS
