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
