# YAAGL Linux preview

## Start on Ubuntu 22.04

Use the `linux-support` branch on x86-64. Run the following from the repository
root as your desktop user. Check your Ubuntu package sources before installing
missing dependencies. The commands below leave GPU drivers alone.

```sh
sudo apt install --no-install-recommends python3-tk fonts-wqy-zenhei xdg-utils curl xz-utils ca-certificates
./linux/launch.sh --diagnose
./linux/launch.sh
```

Diagnostics can run over SSH. The window needs an X11 or XWayland display.
For a remote desktop, launch from a terminal in the graphical session.
A desktop inside Docker has its own display and filesystem. A host checkout
and host GPU libraries are only usable there if explicitly made available.
Keep VNC private and use an authenticated tunnel for remote access.

## Language and fonts

Use **Language: 中文 (Chinese)** at the top right to switch languages.
The selection persists in `settings.json`. If Chinese appears as boxes or
literal Unicode escapes, check `fc-list :lang=zh`. The launcher prefers
Ubuntu Python with Tk when available. Some Conda Tk builds lack Xft font
rendering, even with a Chinese font installed.

For a user-local fallback with Python linked to Tk 8.6, extract a trusted
Ubuntu amd64 libtk8.6 package. Use a compatible package for your OS.
The following commands assume a Chinese font is already available.

```sh
root=$(mktemp -d)
(cd "$root" && apt download libtk8.6 && dpkg-deb -x libtk8.6*.deb .)
YAAGL_TK_ROOT="$root" ./linux/launch.sh
```

This override uses the current Python and lasts for one invocation.
The extracted directory must remain available while the launcher runs.

For HoYoPlay on a runner with a Proton-style `share/default_pfx`, YAAGL
temporarily links missing TTF and TTC fonts from the selected runner into
the existing private prefix's Windows Fonts directory. Existing names are
preserved. YAAGL removes its links when the session ends. No fonts are
downloaded or installed system-wide. A forced termination can leave links
behind. This fixed an embedded browser crash in one GE-Proton test prefix.

If Wineboot omitted VKD3D libraries needed by WineD3D, the same session
also links the runner's libvkd3d-1, libvkd3d-utils-1 and libvkd3d-shader-1
DLLs from the matching system32 and syswow64 template directories.
DXVK files are left alone. Selecting a trusted Wine runtime is essential.

## Configure and play

Wine is not a security sandbox. Only launch executables you trust.

1. Choose a trusted system Wine executable or install the pinned Wine-GE
   release (curl, xz, tar and SHA-512 verification). Traditional Wine builds
   need i386 libraries too. For a Wine build supporting the new WoW64 mode,
   **New WoW64** selects `WINEARCH=wow64` for that profile. This allowed
   WineHQ 12.0-rc3 to run both 32-bit and 64-bit Windows programs on a
   64-bit Ubuntu installation without the i386 loader. Leave this option
   off for the bundled installer’s Wine-GE 8-26. The prefix is under
   `$XDG_DATA_HOME/yaagl/prefix` (default `~/.local/share/yaagl/prefix`).
2. Check Diagnostics. Use vulkan-tools and an NVIDIA Vulkan ICD matching the
   driver. Leave ICD blank for loader defaults. Rescan after changes.
   Install DXVK with winetricks before enabling it. Choose an optional Vulkan
   UUID for DXVK versions supporting DXVK_FILTER_DEVICE_UUID. Empty selects
   the default adapter. This does not reserve a GPU or isolate workloads.
3. Use Official site to obtain the Windows HoYoPlay installer from HoYoverse.
   Run installer opens a local EXE picker. After setup, scan or browse for
   HoYoPlay/launcher.exe or HoYoPlay.exe. Install / Update opens the official client. Use its download,
   resume, locate and repair controls. Scan first reads the Global game location
   registered by HoYoPlay, including relocated folders on mapped Wine drives.
   It also checks the prefix, ~/Games and ~/.wine/drive_c up to seven directories
   deep. If those scans find no game, YAAGL checks the root of each mapped
   Wine drive from D through Y and its `Genshin Impact game` subfolder. This
   helps after rebuilding a prefix when HoYoPlay knows the location but
   Wine's registry has no path yet. The fallback requires GenshinImpact.exe,
   pkg_version and config.ini together. It never walks the whole mapped
   drive. Browse for GenshinImpact.exe elsewhere. The local version comes
   from adjacent config.ini.
4. Select America in-game. Wine support and account safety are unverified.
   Stop if the game or anti-cheat refuses to run. No bypass is provided.
   Pair DualSense through Linux first. Diagnostics lists detected controllers.
5. Logs opens the local data folder. Inspect launcher.log, wine.log (last
   process) and DXVK logs locally. Redact private data before sharing.
   No telemetry or automatic crash uploads are implemented.

## Troubleshooting and packages

If NVIDIA appears in `nvidia-smi` but Vulkan shows only `llvmpipe`, hardware
rendering has not been established. Check `vulkaninfo --summary` (or
`vulkaninfo` on older versions) before enabling DXVK. Avoid driver changes
on machines with active GPU jobs.

