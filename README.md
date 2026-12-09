# OpenBlend ⚡

### Blender power. Lite speed.

**OpenBlend is Blender 5.1.0 rebuilt for the machines everyone else forgot.**
It keeps real Material Preview and Rendered modes — but with a Lite profile
that stays smooth on low-end laptops and integrated GPUs like the Intel UHD 620.
No console window, no installer, no account, no API key. Just open it and create.

[**⬇ DOWNLOAD OPENBLEND 1.1.0 — portable Windows app (282 MB)**](https://josephgbengafakunle-collab.github.io/openblend/)

- ⚡ **Actually lite** — TAA 1 viewport / 4 render, 25% resolution, no
  compositing/shadows/GI/volumetrics; Solid & Wireframe fly on Workbench.
- 🤖 **AI-ready** — connect Claude Code, Claude Desktop or OpenCode through
  MCP and watch frames appear in Blender with a live activity panel.
- 🪶 **Portable** — extract and run; everything stays in one folder.
- 🔓 **Free & open** — GPL-3.0-or-later, `.blend` files stay Blender-compatible.

OpenBlend has two parts:

- **OpenBlend Desktop** — a rebranded, performance-tuned build of Blender 5.1.0
  (GPL-3.0-or-later), installed at `C:\OpenBlend` on this PC. It keeps `.blend`
  compatibility while replacing Blender's visible branding, icons, splash and
  theme, and adds low-end defaults.
- **OpenBlend companion tools** — the MCP server, free offline frame
  interpolation providers, and Blender extension in this repository. They
  generate in-between frames without a paid API.

OpenBlend Desktop is a fork of Blender's C++ core. The companion tools are
original code. See [BUILD_WINDOWS.md](BUILD_WINDOWS.md) for the build and
install recipe, and [OWNERSHIP.md](OWNERSHIP.md) for licensing and attribution.

## Product goals

- **Lightweight**: small install, low RAM/CPU use, runs on low-end PCs.
- **User friendly**: one clear "Generate / Render" choice, no API keys or
  configuration needed for the free path.
- **No renderer lag**: avoid rendering every frame locally. Generate in-betweens
  from sparse keyframes, or use the offline procedural generator, so switching
  between generate and render modes does not stall the app.

Current status: OpenBlend Desktop 5.1.0 is built, installed and verified on
Windows (all workspaces plus Material Preview and Rendered, no crashes). The
browser app, CLI and Blender extension implement the free offline generation
path.

## Recommendation (zero budget)

With no money to spend, **do not use a paid image API**. There is no free
compute that "just runs on the person's PC" — internet generation runs on
someone else's GPUs and needs an account/token. The free-by-default approach is:

1. Blender renders **only sparse keyframes** (e.g. every 8th frame).
2. OpenBlend **generates the in-between frames** from those keyframes offline,
   using deterministic cross-fade interpolation.
3. Generated frames are loaded into Blender's Video Sequence Editor.

No key, no account, no network, no cost. The result is not as creative as a
large generative model, but it genuinely avoids rendering frame by frame and
it works today. An HTTP provider remains as a hook if you ever get an endpoint.

## Status

- [x] MCP server (stdlib Python, JSON-RPC over stdio)
- [x] Free offline providers: keyframe interpolation and procedural mock
- [x] Optional generic HTTP provider (no key required for the free ones)
- [x] Job bookkeeping, path containment, frame-count limits
- [x] Blender 5.1 extension (panel, operators, MCP bridge, consent preference)
- [x] 9 passing tests
- [x] Blender 5.1 headless end-to-end test: sparse local keyframes + generated
  in-betweens + VSE image strip
- [x] Windows desktop fork: Blender 5.1.0 rebuilt and rebranded at `C:\OpenBlend`
- [x] GUI smoke test: every workspace, Material Preview, Rendered, no crash
- [x] Desktop + Start Menu shortcuts, new `.blend` icon and file association
- [x] Public installer / wider release packaging
- [x] v1.1.0 portable Windows build published as a GitHub release asset
- [ ] Video encoding / temporal-coherence improvements

## OpenBlend Desktop (Windows)

Installed at `C:\OpenBlend` (portable, no admin install). Details:

- Built from Blender 5.1.0 source with VS2022, CMake and Ninja (full build; the
  Lite build did not include Material Preview, so the full build is required).
- Window title, topbar, splash, About dialog, taskbar identity, executable
  metadata, icons, theme and keymap/theme presets are OpenBlend-branded.
- Starts as a clean GUI app with no PowerShell/terminal window (the upstream
  `blender.exe` console subsystem is patched to GUI by the installer).
- First-run performance mode: EEVEE engine, raytracing off, volumetric off,
  fast GI off, shadows off, viewport TAA 1, final render TAA 4, 25% render
  resolution, no compositing, Solid startup shading. Stored in
  `openblend_performance_mode` (`lite` or `quality`); switchable live via
  Quick Setup > Performance > **Toggle Lite / Quality**.
- `.blend` files keep Blender 5.1.0 compatibility and now show the OpenBlend
  document icon. Double-clicking opens OpenBlend for the current user.
- Verified on Intel UHD 620: all 11 workspaces, WIREFRAME, SOLID, MATERIAL and
  RENDERED, with no crash; EEVEE Material Preview redraws benchmarked around
  12 FPS at TAA=4 and ~14 FPS at TAA=1 with the Lite mode (Solid/Wireframe use
  the much lighter Workbench engine).

See [BUILD_WINDOWS.md](BUILD_WINDOWS.md) for the source patches, build command,
install script and verification steps.

## What REA established about Blender 5.1

REA scanned the installed Blender 5.1 tree (7,316 entries). It identified
`blender.exe` / `blender-launcher.exe` as native candidates, inferred SDL and
MSVC runtime components, and explicitly reported runtime behaviour and unread
bytes as **unknown**. No Hopper/Ghidra/IDA/Kuna provider is installed, so no
binary decompilation was performed. The practical, licence-safe surface for the
companion extension is Blender's bundled Python API — which is what the
extension uses. Separately, OpenBlend Desktop was later built directly from
Blender's GPL-3.0 source; see [BUILD_WINDOWS.md](BUILD_WINDOWS.md).

Blender is **GPL-3.0-or-later**; OpenBlend Desktop keeps that licence. The
OpenBlend name, logo and theme are original; Blender's trademarks and logos are
not used to imply endorsement.

## Architecture

```
Any MCP client (Claude, Codex, OpenCode, custom agent)
        |
        v
  mcp_server/  ---- JSON-RPC / stdio ---->  blender_extension/bridge.py
        |                                        |
        v                                        v
  providers/                              Blender 5.1 add-on
    interpolate (free, offline)            (sparse keyframe render)
    mock        (free, offline)
    http        (optional, needs endpoint)
        |
        v
  local PNG frames <--------- VSE image strip --------+
```

### Providers

- `interpolate` — **recommended, free**. Reads `key_NNNNNN.png` files rendered
  by Blender and generates each missing frame with smoothstep cross-fade. Pure
  Python PNG decode/encode, no dependencies, no network.
- `mock` — free, fully offline deterministic PNG generator; useful for testing.
- `http` — POSTs `{"prompt","frame","width","height","seed"?}` to
  `OPENBLEND_API_URL`; reads `image_base64` / `image_data_url` / `image_url`.
  Key from `OPENBLEND_API_KEY` is never logged. PNG/JPEG only, 32 MiB limit.

## Run it as an app

### Desktop app (new)

Double-click the **OpenBlend** icon on your Desktop (or run
`launch_desktop.bat`). A real window opens — no browser, no console. Lite mode
is on by default: type a prompt, choose frames, click **Generate frames**, and
the generated frames appear as thumbnails in the gallery. Your icon is used as
the window and shortcut icon.

### Browser app

Double-click `launch_web.bat`. It starts a local server and opens
`http://127.0.0.1:8765` in your browser. Choose a provider, set a prompt and
frame range, click **Generate frames**, and the generated PNGs appear in the
gallery. Everything runs on your machine; nothing is uploaded.

**Lite mode** is on by default: it locks the app to 480p, the offline mock
provider, and disables the heavier controls, so low-end PCs can generate frames
without lag. Turn it off for higher resolutions or the interpolation provider.
True sparse-keyframe render mode is in the Blender extension.

To stop it, close the console window or press Ctrl+C. Port can be changed with
`OPENBLEND_WEB_PORT`.

### Command-line app

No Blender required for the mock generator:

```powershell
launch.bat                       # show help
launch.bat providers             # list free/remote providers
launch.bat generate --prompt "a cube" --frame 1 --out .\output
launch.bat sequence --prompt "a spinning cube" --start 1 --end 8 --out .\output
launch.bat serve                 # start the MCP server for any AI client
```

Equivalent without the batch file: `python openblend_cli.py <command> ...`.

## Quick start (developer)

```powershell
python -m unittest discover -s tests -v
python -m mcp_server
```

Example MCP messages (newline-delimited JSON):

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}
{"jsonrpc":"2.0","method":"notifications/initialized","params":{}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"generate_sequence","arguments":{"prompt":"a spinning logo","frame_start":1,"frame_end":24,"width":640,"height":360,"output_dir":"C:/.../openblend/output","provider":"mock"}}}
```

For the free interpolation provider, first render keyframes into the same
directory and pass `keyframe_dir`; the Blender extension does this for you.

### Connect any AI client (OpenCode, Claude Code, others)

The OpenBlend MCP server speaks standard MCP over stdio, so any MCP-capable
client can launch it. Copy one of the templates and replace the placeholder
paths with your own:

- **OpenCode** (global `~/.config/opencode/opencode.json`): see
  `examples/opencode_mcp.json`. Use `mcp.servers` (V2 shape), `type: "local"`,
  and `protocol: "legacy"` because this server predates the 2026-07-28 MCP
  revision. Tools appear as `tools.openblend.*`.
- **Claude Code** (global `~/.claude.json`): see `examples/mcp_config.json` and
  add it under `mcpServers`. A local model gateway (for example FreeLLMAPI at
  `http://127.0.0.1:31415`, configured through `~/.claude/settings.json` env)
  only proxies model calls — MCP servers are launched by the client itself, so
  the gateway needs no MCP support.

