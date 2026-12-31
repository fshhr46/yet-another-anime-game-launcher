# YAAGL Linux preview

On an Ubuntu 22.04 x86-64 desktop run `python3 linux/yaagl.py` or
`python3 linux/yaagl.py --diagnose`. Requires Python 3.10+ with Tk,
a desktop font covering the selected language and xdg-utils.
Use a normal user account. Wine is not a security sandbox.

1. Choose a trusted system Wine executable or install the pinned Wine-GE
   release (curl, xz, tar and SHA-512 verification). Traditional Wine builds
   need i386 libraries too. The prefix is under
   `$XDG_DATA_HOME/yaagl/prefix` (default `~/.local/share/yaagl/prefix`).
2. Check Diagnostics. Use vulkan-tools and an NVIDIA Vulkan ICD matching the
   driver. Leave ICD blank for loader defaults. Rescan after changes.
   Install DXVK with winetricks before enabling it. Choose an optional Vulkan
   UUID for DXVK versions supporting DXVK_FILTER_DEVICE_UUID. Empty selects
   the default adapter. This does not reserve a GPU or isolate workloads.
3. Use Official site to obtain the Windows HoYoPlay installer from HoYoverse.
   Run installer opens a local EXE picker. After setup, scan or browse for
   HoYoPlay.exe. Install / Update opens the official client. Use its download,
   resume, locate and repair controls. Scan checks the prefix, ~/Games and
   ~/.wine/drive_c up to seven directories deep. Browse for GenshinImpact.exe
   elsewhere. The local version comes from adjacent config.ini.
4. Select America in-game. Wine support and account safety are unverified.
   Stop if the game or anti-cheat refuses to run. No bypass is provided.
   Pair DualSense through Linux first. Diagnostics lists detected controllers.
5. Logs opens the local data folder. Inspect launcher.log, wine.log (last
   process) and DXVK logs locally. Redact private data before sharing.
   No telemetry or automatic crash uploads are implemented.

Run tests with `xvfb-run -a python3 -m unittest discover -s linux`.
Build both artifacts with `bash linux/package.sh`. The script checks hashes
of downloaded tools. If continuous releases change, review new artifacts
before updating pins or supplying trusted APPIMAGETOOL and APPIMAGE_RUNTIME
paths. The DEB registers a desktop entry. The thin AppImage uses host
Python/Tk and external Wine. Without FUSE use
`linux/out/YAAGL-x86_64.AppImage --appimage-extract-and-run`.
