# Linux milestones
1. Architecture reviewed. Separate Linux entry point chosen.
2. Runtime discovery, Wine-GE, prefix isolation and GPU diagnostics.
3. Official installation, updates and existing game discovery.
4. English and Chinese UI, display, controller and local crash reports.
5. Desktop and packages, CI and hardware acceptance.

Acceptance requires observing the official installer, update, integrity check,
resume, login, America selection, gameplay and DualSense input on hardware.
A successful process start alone cannot establish these results.

Runtime checks on furnance found two RTX 4090s via NVML, but only llvmpipe
via Vulkan. Wine-GE 8-26 ran cmd /c ver in a disposable Xvfb prefix.
The 32-bit loader is missing. Dual GPU selection is fixture-tested only.

Game discovery, version parsing, official process arguments and display
options pass offline tests with temporary files. No account or game used.

The bilingual Tk window and language change passed under Xvfb (8 tests
total). Local logs capture launcher exceptions and child exit failures.
Controller detection relies on Linux input permissions and Wine passthrough.
Physical controller input remains untested.

AppImage and DEB built locally. Both extracted entry points ran diagnostics.
GitHub Actions workflow added. Desktop menu integration after DEB installation
is pending. The AppImage currently depends on host Python and Tk.
The backend also launched Wine-GE's whoami.exe through its installer action
inside a temporary prefix. This validates process execution only.

Chinese rendering was confirmed in a live remote XWayland session using
Xft-enabled Tk 8.6 and WenQuanYi Zen Hei. Both the default and overridden
Tk paths passed the eight tests under Xvfb. Rebuilt AppImage and extracted
DEB diagnostics passed with the override. Fonts remain external dependencies.

Next, verify the matching NVIDIA userspace graphics libraries and Vulkan ICD
in isolation, then test DXVK and the official installer before attempting login.

## Global 7.3.0 launch attempt

An isolated NVIDIA userspace library matching driver 580.173.02 exposed
both RTX 4090s to Vulkan 1.4.312. Wine 11 WoW64 with DXVK 2.7.1 successfully
created a D3D11 device in a standalone test. DXVK skipped the other device
using the configured UUID filter.

YAAGL started the existing unmodified Global executable, which exited with
code 5 before showing the game. Wine reported a missing WDFLDR.SYS dependency
for HoYoKProtect.sys. Game startup is blocked on protection driver support.
No login or gameplay was attempted. Do not replace or disable protection.

The Linux session lifecycle now applies resolution, fullscreen mode and HDR
in the private Wine registry, limits DXVK FPS on request and waits for the
runner's wineserver when available. A real Wine 11 test verified all four
values during a simulated interruption and confirmed their restoration.
The official HoYoPlay installer window opened through the backend and was
closed without accepting terms or changing the game. The protection driver
failure remains unresolved. No HDR display output or gameplay was verified.


## Official launcher retest

HoYoPlay 1.20.1.392 opened with software browser rendering in an isolated
Wine 11.23 profile. It retained the relocated 7.3.0 Global installation.
The official Start Game action reproduced the missing driver dependency.
The game did not reach its login screen. See [devlog.md](devlog.md) for
the dated evidence. The 17-test suite passed under Xvfb.

The follow-up on the installed client confirmed all 8,733 manifest entries
were present at their expected sizes and the game's protection driver matched
its prefix copy by SHA-256. These checks were performed on disk. Automated
tests cover launcher behavior only. The login screen remains blocked by the
missing Windows driver framework dependency.

## AAGL comparison and launch monitoring

A real HoYoPlay launch reproduced the driver failure on Wine 11.23. YAAGL
detected the new error while the official launcher stayed open. Login remains
unverified. The Xvfb suite passed 20 tests, including simulated split writes,
rotation, truncation, old logs and bilingual error display during a session.

## Read-only package verification

On hardware, a separate full MD5 pass matched all 8,733 Global 7.3.0
manifest entries. The new launcher's manifest reader independently parsed
the same entries and confirmed their sizes. The login screen remains blocked.

Under Xvfb, 22 tests passed. Extracted AppImage and DEB entry points returned
the expected exit codes for matching, corrupted and absent test installations
without a display. These fixtures do not test HoYoPlay repair or game startup.

## Wine 12.0-rc3 comparison

Real checks used a fresh Linux x86-64 WoW64 prefix and the existing Global
7.3.0 client. A standalone DXVK device test passed. The game exited before
login with the same driver errors as Wine 11.23. The bounded wait after
display setup restored the missing service diagnostics in the actual log.

The Xvfb suite passed 23 tests including a simulated busy prefix and display
rollback. Diagnostics ran from both extracted Linux packages.

## Official WoW64 session

On hardware, WineHQ 12.0-rc3 ran both Windows command interpreters and the
DXVK smoke test without a wrapper. HoYoPlay recognized Global 7.3.0 on an
isolated X display. The Start Game action again failed before login. Temporary
1080p windowed registry values were verified during the session and restored
on exit. The actual game window size remains unverified.

The Xvfb suite passed 25 tests, including WoW64 persistence and HoYoPlay
display setup and recovery. A cached archive stood in for a network download
when checking Wine-GE installation and discovery in a custom profile.
AppImage and DEB built under umask 077. Both extracted launchers handled
matching, corrupted and missing installation fixtures as expected.

## Global branch metadata and relocated installations

The active Wine profile returned the existing Global game from its mapped
drive and one official launcher. The real public branch API and installed
client both reported 7.3.0 with no preload. The CLI reported a version match.

Thirty tests passed under Xvfb. Simulations covered malformed metadata,
different regions, numeric ordering, incremental updates, preloads, network
failure, mapped drives and bilingual display. No update or login was attempted.

