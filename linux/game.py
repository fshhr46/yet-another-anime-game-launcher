"""HoYoPlay owns installation, updates and repair."""
import configparser
import logging
import os
import re
import subprocess
from pathlib import Path

from session import session, wait_for_wine
from runtime import DATA, HOME, PREFIX, environment

GAME = "GenshinImpact.exe"
HUB = "HoYoPlay.exe"


def is_hub(path):
    return path.name.lower() == HUB.lower() or (
        path.name.lower() == "launcher.exe" and path.parent.name.lower() == "hoyoplay"
    )


def discover(*roots):
    found = {GAME: [], HUB: []}
    for root in roots or (PREFIX / "drive_c", HOME / "Games", HOME / ".wine/drive_c"):
        for folder, dirs, files in os.walk(root):
            if len(Path(folder).relative_to(root).parts) >= 7:
                dirs.clear()
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "genshinimpact_data")]
            for name in files:
                if name.lower() == GAME.lower():
                    found[GAME].append(str(Path(folder) / name))
                elif name.lower() in (HUB.lower(), "launcher.exe"):
                    path = Path(folder) / name
                    if is_hub(path):
                        found[HUB].append(str(path))
    return found


def version(path):
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read(Path(path).with_name("config.ini"), encoding="utf-8-sig")
        return cfg.get("General", "game_version", fallback="?")
    except (ValueError, configparser.Error):
        return "?"


class ProtectionDriverError(RuntimeError):
    """Wine reported a missing dependency of the official protection driver."""


def driver_error(data):
    failure = None
    for line in data.lower().splitlines():
        if b"wdfldr.sys" in line and b"hoyokprotect.sys" in line and b"not found" in line:
            return "WDFLDR.SYS"
        if b"zwloaddriver" in line and b"hoyoprotect" in line and b"failed" in line:
            failure = "HoYoProtect"
    return failure


def protection_driver_failed(path):
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, os.fstat(stream.fileno()).st_size - 262144))
            return driver_error(stream.read()) == "WDFLDR.SYS"
    except OSError:
        return False


class LaunchMonitor:
    """Follow new Wine errors while the official launcher remains open."""

    def __init__(self, path):
        self.path = path
        self.identity = None
        self.offset = 0
        self.fragment = b""
        try:
            self.reset(path.stat(), skip=True)
        except OSError:
            pass

    def reset(self, info, skip=False):
        self.identity = (info.st_dev, info.st_ino)
        self.offset = info.st_size if skip else 0
        self.fragment = b""

    def poll(self):
        try:
            with self.path.open("rb") as stream:
                info = os.fstat(stream.fileno())
                if (info.st_dev, info.st_ino) != self.identity or info.st_size < self.offset:
                    self.reset(info)
                stream.seek(self.offset)
                block = stream.read(262144)
                self.offset = stream.tell()
        except OSError:
            return None
        if not block:
            return None
        lines, _, tail = (self.fragment + block).rpartition(b"\n")
        self.fragment = tail[-4096:]
        return driver_error(lines)


def launch(action, settings):
    wine = settings["wine"]
    play = action == "game"
    dxvk = action in ("game", "hub") and settings.get("dxvk", False)
    env = environment(wine, dxvk, settings.get("gpu", "") if dxvk else "",
                      settings.get("icd", ""))
    DATA.mkdir(parents=True, exist_ok=True)
    if action == "dxvk":
        env.pop("WINEDLLOVERRIDES")
        cmd = ["winetricks", "-q", "dxvk"]
        cwd = DATA
    else:
        exe = Path(settings[action])
        if not exe.is_absolute() or not exe.is_file() or exe.suffix.lower() != ".exe":
            raise ValueError("Select an existing Windows executable")
        if play and exe.name.lower() != GAME.lower():
            raise ValueError(f"Select {GAME}")
        if action == "hub" and not is_hub(exe):
            raise ValueError("Select HoYoPlay/launcher.exe or HoYoPlay.exe")
        cwd = exe.parent
        cmd = [wine, str(exe)]
        if dxvk and not all((PREFIX / path).is_file() for path in (
                ".yaagl-dxvk", "drive_c/windows/system32/d3d11.dll",
                "drive_c/windows/system32/dxgi.dll")):
            raise ValueError("Install DXVK first")
        if action == "hub":
            # Keep CEF software rendering separate from the game's DXVK selection.
            cmd.append("--disable-gpu")
        if play:
            size = settings.get("size")
            if size:
                if not re.fullmatch(r"\d{3,5}x\d{3,5}", size):
                    raise ValueError("Expected WIDTHxHEIGHT")
                w, h = size.split("x")
                cmd.extend(["-screen-width", w, "-screen-height", h])
            cmd.extend(["-screen-fullscreen", str(int(settings.get("fullscreen", True)))])
    if action in ("game", "hub"):
        fps = str(settings.get("fps", "")).strip()
        if dxvk and fps:
            if not fps.isascii() or not fps.isdigit() or not 1 <= int(fps) <= 360:
                raise ValueError("DXVK FPS must be between 1 and 360")
            env["DXVK_FRAME_RATE"] = fps
    with session(DATA, env, settings if play else {}):
        run_process(action, settings, cmd, env, cwd)


def run_process(action, settings, cmd, env, cwd):
    play = action == "game"
    logging.info("Starting %s", action)
    log_path = DATA / "wine.log"
    try:
        if log_path.exists():
            log_path.replace(DATA / "wine.previous.log")
        with log_path.open("wb") as log:
            result = subprocess.run(cmd, env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        if play or action == "hub":
            wait_for_wine(env)
        result.check_returncode()
    except subprocess.CalledProcessError as exc:
        if play and protection_driver_failed(log_path):
            message = ("Wine 缺少 WDFLDR.SYS，无法加载官方保护驱动 HoYoKProtect.sys。"
                       "游戏未启动。请使用游戏官方支持的运行环境。"
                       if settings.get("zh") else
                       "Wine could not load HoYoKProtect.sys because WDFLDR.SYS is missing. "
                       "The game did not start. Use a supported platform.")
            raise ProtectionDriverError(message) from exc
        raise
    if action == "dxvk":
        (PREFIX / ".yaagl-dxvk").touch()
    logging.info("Exited %s", action)
