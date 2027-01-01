# YAAGL Linux development log

Entries are grouped by date, newest first. Within each date the latest result comes first.

## 2026-12-31

### 17:43 — Retest Global before and after HoYoPlay verification

Community reports of [a successful start](https://discord.com/channels/910869215857217596/929167558760861706/1582564123286438053)
and [a later recovery](https://discord.com/channels/910869215857217596/929167558760861706/1584557053907701904)
do not establish which change helped. Neither confirms how the authors
of #711 and #712 resolved their reports. Tested the older original
[DW-Proton 11.0-12](https://dawn.wine/dawn-winery/dwproton/releases/tag/dwproton-11.0-12)
as a version comparison. Its published SHA-512 matched. Used umu, Steam
Linux Runtime 4, a new prefix and a private copy-on-write game directory.
Reused the installed HoYoPlay application and its game catalog. Kept
game-specific scripts and the optional in-memory timeout modification off.

The standalone D3D11 check obtained feature level 11.0 on the RTX 4090.
HoYoPlay launched Global 7.3.0 at 17:37 but the game exited. Ran Repair
Now on Game Resources. The launcher scanned roughly 151 GB and returned
to Start Game. The overlay held only the new error log and a byte-identical
config.ini. Launching again produced the same driver failure at 17:42:12.

Direct 1920x1080 windowed starts with fsync and server-side synchronization
both exited with code 5. All four attempts produced a fresh 0xC0000355
and [4,643,0]. No account field appeared. A separate WinHTTP request from
the prefix returned HTTP 200 and Global branch metadata. This checks the
launcher API only. The original four file hashes matched after testing.
Closed the temporary launcher and left the regular session running.

### 17:39 — Recover existing Global installs after rebuilding a prefix

In a new DW-Proton 11.0-12 prefix, HoYoPlay recognized the Global game
on G: from its catalog. There was no GameInstallPath entry. YAAGL found
the launcher but returned zero games. Reproduced the failure with two
new regression tests before changing discovery.

If normal discovery returns no game, inspect only the root and the
standard game folder on mapped Wine drives D through Y. Require the
Global executable, manifest and configuration. Leave custom search roots
and registry precedence unchanged. No registry or catalog writes are
needed. Both extracted package GUIs discovered the real game and
HoYoPlay in separate temporary profiles. This fixes discovery only.

### 15:29 — Isolate the Steam runtime loader warning

The previous DW-Proton 11.0-20 run reported a missing i386 loader in
pressure-vessel. Extracted verified Ubuntu 22.04 i386 packages into a
private directory. A read-only library overlay in the test mount namespace
exposed them only to the test processes. The 32-bit Windows command
interpreter loaded successfully and the original loader warning disappeared.

The same direct 1080p windowed launch failed at 15:29:03. A second run
at 15:29:21 used the game directory as the working directory, matching
YAAGL's direct launch behavior. Both runs exited with code 5 and fresh
0xC0000355 and [4,643,0] errors. The optional Steam library drive warning
remained. Both runs loaded the client and both Wine framework modules.
These changes did not reach login and were not made defaults. The original
four hashes matched and the host loader path remained absent on exit.

### 15:26 — DW-Proton 11.0-17 version comparison

Verified Dawn Winery's published SHA-512 for the original
[11.0-17 release](https://dawn.wine/dawn-winery/dwproton/releases/tag/dwproton-11.0-17).
This version number also appears in AAGL's catalog, which distributes a
different build. The [11.0-17 Wine source](https://dawn.wine/dawn-winery/wine-dwproton/src/commit/a45ed99f3b9898eaec1303458bf40d082a6565b7/dlls)
and [11.0-20 Wine source](https://dawn.wine/dawn-winery/wine-dwproton/src/commit/635747b5530baa512d47221d31184854b619faa8/dlls)
use identical Git blobs for wdfldr_main.c and wdf01000.sys/main.c.
The [KMDF implementation](https://dawn.wine/dawn-winery/wine-dwproton/commit/df96638ae125656cb19cf1920553fc0a21077216)
is partial. This comparison cannot identify the exact failing driver operation.

Using a fresh overlay and prefix, the D3D11 device test passed. At 15:25:58
the official launch and at 15:26:16 the direct launch both produced
0xC0000355 and [4,643,0]. Direct launch exited with code 5. No account
fields appeared. Both DW-Proton versions were tested with game-specific
scripts disabled. The results do not identify why another user's launch
succeeded. After shutdown the original desktop launcher was still running.
The four previously tracked hashes and original game error log were unchanged.

### 15:23 — DW-Proton 11.0-20 and the official resource check

The [AAGL catalog](https://github.com/an-anime-team/components/blob/5b4b5d0a78608c73252e6213b3a6df6e1e057673/wine/wine-dwproton.json)
lists a third-party Wine build based on DW-Proton 11.0-17. The
[packaging source](https://github.com/NelloKudo/spritz-wine/tree/af4778bb196d98e7dde902b8a06bd143b0e7349b)
includes additional game-specific launch behavior. This test used original
Dawn Winery builds with game-specific scripts disabled. It does not reproduce
all AAGL presets. [Nadare](https://nadare.app/games/genshin-impact/) reports
playing past the title screen, but does not pin a matching environment for
that result. [AAGL #712](https://github.com/an-anime-team/an-anime-game-launcher/issues/712)
also reports a failed launch with DW-Proton.

A [report in DW-Proton #111](https://dawn.wine/dawn-winery/dwproton/issues/111#issuecomment-2178)
suggested using the official launcher's repair function. The issue concerns
the Chinese client. Tested the Global installation with HoYoPlay's Game
Resources check under GE-Proton. A private mount namespace exposed a
read-only lower directory and a disposable writable overlay to the test
launcher. Checked the live process's mount before starting. HoYoPlay
reported complete resources and no repairs needed. Only a byte-identical
config.ini existed in the overlay before launch. At 15:22:55 Start Game
still produced 0xC0000355 and [4,643,0].

Verified the published SHA-512 for [DW-Proton 11.0-20](https://dawn.wine/dawn-winery/dwproton/releases/tag/dwproton-11.0-20).
Used a separate prefix, private overlay, umu 1.4.4 and Steam Linux Runtime 4.
The D3D11 test reached feature level 11.0 on an RTX 4090. HoYoPlay launched
the installed game at 15:23:24. Direct launch requested 1920×1080 windowed
at 15:23:42. Both logs show that Wine loaded WDFLDR.SYS and wdf01000.sys
before HoYoProtect failed with 0xC0000355. Both produced fresh [4,643,0]
status files in the overlay. Direct launch exited with code 5. Neither
path reached login. Loading the framework files alone is insufficient.

### 15:09 — Full GE-Proton runtime comparison

The [GE-Proton instructions](https://github.com/GloriousEggroll/proton-ge-custom#how-to-run-non-steam-games)
recommend [umu](https://github.com/Open-Wine-Components/umu-launcher) for
non-Steam use. Verified the published SHA-256 for the umu 1.4.4 zipapp.
It downloaded and verified Steam Linux Runtime 4 build 4.0.20261209.273066
and created a new prefix using GE-Proton11-20. Used a private home, an
isolated 1920×1080 X display and the generic non-Steam entry point with
game-specific scripts disabled. Kept the regular desktop profile running.

The standalone D3D11 test reached feature level 11.0 on an RTX 4090 with
the runner's DXVK 3.2.1 build. The runtime warned about the host's missing
i386 loader and an optional NVIDIA updater file. The 64-bit test succeeded.
At 15:08:06 direct Global launch exited with code 5. HoYoPlay recognized
the existing installation using the earlier private test catalog. At
15:08:41 Start Game reproduced the same 0xC0000355 and [4,643,0] failure.
The game process exited while the launcher was showing Activating. Neither
path displayed an account field. Closed the isolated helper session and
confirmed the four previously tracked hashes were unchanged.

This comparison rules out the partial Wine invocation as a sufficient
explanation for the observed failure. No changes to the default runner,
network configuration, graphics drivers or game files were requested by
the test. The separate [UMU-Proton 11.0-2e Wine source](https://github.com/ValveSoftware/wine/tree/e60892cc2398b0a83c332a2078c7b85e47bdb42b)
has no WDFLDR module in its tree. That build was not executed.

### 15:05 — Correlate the current game error without deleting previous logs

The [AAGL SDK](https://github.com/an-anime-team/anime-launcher-sdk/blob/8c94f9048049aab1a98b84d340fb664c0dc1d750/src/games/genshin/game.rs#L513-L519)
checks for a recreated driver log following a brief run. YAAGL preserves the
file. Direct launch checks for a fresh numeric status on failure. The GUI
starts a short polling window only after Wine reports a new failure in the
selected profile. This handles the delay between Wine and the game writing
their logs without treating an old status as a new launch.

The previous 15:03:30 status was ignored on GUI startup. At 15:04:58 a
direct launch in the fresh win64 profile produced 0xC0000355 and [4,643,0].
The Chinese GUI and backend both reported the new pair. The client stopped
before login. The four binary hashes still matched. The official branch
query continued to report 7.3.0 with no preload. The latest published GE
build and Wine 12 release candidate checked were already in the test matrix.

### 15:03 — AAGL issue history and a fresh win64 launch

The authors closed [#711](https://github.com/an-anime-team/an-anime-game-launcher/issues/711)
and [#712](https://github.com/an-anime-team/an-anime-game-launcher/issues/712)
themselves, 43 seconds and 4 minutes 23 seconds after opening respectively.
Neither timeline links a fixing commit. The [only follow-up on #711](https://github.com/an-anime-team/an-anime-game-launcher/issues/711#issuecomment-7868146613)
came after closure and suggested a network cause. There are no comments
on #712. The linked [#694](https://github.com/an-anime-team/an-anime-game-launcher/issues/694)
describes a router restart on CN 7.1.0. [AAGL 3.19.9](https://github.com/an-anime-team/an-anime-game-launcher/releases/tag/3.19.9)
and the [SDK comparison](https://github.com/an-anime-team/anime-launcher-sdk/compare/1.36.11...1.36.13)
show no corresponding Global driver fix.

Ordinary TLS handshakes succeeded from the host and container. An independent
HTTP/3 handshake to the Global dispatch host timed out in both environments
while the HTTP/3 control succeeded. These checks did not send application
requests to dispatch, intercept game traffic or establish a causal link.
WinHTTP successfully read public Global branch metadata in Wine.

Tested the [SDK's win64 setting](https://github.com/an-anime-team/anime-launcher-sdk/blob/8c94f9048049aab1a98b84d340fb664c0dc1d750/src/games/genshin/game.rs)
with an isolated GE-Proton11-20 Wine prefix. Extracted i386 dependencies
from verified Ubuntu indices for this container only. The DXVK device
test passed, yet HoYoPlay exited with c0000135. Wineboot had omitted
three VKD3D imports required by WineD3D via the launcher's D3D9 dependency.
Linking the matching bundled libraries for the session fixed startup.

The clean launcher still showed Get Game despite the registered location.
Reusing the previous test launcher's game catalog for this same mapped
installation restored Start Game. No second game download was started.
At 15:03:30 the official launch produced 0xC0000355 and [4,643,0] and
returned to Start Game without a login screen. The game log changed
slightly after Wine reported the failure. On exit the temporary links
were gone. The same four game binary hashes matched again.

### 14:48 — Wait for registry persistence before discarding display recovery data

The GE test removed the recovery file, but the private prefix still showed
1080p on disk. Reproduced with a controlled transition from 1920×1080
windowed to 1472×832 fullscreen. After restoration, a live registry query
returned the original values. After container exit, user.reg still held the
temporary ones. The container stopped when the Python process exited, before
the final wineserver had written the registry.

YAAGL now waits up to 15 seconds for the runner's sibling wineserver after
restoring values. A failed wait preserves the journal for the next launch.
The same test restored the original values on disk. A second test started
without any display values, applied 1920×1080 windowed and confirmed that
all three values were absent after shutdown. These checks used the isolated
test prefix and did not start the game.

### 14:46 — Official launcher on GE-Proton's Wine and a second driver failure

Verified the SHA-512 of [GE-Proton11-20](https://github.com/GloriousEggroll/proton-ge-custom/releases/tag/GE-Proton11-20).
The bundled Wine needed a newer glibc than the Ubuntu 22.04 host provides.
Used an isolated non-root Ubuntu 24.04 container with one RTX 4090, a private
WoW64 prefix and the existing Global installation. Ran the bundled Wine
directly, without Steam or a game-specific compatibility script. DXVK 2.7.1
created a D3D11 device. The official branch query passed with certificate
verification enabled. Direct launch failed twice, including after correcting
the container's CA paths.

HoYoPlay initially showed a blank window with an HYPHelper stack overflow.
Switching graphics backends did not help. The prefix had registered fonts
with absent files. Supplying missing runner fonts in both Fontconfig and
the Windows Fonts directory restored the interface. Exposing them through
Fontconfig alone reproduced the failure. Temporary links in Windows Fonts
with the original Fontconfig setup restored the interface again. YAAGL now
creates these links only for the official launcher on Proton-style runners.
The test did not isolate a single required font.

At 14:45:13 **Start Game** reproduced the direct launch result with the new
code. Wine found WDFLDR.SYS but logged a HoYoProtect load failure with
0xC0000355. The game recorded [4,643,0]. The live monitor reported the
status while the official window still showed an activation in progress.
The same codes appear in AAGL reports [#711](https://github.com/an-anime-team/an-anime-game-launcher/issues/711)
and [#712](https://github.com/an-anime-team/an-anime-game-launcher/issues/712).
The matching codes do not establish a network cause. No game login fields
appeared. No credentials were entered. No protection settings were changed.

The test session removed all ten temporary links and its display recovery
file. SHA-256 checks of GenshinImpact.exe, HoYoKProtect.sys, mhypbase.dll
and rtlbase.dll matched the pre-test values. The normal desktop still uses
Wine 11.23. Reloaded only the YAAGL UI and verified that HoYoPlay kept its
PID and the settings file remained identical.

The UI now detects running applications in the same prefix, offers to
show HoYoPlay, and reports new driver failures separately from historical
ones. The verification UI measures read throughput and estimates time left.

### 14:29 — Cancellable file verification in the desktop launcher

Added read-only verification with byte progress, item counts and cancellation
between 1 MiB reads. Errors direct the user to HoYoPlay for repair. Closing
the window also requests cancellation. Only the worker reads the game files.

A test window discovered the relocated installation with empty game and
launcher fields. The GUI read all 8,733 entries and stopped after about
500 MiB to exercise cancellation. This was a partial run. The earlier full
MD5 comparison is recorded separately below. Reloaded only the YAAGL UI in
the remote desktop. Existing settings were preserved and the official launcher
kept its process. The live Chinese interface reported matching 7.3.0 versions.

### 14:26 — Global version checks and relocated game discovery

Reviewed the macOS Sophon action selection and its pinned Swift dependency.
Implemented read-only branch comparison in Python using HoYoPlay's public
Global metadata. The GUI and CLI distinguish live versions, preloads and
incremental source versions. HoYoPlay owns download, resume and repair.

Reading the Global registration in the active prefix found the mapped game
directory without scanning the whole drive. The incomplete download in
the default directory was not selected. The official live version matched
the installed 7.3.0 client. This check does not resolve the protection
driver failure or certify that the game can launch.

### 13:18 — Launch through official HoYoPlay on Wine 12.0-rc3

YAAGL now passes the profile's optional WoW64 selection directly to Wine.
The existing win64 default remains available for older runners. The Wine-GE
installer now uses the same runners directory as profile discovery.

The **Install / Update** action and `--hoyoplay` previously skipped temporary
display settings. They now share the game's session handling. Tested the
official launcher in a separate X display with a private Wine 12.0-rc3 prefix,
the installed HoYoPlay files and the existing Global 7.3.0 game directory.
Both Windows command interpreters and the DXVK D3D11 device test ran without
the previous wrapper. The official UI showed **Start Game**. The registry
contained 1920, 1080 and fullscreen 0. At 13:18:43 the game reported
4,1114,0. Wine logged missing WDFLDR.SYS for HoYoKProtect.sys and c0000142.
No game window or login screen appeared. After exiting the test launcher
and waiting for Wine to stop, all three temporary values were gone.
The original HoYoPlay session stayed open.

Also reproduced a DEB build failure under umask 077. Set predictable build
permissions inside the private staging directory. Both packages now build
under this restrictive caller setting.

### 12:57 — macOS follow-up and isolated Wine 12.0-rc3 test

The [follow-up on #786](https://github.com/yaagl/yet-another-anime-game-launcher/issues/786#issuecomment-7095962136)
confirmed D3D11 initialization on macOS with the CN 7.2 client. The author
of [#805](https://github.com/yaagl/yet-another-anime-game-launcher/issues/805)
reached login on CN 7.3.0 using Wine 12.0-rc3 ARM64, DXMT and a new prefix.
Neither report establishes that the Windows protection driver loaded.

Verified WineHQ's signed Jammy index and package checksums. Extracted the
12.0-rc3 packages into a private directory and selected WoW64 for a fresh
prefix. An independent D3D11 test succeeded on an RTX 4090 with DXVK 2.7.1.
The unmodified Global 7.3.0 executable exited with code 5 at 1920x1080
windowed settings before displaying login. The existing HoYoPlay profile
remained open. No platform or game account was used.

The first run wrote 4,1114,0 in the game log but omitted the service errors
from wine.log. Registry commands can start Wine services with diagnostics
suppressed. Following the macOS launch order, YAAGL now waits up to 15
seconds after setting display values for those services to finish. It warns
and continues if the prefix stays busy. The 12:57:09 retest recorded both
the missing WDFLDR.SYS and c0000142, and reported the specific driver error.
This changes diagnostic coverage only. The game still failed to launch.

### 12:32 — Community reports and full local package verification

The public [Dawn Winery issue #111](https://dawn.wine/dawn-winery/dwproton/issues/111)
mentions a successful launch after repair in a discussion of the Chinese
client. The Discord invite exposed no searchable messages in this session.
The closest match was [WineHQ report 60757](https://list.winehq.org/hyperkitty/list/wine-bugs%40list.winehq.org/thread/NBMR6JJI6K3DVOYDRIGX6DK5TRUEOHDZ/).
It reports the same missing WDFLDR.SYS, c0000142 and 4,1114,0 on 7.2.
[Nadare's Global report](https://nadare.app/games/genshin-impact/) uses
DW-Proton. It does not establish a fix for this Wine 11.23 failure.

Before considering another download, a low-priority read-only pass compared
all 162,748,987,393 listed bytes against local MD5 values. All 2,870 base,
5,683 Beyond and 180 English audio entries matched. No evidence of file
corruption was found in that scope. The local manifests do not establish
publisher authenticity. No repair, runtime change or login attempt followed.

Added `--verify GAME_DIRECTORY` to repeat the check without opening a window.
Code 0 means all listed files matched, 1 reports discrepancies and 2 indicates
an incomplete check. HoYoPlay remains responsible for repair.

### 12:20 — AAGL review and live HoYoPlay launch diagnostics

Reviewed [AAGL 3.19.9](https://github.com/an-anime-team/an-anime-game-launcher/blob/c8f6496e15680909bacef22a039d2bd389021f51/src/ui/main/launch.rs)
and its [pinned launch SDK 1.36.13](https://github.com/an-anime-team/anime-launcher-sdk/blob/8c94f9048049aab1a98b84d340fb664c0dc1d750/src/games/genshin/game.rs).
The SDK starts a Wine runner, waits for the process and checks whether a
driver log was generated after a short run. Its timeout suggestion is a
heuristic. It does not establish that a timeout caused a given failure.

The [component index](https://github.com/an-anime-team/components/blob/5b4b5d0a78608c73252e6213b3a6df6e1e057673/components.json)
lists multiple Wine builds. One of these has a partial WDF implementation.
The 7.3.0 reports [#711](https://github.com/an-anime-team/an-anime-game-launcher/issues/711)
and [#712](https://github.com/an-anime-team/an-anime-game-launcher/issues/712)
describe driver initialization failures with a different error code.
Neither demonstrates a working driver on our setup. No third-party patches
or game-specific environment emulation were applied.

YAAGL now reads new Wine log entries in the active profile while HoYoPlay
remains open. It preserves the game's existing log. The real Global 7.3.0
process started, reported error 4,1114,0 at 12:20:44 and exited. The monitor
detected the missing WDFLDR.SYS dependency at 12:20:45. No game login page
appeared. This confirms the local failure mode, not the cause of other users'
failures.

### 04:36 — Local file check after the official launch retry

The 04:35:48 attempt ended with the same driver initialization error. The
official Global branch and installed client both report 7.3.0. A read-only
check found all 8,733 listed entries at their expected sizes across the
base, Beyond and English audio manifests. This was a size check, not a
full content hash verification. The installed HoYoKProtect.sys and its Wine
prefix copy matched by SHA-256. None of these manifests lists WDFLDR.SYS.

The active Wine prefix lacks the required framework component. Repeating
the download would not supply it from these manifests. The publisher's
[PC requirements](https://support.hoyoverse.com/hc/en-us/articles/52089402685593-What-are-the-system-requirements-to-play-Genshin-Impact)
list 64-bit Windows. Resume the Linux test when the publisher or compatibility
layer provides a supported path for this dependency.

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
