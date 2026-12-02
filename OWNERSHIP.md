# Ownership and naming

## What is ours

The original code in this repository - the MCP server, providers, PNG codec,
Blender extension, tests and documentation - was written for OpenBlend. Each
source file carries:

```
# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
```

You own your contributions to it. There is no Blender source code in this
repository; we inspected the installed Blender 5.1 build with REA but did not
copy or decompile its code.

OpenBlend Desktop (the app installed at `C:\OpenBlend`) is built separately
from Blender 5.1.0's GPL-3.0-or-later source with branding and performance
patches. Those patched sources are not stored in this repository; see
[BUILD_WINDOWS.md](BUILD_WINDOWS.md) for the build recipe and the list of
changes. If you distribute the built app, ship the corresponding source and
this licence with it.

## Licence

GPL-3.0-or-later (see `LICENSE`). That means:

- You can use, modify and distribute it, including commercially.
- If you distribute a modified version, you must provide the source under the
  same licence.
- You cannot relicense Blender-derived code as proprietary. This project does
  not contain Blender-derived code, but the Blender extension plugs into
  Blender's Python API, so keep the GPL notice in that code.

## Name and trademark

Product name: **OpenBlend**. It was chosen because it had no GitHub repository
matches and no obvious product/trademark search hits at selection time. That
is **not** legal clearance. Before public release:

1. Search your country's trademark register for "OpenBlend".
2. Check domain and package-name availability.
3. Fill in your legal name/handle in the fields below.
4. Optionally register the trademark and a domain.

Do not use the Blender name, logo or "powered by Blender" styling in a way
that suggests endorsement. A plain statement such as "extension for Blender"
is accurate and safe.

## Your details (fill these in)

- Owner / GitHub handle: `josephgbengafakunle-collab`
- Contact email: `_add your email if you want one public_`
- Repository URL: `https://github.com/josephgbengafakunle-collab/openblend`
- Domain: `_openblend.example_`

Replace the maintainer field in `blender_extension/blender_manifest.toml` and
the copyright lines in source files if you want them to name you personally.

## Who can make it "official"

- **You** own the code and can publish it under your name.
- I can do the technical work: naming application, files, notices, repository
  setup, packaging and release scripts.
- A **trademark lawyer** (or your country's IP office) is the only one who can
  give you a legal clearance opinion.
