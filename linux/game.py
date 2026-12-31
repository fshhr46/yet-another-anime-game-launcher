"""HoYoPlay owns installation, updates and repair."""
import configparser
import logging
import os
import re
import subprocess
from pathlib import Path

from runtime import DATA, HOME, PREFIX, environment

GAME = "GenshinImpact.exe"
HUB = "HoYoPlay.exe"


def discover(*roots):
    found = {GAME: [], HUB: []}
    for root in roots or (PREFIX / "drive_c", HOME / "Games", HOME / ".wine/drive_c"):
        for folder, dirs, files in os.walk(root):
            if len(Path(folder).relative_to(root).parts) >= 7:
                dirs.clear()
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "genshinimpact_data")]
            for name in files:
                for target in found:
                    if name.lower() == target.lower():
                        found[target].append(str(Path(folder) / name))
    return found


def version(path):
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read(Path(path).with_name("config.ini"), encoding="utf-8-sig")
        return cfg.get("General", "game_version", fallback="?")
    except (ValueError, configparser.Error):
        return "?"


def launch(action, settings):
    wine = settings["wine"]
    play = action == "game"
    dxvk = play and settings.get("dxvk", False)
    env = environment(wine, dxvk, settings.get("gpu", "") if play else "",
                      settings.get("icd", ""))
    DATA.mkdir(parents=True, exist_ok=True)
    if action == "dxvk":
        env.pop("WINEDLLOVERRIDES")
        cmd = ["winetricks", "-q", "dxvk"]
        cwd = DATA
    else:
        exe = Path(settings[action])
        expected = {"game": GAME, "hub": HUB, "setup": exe.name}[action]
        if (not exe.is_absolute() or not exe.is_file() or
                exe.name.lower() != expected.lower() or exe.suffix.lower() != ".exe"):
            raise ValueError(f"Select {expected or 'installer.exe'}")
        cwd = exe.parent
        cmd = [wine, str(exe)]
        if play:
            if dxvk and not (PREFIX / ".yaagl-dxvk").is_file():
                raise ValueError("Install DXVK first")
            if dxvk and not (PREFIX / "drive_c/windows/system32/d3d11.dll").exists():
                raise ValueError("Install DXVK first")
            size = settings.get("size")
            if size:
                if not re.fullmatch(r"\d{3,5}x\d{3,5}", size):
                    raise ValueError("Expected WIDTHxHEIGHT")
                w, h = size.split("x")
                cmd.extend(["-screen-width", w, "-screen-height", h])
            cmd.extend(["-screen-fullscreen", str(int(settings.get("fullscreen", True)))])
    logging.info("Starting %s", action)
    with (DATA / "wine.log").open("wb") as log:
        subprocess.run(cmd, env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                       check=True)
    if action == "dxvk":
        (PREFIX / ".yaagl-dxvk").touch()
    logging.info("Exited %s", action)
