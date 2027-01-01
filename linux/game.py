"""HoYoPlay owns installation, updates and repair."""
import configparser
import hashlib
import json
import logging
import os
import re
import stat
import subprocess
import threading
import time
from contextlib import nullcontext
from math import ceil
from pathlib import Path, PureWindowsPath

from session import launcher_resources, session, wait_for_wine
from runtime import DATA, HOME, PREFIX, environment

GAME = "GenshinImpact.exe"
HUB = "HoYoPlay.exe"


def manifest_entries(folder):
    """Read the base manifest and any installed content or audio manifests."""
    root = Path(folder).resolve(strict=True)
    for manifest in [root / "pkg_version", *sorted(root.glob("*_pkg_version"))]:
        if manifest.is_symlink() or not manifest.is_file():
            raise ValueError(f"Missing or unsafe manifest: {manifest.name}")
        count = 0
        with manifest.open(encoding="utf-8-sig") as entries:
            for number, line in enumerate(entries, 1):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    name, size, md5 = entry["remoteName"], entry["fileSize"], entry["md5"]
                    if (not isinstance(name, str) or not name.isprintable() or not name
                            or Path(name).is_absolute() or ".." in Path(name).parts
                            or type(size) is not int or size < 0
                            or not re.fullmatch(r"[0-9a-fA-F]{32}", md5)):
                        raise ValueError
                except (TypeError, ValueError, KeyError) as exc:
                    raise ValueError(f"Invalid entry in {manifest.name}, line {number}") from exc
                path = root / name
                if path.resolve() != path:
                    raise ValueError(f"Symlink in {manifest.name}, line {number}")
                count += 1
                yield path, name, size, md5.lower()
        if not count:
            raise ValueError(f"Empty manifest: {manifest.name}")


class Verification:
    """A read-only job with a progress snapshot for the UI thread."""

    def __init__(self):
        self.cancel = threading.Event()
        self.progress = (0, 0, 0, 0)
        self.started = None
        self.bytes_read = 0

    def estimate(self, remaining):
        """Exclude manifest loading and skipped bytes from measured throughput."""
        if self.started is None or not self.bytes_read or remaining <= 0:
            return None
        elapsed = time.monotonic() - self.started
        if elapsed < 1:
            return None
        rate = self.bytes_read / elapsed
        minutes, seconds = divmod(ceil(remaining / rate), 60)
        return rate / (1024 * 1024), f"{minutes:02d}:{seconds:02d}"

    def run(self, folder):
        checked = problems = 0
        for name, problem in verify_files(folder, self):
            checked += 1
            if problem:
                problems += 1
                logging.warning("Package verification: %s (%s)", name, problem)
        return checked, problems


def verify_files(folder, job=None):
    """Yield (relative name, problem) for each entry in local package manifests."""
    entries = manifest_entries(folder)
    if job:
        pending = []
        total = 0
        for entry in entries:
            if job.cancel.is_set():
                return
            pending.append(entry)
            total += entry[2]
        entries = pending
        processed = 0
        job.started = time.monotonic()
        job.progress = (0, len(entries), 0, total)
    for index, (path, name, size, md5) in enumerate(entries):
        if job and job.cancel.is_set():
            return
        if job and path.resolve() != path:
            raise ValueError("A file path changed during verification")
        if not path.is_file():
            yield name, "missing"
        elif path.stat().st_size != size:
            yield name, "size mismatch"
        else:
            digest = hashlib.md5(usedforsecurity=False)
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    if job and job.cancel.is_set():
                        return
                    digest.update(block)
                    if job:
                        job.bytes_read += len(block)
                        job.progress = (index, len(entries), processed + stream.tell(), total)
            yield name, "" if digest.hexdigest() == md5 else "MD5 mismatch"
        if job:
            processed += size
            job.progress = (index + 1, len(entries), processed, total)


def is_hub(path):
    return path.name.lower() == HUB.lower() or (
        path.name.lower() == "launcher.exe" and path.parent.name.lower() == "hoyoplay"
    )


def registered_game(prefix):
    """Read HoYoPlay's Global relocation record without starting Wine."""
    section = r"[Software\\Cognosphere\\HYP\\1_0\\hk4e_global]"
    active = False
    try:
        with (prefix / "user.reg").open(encoding="utf-8", errors="replace") as registry:
            for line in registry:
                if line.startswith("["):
                    active = line.startswith(section)
                if not active or not line.startswith('"GameInstallPath"='):
                    continue
                location = PureWindowsPath(json.loads(line.partition("=")[2]))
                if (not location.is_absolute() or not re.fullmatch("[a-zA-Z]:", location.drive)
                        or ".." in location.parts):
                    return None
                drive = (prefix / "dosdevices" / location.drive.lower()).resolve(strict=True)
                exe = drive.joinpath(*location.parts[1:], GAME)
                return exe if exe.is_file() else None
    except (OSError, ValueError, TypeError, RuntimeError):
        return None
    return None


def mapped_games(prefix):
    """Check common Global locations without walking entire Wine drives."""
    for link in sorted((prefix / "dosdevices").glob("[d-y]:")):
        try:
            if not link.is_symlink():
                continue
            drive = link.resolve(strict=True)
            if drive == Path("/") or not drive.is_dir():
                continue
            for folder in (drive, drive / "Genshin Impact game"):
                if folder.is_symlink():
                    continue
                files = (folder / name for name in (GAME, "pkg_version", "config.ini"))
                if all(not path.is_symlink() and path.is_file() for path in files):
                    yield str(folder / GAME)
        except (OSError, RuntimeError):
            # An absent, inaccessible or cyclic mapping need not block other drives.
            continue


