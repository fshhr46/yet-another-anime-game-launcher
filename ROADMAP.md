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
Physical controller input and a real desktop session remain untested.

AppImage and DEB built locally. Both extracted entry points ran diagnostics.
GitHub Actions workflow added. Desktop menu integration after DEB installation
is pending. The AppImage currently depends on host Python and Tk.
The backend also launched Wine-GE's whoami.exe through its installer action
inside a temporary prefix. This validates process execution only.
