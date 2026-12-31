# YAAGL Linux development log

Entries are grouped by date, newest first. Within each date the latest result comes first.

## 2026-12-31

### 04:28 — Retest through the committed HoYoPlay entry point

Reopened the official client using `--hoyoplay` in the isolated profile.
The browser UI stayed visible without HYPHelper exceptions and retained the
selected Global installation. The three Wine registry values read back as
1920, 1080 and fullscreen 0 before launch. The DXVK log confirmed that the
UUID filter excluded the other GPU.

Clicking **Start Game** created a GenshinImpact process. It exited at 04:28:24
with the same missing driver dependency described below. HoYoPlay returned
to the foreground. The checksums of the game executable, both adjacent DLLs
and the protection driver still matched the installation manifest. The actual
game window and pre-credential login screen remain unverified.

### Official launch reached the game process, then stopped

HoYoPlay recognized the existing Global 7.3.0 installation and displayed
**Start Game**. The user selected the existing folder through **Game Settings →
Relocate Game**. Mapping the parent folder to a drive in the dedicated Wine
prefix made it reachable without copying 152 GiB. An earlier download into the
default directory was paused. Check the displayed path and version before
starting any download.

The official launch produced the same driver initialization error as direct
launch. Wine reported that HoYoKProtect.sys required WDFLDR.SYS, and the
game recorded error 4,1114,0. No login screen was observed. No game files or
protection mechanisms were patched. A successful launcher UI is a separate
checkpoint from a successful game launch.

### Recovering the HoYoPlay interface

The installed 1.20.1.392 shortcut points to HoYoPlay/launcher.exe. Searching
only for HoYoPlay.exe missed it. Restrict the generic launcher.exe match to a
HoYoPlay directory and wait for the Wine session after the bootstrapper exits.

HYPHelper crashed in the embedded Chromium renderer under Wine 11 and 11.23.
Changing DXVK alone did not fix it. In an isolated Wine 11.23 WoW64 prefix,
registering compatible fonts, exposing them through Fontconfig and selecting
en_US.UTF-8 together stopped the renderer crashes. Their individual effects
were not isolated. The window was still blank until we launched HoYoPlay with
`--disable-gpu` while keeping DXVK available for the game. A floating window in
Sway prevented tiling from clipping the controls.

Use a distinct YAAGL_PROFILE per test environment. A display-setting check
that changed only WINEPREFIX selected the default YAAGL prefix and timed out.
Keeping settings, prefix and recovery data together avoids mixing runners.
The requested game display is 1920×1080 windowed. The actual game viewport
remains unverified.

### Graphics and desktop baseline

The NVIDIA compute driver was visible but Vulkan initially exposed only
llvmpipe. A private copy of matching NVIDIA userspace libraries and its ICD
exposed both RTX 4090s. A standalone DXVK 2.7.1 test created a D3D11 device
and confirmed UUID filtering. No system driver was changed. Chinese text in
the launcher required Xft-enabled Tk and a CJK font. The Linux backend and
desktop packaging are isolated from the macOS implementation.