def discover(*roots):
    found = {GAME: [], HUB: []}
    if not roots:
        relocated = registered_game(PREFIX)
        if relocated:
            found[GAME].append(str(relocated))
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
    if not roots and not found[GAME]:
        found[GAME].extend(mapped_games(PREFIX))
    found[GAME] = list(dict.fromkeys(found[GAME]))
    return found


def version(path):
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read(Path(path).with_name("config.ini"), encoding="utf-8-sig")
        section = next((s for s in cfg.sections() if s.lower() == "general"), "General")
        return cfg.get(section, "game_version", fallback="?")
    except (ValueError, configparser.Error):
        return "?"


class ProtectionDriverError(RuntimeError):
    """Wine reported a failure loading the official protection driver."""


def driver_error(data):
    failure = None
    for line in data.lower().splitlines():
        if b"wdfldr.sys" in line and b"hoyokprotect.sys" in line and b"not found" in line:
            return "WDFLDR.SYS"
        if b"zwloaddriver" in line and b"hoyoprotect" in line and b"failed" in line:
            code = re.search(rb":\s*(?:0x)?([0-9a-f]{8})\s*$", line)
            failure = "HoYoProtect"
            if code:
                failure += " (0x" + code[1].decode("ascii").upper() + ")"
    return failure


def fresh_driver_code(exe, since_ns):
    """Read only a new, complete numeric error from the client's small status file."""
    if not exe or not Path(exe).is_absolute() or Path(exe).name.casefold() != GAME.casefold():
        return None
    path = Path(exe).with_name("driverError.log")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or not since_ns <= info.st_mtime_ns <= time.time_ns():
                return None
            if not 0 < info.st_size <= 4096:
                return None
            data = os.read(fd, 4097)
        finally:
            os.close(fd)
    except (OSError, ValueError):
        return None
    match = re.search(rb"(?:^|\n)initDriver Failed: Error (\[\d{1,10},\d{1,10},\d{1,10}\])\.\s*\Z", data)
    return match[1].decode("ascii") if match else None


def driver_message(error, zh, code=None):
    if error == "WDFLDR.SYS":
        message = ("Wine 缺少 WDFLDR.SYS，无法加载 HoYoKProtect.sys。" if zh else
                   "Wine could not find WDFLDR.SYS for HoYoKProtect.sys.")
    elif error:
        message = f"Wine 无法加载 {error}。" if zh else f"Wine could not load {error}."
    else:
        message = "游戏保护驱动初始化失败。" if zh else "Game driver initialization failed."
    if code:
        message += (" 游戏错误 " if zh else " Game error ") + code
    return message


def protection_driver_failed(path):
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, os.fstat(stream.fileno()).st_size - 262144))
            return driver_error(stream.read())
    except OSError:
        return None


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
        self.missing_until = 0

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
        error = driver_error(lines)
        # Wine can emit the import error and the resulting driver failure
        # in different reads. Keep the more specific message for that pair.
        if error == "WDFLDR.SYS":
            self.missing_until = time.monotonic() + 3
        elif error:
            previous_missing = time.monotonic() < self.missing_until
            self.missing_until = 0
            if previous_missing and error == "HoYoProtect (0xC0000142)":
                return None
        return error


def launch(action, settings):
    wine = settings["wine"]
    play = action == "game"
    game_session = action in ("game", "hub")
    dxvk = game_session and settings.get("dxvk", False)
    env = environment(wine, dxvk, settings.get("gpu", "") if dxvk else "",
                      settings.get("icd", ""), wow64=settings.get("wow64", False))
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
        size = settings.get("size")
        if game_session and size and not re.fullmatch(r"\d{3,5}x\d{3,5}", size):
            raise ValueError("Expected WIDTHxHEIGHT")
        if play:
            if size:
                w, h = size.split("x")
                cmd.extend(["-screen-width", w, "-screen-height", h])
            cmd.extend(["-screen-fullscreen", str(int(settings.get("fullscreen", True)))])
    if action in ("game", "hub"):
        fps = str(settings.get("fps", "")).strip()
        if dxvk and fps:
            if not fps.isascii() or not fps.isdigit() or not 1 <= int(fps) <= 360:
                raise ValueError("DXVK FPS must be between 1 and 360")
            env["DXVK_FRAME_RATE"] = fps
    with session(DATA, env, settings if game_session else {}):
        if game_session and (settings.get("size") or settings.get("hdr")):
            # Registry helpers start Wine services with suppressed logging.
            # Let them exit so new services inherit the game's log instead.
            try:
                wait_for_wine(env, timeout=15)
            except subprocess.TimeoutExpired:
                logging.warning("Wine services still active. Startup logs may be incomplete.")
        with launcher_resources(PREFIX, wine) if action == "hub" else nullcontext():
            run_process(action, settings, cmd, env, cwd)


def run_process(action, settings, cmd, env, cwd):
    play = action == "game"
    logging.info("Starting %s", action)
    log_path = DATA / "wine.log"
    started = time.time_ns()
    try:
        if log_path.exists():
            log_path.replace(DATA / "wine.previous.log")
        with log_path.open("wb") as log:
            result = subprocess.run(cmd, env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        if play or action == "hub":
            wait_for_wine(env)
        result.check_returncode()
    except subprocess.CalledProcessError as exc:
        if play:
            error = protection_driver_failed(log_path)
            code = fresh_driver_code(settings.get("game"), started)
            if error or code:
                raise ProtectionDriverError(driver_message(error, settings.get("zh"), code)) from exc
        raise
    if action == "dxvk":
        (PREFIX / ".yaagl-dxvk").touch()
    logging.info("Exited %s", action)