## Interactive integrity check

Real checks covered the live Global query in both extracted packages, a
Chinese remote desktop version check, and a partial scan of the existing
installation cancelled after about 500 MiB. HoYoPlay stayed open separately.

All 32 tests passed under Xvfb. Fixtures covered progress accounting,
cancellation, mismatches and read-only behavior. Both package entry points
passed the good, corrupt and absent file checks. Live update transfers,
game login and playable output remain unverified.

## Official launcher and driver status on GE-Proton11-20

Real checks used the Wine runtime from the verified GE archive in a private
Ubuntu 24.04 container on the Ubuntu 22.04 host. D3D11 and the official
Global version query passed. Temporary runner font links fixed the HoYoPlay
white window in that prefix. The interface recognized Global 7.3.0 and showed
Start Game. The driver still failed with 0xC0000355 and [4,643,0] on both
direct and official launch. The monitor captured the real status. The test
removed its temporary links and display recovery file. A follow-up below
checks whether the registry changes persisted after shutdown. Four game files
matched their pre-test hashes. Login and the game viewport remain blocked.

The remote desktop recognized the original Wine 11.23 HoYoPlay process.
The Chinese verification UI measured read speed and remaining time during
a partial scan cancelled after 1,600 MiB. No download or repair was started.

All 39 tests passed under Xvfb. Fixtures covered font link cleanup, existing
files, profile and window matching, split driver messages, notification
timing and rate estimates. Both extracted packages passed the good, corrupt
and missing installation checks. Full Steam/Proton integration was not tested.

## Display persistence at container exit

Real checks in the isolated GE prefix reproduced stale display values after
the process exited. After the fix, the on-disk registry retained the initial
1080p windowed values following a temporary 1472×832 fullscreen test. A
second run confirmed cleanup of previously absent values after a temporary
1080p session. These tests did not launch the game.

All 41 Xvfb tests passed, including simulated timeouts and recovery on retry.
Both rebuilt packages passed verification of matching, corrupt and missing
fixtures.

## Traditional win64 and Proton template dependencies

Real checks on a fresh win64 prefix covered the 32-bit command interpreter,
WinHTTP Global metadata, standalone DXVK and the official launcher. Missing
WineD3D imports prevented the initial HoYoPlay startup. Temporary VKD3D links
fixed it. Reusing the previous test profile's official game catalog restored
Start Game. The existing Global 7.3.0 client still exited with [4,643,0].
Independent HTTP/3 handshake timeouts do not establish a cause.

All 42 tests passed under Xvfb. Fixtures cover architecture-specific runner
libraries, external symlinks, existing files, excluded DLLs and cleanup.
The extracted DEB and AppImage passed all three verification fixtures.

## Current game error correlation

Real checks used the win64 test prefix with the relocated installation.
The GUI ignored the earlier game's status and reported the fresh [4,643,0]
alongside 0xC0000355 during direct startup. The login screen remains blocked.

Under Xvfb all 45 tests passed. Fixtures cover delayed writes, stale files,
incomplete or oversized records, symlinks, FIFOs and a failed child process
with no Wine diagnostic. Both rebuilt packages passed the verification fixtures.

## Stock GE-Proton via umu

Hardware checks outside the production profile used umu 1.4.4, Steam Linux
Runtime 4 and GE-Proton11-20. D3D11 device creation succeeded. Both direct
and official Global starts stopped before login with 0xC0000355 and
[4,643,0]. This was an isolated runtime comparison. YAAGL's selected
runner and the user's desktop profile remain unchanged.

The existing Xvfb suite covers the launcher and fixtures only. It does
not exercise umu, prove game compatibility or confirm a login page.

## Official repair check and original DW-Proton releases

Real checks used private copy-on-write views of Global 7.3.0. HoYoPlay's
Game Resources check reported that no repairs were required. GE-Proton
still failed after verification. Original DW-Proton 11.0-17 and 11.0-20
both created a D3D11 device on the RTX 4090 and ran HoYoPlay. Both loaded
the two Wine framework modules, then reported 0xC0000355 and [4,643,0]
on official and direct launch. Neither reached the game login screen.
No game-specific scripts or third-party AAGL repack were tested.

The Xvfb test suite covers launcher behavior using fixtures. The official
resource check and runtime comparisons above were separate hardware checks.

## DW-Proton host dependency comparison

Real checks removed the i386 loader warning inside a temporary Linux mount
namespace and exercised the 32-bit command interpreter. Starting Global
7.3.0 with those libraries, then also matching YAAGL's game working directory,
still resulted in exit 5 and [4,643,0]. The host configuration remained
unchanged. The fixture suite does not validate the publisher's driver.

## Global discovery without a Wine registry entry

On furnance, a new prefix had a mapped game drive and a working HoYoPlay
catalog but no registered path. YAAGL found zero games before the fix and
one Global 7.3.0 install afterwards. The extracted AppImage and DEB GUIs
both selected that install and the official launcher in disposable profiles.

All 47 tests passed under Xvfb. Fixtures cover mapped drive roots, the
default game folder, duplicate and invalid links, partial installs,
registry precedence, and explicit scan roots. Discovery does not verify login.

## Older DW-Proton and official verification comparison

Real checks on furnance used original DW-Proton 11.0-12, a new prefix and
the installed Global 7.3.0 client in an isolated overlay. D3D11 and the
WinHTTP branch check passed. HoYoPlay scanned about 151 GB without replacing
any game files. Both official starts and both direct starts (fsync and
server-side synchronization) failed with 0xC0000355 and [4,643,0].
The login page remains unverified. No experimental defaults were adopted.

The 47 Xvfb tests cover launcher behavior. They do not simulate a working
protection driver or count as a successful game launch.
