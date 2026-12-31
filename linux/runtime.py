"""Linux runtime inventory and child process policy."""
import os
import re
import shutil
import subprocess
from pathlib import Path

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "yaagl"
# Keep per-runner prefixes, registry backups, logs and settings together.
if os.environ.get("YAAGL_PROFILE"):
    DATA = Path(os.environ["YAAGL_PROFILE"]).expanduser()
    if not DATA.is_absolute():
        raise ValueError("YAAGL_PROFILE must be an absolute path")
PREFIX = DATA / "prefix"


def probe(*args):
    try:
        return subprocess.check_output(args, timeout=15, stderr=subprocess.DEVNULL,
                                       text=True, errors="replace").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def runners():
    paths = [shutil.which(name) for name in ("wine", "wine64")]
    for root in (DATA / "runners", HOME / ".local/share/lutris/runners/wine"):
        paths.extend(sorted(root.glob("*/bin/wine*")))
    candidates = list(dict.fromkeys(str(p) for p in paths if p and
                Path(p).name in ("wine", "wine64") and os.access(p, os.X_OK)))


    if not Path("/lib/ld-linux.so.2").exists():
        candidates.sort(key=lambda p: not p.endswith("wine64"))
    return candidates


def inventory(icd=""):
    smi = probe("nvidia-smi", "--query-gpu=index,name,driver_version,uuid",
                "--format=csv,noheader")
    vk = (probe("env", f"VK_DRIVER_FILES={icd}", f"VK_ICD_FILENAMES={icd}",
                "vulkaninfo") if icd else probe("vulkaninfo"))
    devices = {}
    lines = [smi or "NVIDIA driver unavailable"]
    for block in re.split(r"(?m)^\s*apiVersion\s*=\s*", vk)[1:]:
        name = re.search(r"deviceName\s*=\s*(.+)", block)
        uid = re.search(r"deviceUUID\s*=\s*([a-fA-F0-9-]+)", block)
        if not name:
            continue
        version = block.splitlines()[0]
        lines.append(f"Vulkan {version} · {name[1]}")
        if "NVIDIA" in name[1] and uid:
            key = uid[1].replace("-", "").lower()
            if re.fullmatch("[0-9a-f]{32}", key):
                api = re.search(r"(\d+)\.(\d+)", version)
                if api and tuple(map(int, api.groups())) < (1, 3):
                    lines.append("Vulkan below 1.3. Check DXVK version requirements.")
                devices[key] = name[1]
                lines.append(f"{name[1]} · {key}")
    if not devices:
        lines.append("No NVIDIA Vulkan UUID available. Check vulkan-tools and NVIDIA ICD.")
    if not Path("/lib/ld-linux.so.2").exists():
        lines.append("Missing i386 loader for traditional 32-bit Wine.")
    for tool in ("winetricks", "vulkaninfo"):
        if not shutil.which(tool):
            lines.append(f"Missing {tool}")
    lines.extend(runners() or ["No Wine runner detected"])
    for path in Path("/sys/class/input").glob("event*/device/name"):
        try:
            if re.search("Wireless Controller|DualSense", path.read_text()):
                lines.append(f"{path.read_text().strip()} · readable = "
                             f"{os.access('/dev/input/' + path.parents[1].name, os.R_OK)}")
        except OSError:
            pass
    return devices, "\n".join(lines)


def environment(wine, dxvk=False, gpu="", icd="", *, wow64=False):
    if not Path(wine).is_absolute() or not os.access(wine, os.X_OK):
        raise ValueError("Select an executable Wine runner")
    env = dict(os.environ, WINEPREFIX=str(PREFIX), WINEARCH="wow64" if wow64 else "win64", WINE=wine,
               PATH=str(Path(wine).parent) + os.pathsep + os.environ["PATH"])
    if icd:
        if not Path(icd).is_file():
            raise ValueError("Missing Vulkan ICD manifest")
        env.update(VK_DRIVER_FILES=icd, VK_ICD_FILENAMES=icd)
    if gpu and not dxvk:
        raise ValueError("GPU selection requires DXVK")
    if gpu:
        if not re.fullmatch("[a-fA-F0-9]{32}", gpu):
            raise ValueError("Invalid Vulkan UUID")
        env["DXVK_FILTER_DEVICE_UUID"] = gpu
    mode = "n" if dxvk else "b"
    env["WINEDLLOVERRIDES"] = f"dxgi,d3d11={mode}"
    env["DXVK_LOG_PATH"] = str(DATA)
    return env
