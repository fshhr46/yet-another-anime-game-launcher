# Platform boundary

YAAGL (MIT) builds a Solid/Vite UI per channel. Global Genshin uses hk4eos.
Neutralino bridges file and process calls, with aria2 and Sophon for content.
src/utils/neu.ts and src/wine/wine.ts invoke AppleScript. The hk4e
program-launch-game.ts also imports patch operations. Reusing that execution
path would bring those assumptions into Linux.

AAGL main (Cargo.toml and src/main.rs) uses GTK/Relm4 and anime-launcher-sdk
for configuration, launcher states and sessions. It is GPL-3.0-or-later.
This independent MIT implementation incorporates no AAGL code. Review
distribution obligations separately before bundling third-party runtimes.

The Linux entry point uses Tk and a Python backend. The backend boundary is
inventory, diagnostics, settings and process launch. A future Solid adapter
could expose these operations through a typed local sidecar. The macOS
build and channel definitions remain unchanged. HoYoPlay owns account access,
downloads, resume, file validation and updates. America is selected in-game.

Linux independently implements the read-only parts of the macOS Sophon
workflow. `linux/releases.py` reads the public HoYoPlay Global branch tags
only on request. It compares numeric versions, keeps preloads separate and
reports the publisher's incremental source list. It does not embed the
macOS Swift CLI, consume signed package URLs or infer unfinished transfers.
`linux/game.py` reads the active prefix's HoYoPlay relocation entry and
resolves the selected drive without recursively scanning mapped drives.

## Global launch lifecycle

linux/game.py handles command construction, process status and Wine shutdown.
linux/session.py implements reversible preparation and teardown for display
settings in the private prefix. It uses a per-prefix lock and records previous
values before applying changes. Wine registry operations are limited to the
Global client's four display values. DXVK receives a process-local FPS limit.
The macOS modules remain independent. The Linux launcher does not replace
game files, change the client identity or interfere with protection services.