Run tests with `xvfb-run -a python3 -m unittest discover -s linux`.
Build both artifacts with `bash linux/package.sh`. The script checks hashes
of downloaded tools. If continuous releases change, review new artifacts
before updating pins or supplying trusted APPIMAGETOOL and APPIMAGE_RUNTIME
paths. The DEB registers a desktop entry. The thin AppImage uses host
Python/Tk and external Wine. Without FUSE use
`linux/out/YAAGL-x86_64.AppImage --appimage-extract-and-run`.

### Check updates

**Check updates** queries HoYoPlay's public Global branch on demand. It shows
the local and live versions, any upcoming preload, and whether the publisher
lists the local version for an incremental update. A version match alone
does not establish file integrity or game compatibility. Scanning and starting
the launcher work offline. For a JSON result without a display, use

```sh
./linux/launch.sh --check-updates "/path/to/Genshin Impact game"
```

The query sends no installation paths or account data. Use **Install / Update**
for actual transfers and resume in the official client.

### Read-only installation check

While the game and updater are idle, select the game and click **Verify files**.
The progress bar tracks the fraction of listed bytes processed. Average
MiB/s counts only bytes actually read. The remaining time estimate starts
after one second of scanning and excludes manifest loading. **Cancel check**
stops the scan without changing any files. The summary reports how many
entries differed. See the local launcher log for the affected relative paths.

For a command-line check without a display, pass the folder containing
`pkg_version` to the launcher.

```sh
./linux/launch.sh --verify "/path/to/Genshin Impact game"
```

YAAGL compares sizes and MD5 checksums against the local base manifest and
any present `*_pkg_version` manifests. It reads the entire listed installation,
which can take several minutes. It never downloads or repairs files. Exit 0
means the listed files match, 1 indicates discrepancies and 2 means the
check was incomplete. Use HoYoPlay for repair. This check cannot authenticate
the manifests, detect a missing optional manifest or verify Wine compatibility.

### Known launch limitation

Global 7.3.0 exited before login on Wine 11.23 and 12.0-rc3 with a missing
WDFLDR.SYS dependency of HoYoKProtect.sys. In a separate test using the Wine
build inside GE-Proton11-20, WDFLDR.SYS was present but HoYoProtect failed
with 0xC0000355. The game reported [4,643,0]. Stop if the driver fails.
A working Vulkan or DXVK setup does not resolve these driver failures.
Use a platform supported by the publisher. YAAGL does not implement a bypass.

### Display settings and recovery

Selecting a resolution temporarily sets the Global client's display dimensions
and fullscreen mode in the private Wine registry for **Play**, **Install / Update**
and `--hoyoplay`. The HoYoPlay window itself keeps its normal size. The optional HDR checkbox
requests HDR for this session. Hardware and desktop HDR support are still
required. The DXVK FPS limit applies to launched DXVK processes.

YAAGL locks its prefix while a launch is in progress. Close other applications
using this prefix to let Wine finish. Exit HoYoPlay fully instead of minimizing
it to the tray. When the Wine session ends, YAAGL restores previous
display values and removes settings that did not exist before launch.
When the runner includes a sibling wineserver, YAAGL waits up to 15 seconds
for it to exit after restoration. If the wait times out or the launcher is
interrupted, YAAGL retries restoration from display-backup.json before the
next launch. Keep that file with its prefix. The two most recent process
logs are wine.log and wine.previous.log.

### Reopen the official launcher

After installation, run `./linux/launch.sh --hoyoplay` in the same graphical
session. The launcher recognizes both `HoYoPlay/launcher.exe` and
`HoYoPlay.exe`. The embedded browser uses software rendering. Wine children
inherit the selected DXVK adapter and frame limit. If the game already exists,
use **Game Settings → Relocate Game** and select the folder containing
`GenshinImpact.exe`. Verify the version and **Start Game** button.

To keep a separate setup, set `YAAGL_PROFILE` to an absolute directory
containing `prefix/` and `settings.json`. Use that same profile for the GUI,
diagnostics and HoYoPlay. See the [development log](../devlog.md) for the
tested environment and the remaining game startup error.

The desktop UI detects HoYoPlay and game processes in the selected prefix.
**Show HoYoPlay** uses optional `wmctrl` to request focus for the matching
X11 window. If the window is hidden in Wine's tray, double-click its icon.
**Play** is disabled while either process is detected. A running process
does not confirm a game window or a login screen.

The UI shows the last driver error from the profile's wine.log inline.
New failures can also trigger a brief notice after the game exits while
HoYoPlay stays open. The UI only names WDFLDR.SYS when Wine explicitly
reports the missing dependency. No game logs are deleted.

Following a new Wine driver failure, the UI checks the selected game's
`driverError.log` for a fresh numeric code for up to three seconds. The
file may be written after Wine logs the error. Direct launch checks it on
failure even if the Wine log is silent. The reader ignores pre-existing
timestamps, symlinks, non-regular files and files larger than 4 KiB. A code
is diagnostic information. It cannot establish a network timeout. Avoid
starting two profiles against the same game directory at once, since the
game writes a single shared status file.