Generation tools accept a client-supplied `progressToken` in `tools/call`
params. While a job runs, OpenBlend emits MCP `notifications/progress`
messages (`queued` → per-frame `running` updates → `succeeded` / `failed`),
and writes the same events to the shared activity file
(`OPENBLEND_ACTIVITY_FILE`). OpenBlend Desktop polls that file, so Blender
shows an **OpenBlend AI Activity** panel in the 3D View sidebar (N panel) and
in Render properties — you can watch the AI working inside Blender in real
time, whichever client is driving it.

Tip: install the one-word connector from `examples/connect_command.md` into
`~/.config/opencode/commands/openblend.md` (OpenCode) or
`~/.claude/commands/openblend.md` (Claude Code), then type `/openblend` in any
new chat to connect and get a status line. The MCP server is configured
globally, so new chats already have the tools; the command is the single
signal to connect and verify.

## Blender extension install

1. Copy `blender_extension/` into a folder named `openblend` under your Blender
   config extensions directory, e.g.
   `%APPDATA%\Blender Foundation\Blender\5.1\extensions\user\openblend`.
2. In Blender: Edit > Preferences > Add-ons > OpenBlend:
   - **OpenBlend root** = this repository folder (contains `mcp_server/` and `providers/`).
   - **Python executable** = Python 3.10+ on PATH.
   - **Allow remote providers** = leave off unless you deliberately add an endpoint.
3. Render properties > OpenBlend Generation:
   - Provider: **Free: keyframe interpolation**
   - Keyframe interval: **8** (render every 8th frame locally)
   - Set prompt, frame range and resolution, then **Generate Frames**.

Output lands in `openblend_frames/` beside the render output path and is loaded
into the VSE as an image strip. The headless verification produced:
`key_000001.png`, `key_000003.png` (Blender renders) and
`frame_000001.png` … `frame_000004.png` (generated).

## Privacy, authority and limits

- Free providers never contact the network. Remote use requires an explicit
  add-on preference.
- Output paths are confined to `OPENBLEND_OUTPUT_ROOT` (default: current
  working directory). Existing frames are never silently overwritten.
- Sequence length bounded by `OPENBLEND_MAX_FRAMES` (default 3600); PNG decode
  limited to 4 million pixels.
- Cross-fade interpolation produces smooth transitions but does not invent new
  motion or detail; complex animation still needs more keyframes or a real
  generative model.
- Extension code includes fallbacks for renamed VSE collections (`strips` vs
  `sequences`).

## License

GPL-3.0-or-later. See `LICENSE`. Blender is a trademark of the Blender
Foundation; this project is not affiliated with or endorsed by it.
