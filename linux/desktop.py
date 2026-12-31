"""Find Wine applications in one YAAGL profile and activate existing X11 windows."""
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ActiveApps:
    hub: int | None = None
    game: int | None = None


def active_apps(prefix, proc=Path("/proc")):
    """Linux comm names can be truncated to 15 bytes. Never log process environments."""
    hub = game = None
    expected = b"WINEPREFIX=" + os.fsencode(prefix)
    for directory in proc.iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            name = (directory / "comm").read_bytes().strip().lower()
            if name not in (b"hyp.exe", b"hoyoplay.exe", b"genshinimpact.e", b"genshinimpact.exe"):
                continue
            if directory.stat().st_uid != os.getuid():
                continue
            if expected not in (directory / "environ").read_bytes().split(b"\0"):
                continue
        except OSError:
            continue
        if name.startswith(b"genshinimpact"):
            game = int(directory.name)
        elif name == b"hyp.exe" or hub is None:
            hub = int(directory.name)
    return ActiveApps(hub, game)


def show_hub(pid):
    """Return a display status without launching another copy or sending mouse input."""
    if not os.getenv("DISPLAY"):
        return "unavailable"
    try:
        windows = subprocess.check_output(["wmctrl", "-lp"], text=True, errors="replace",
                                          stderr=subprocess.DEVNULL, timeout=2)
        for line in windows.splitlines():
            fields = line.split(None, 4)
            if (len(fields) == 5 and fields[2] == str(pid)
                    and fields[4].strip().lower() == "hoyoplay"
                    and re.fullmatch(r"0x[0-9a-fA-F]+", fields[0])):
                subprocess.run(["wmctrl", "-ia", fields[0]], timeout=2, check=True,
                               stderr=subprocess.DEVNULL)
                return "requested"
        return "hidden"
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
