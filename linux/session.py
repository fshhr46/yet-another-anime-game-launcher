"""Reversible display settings and launcher resources in YAAGL's private Wine prefix."""
import fcntl
import json
import logging
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryFile

KEY = r"HKCU\Software\miHoYo\Genshin Impact"
WIDTH = "Screenmanager Resolution Width_h182942802"
HEIGHT = "Screenmanager Resolution Height_h2627697771"
FULL = "Screenmanager Is Fullscreen mode_h3981298716"
HDR = "WINDOWS_HDR_ON_h3132281285"


VKD3D_LIBRARIES = ("libvkd3d-1.dll", "libvkd3d-utils-1.dll", "libvkd3d-shader-1.dll")


def launcher_files(share):
    for folder in (share / "fonts", share / "wine/fonts"):
        for source in folder.glob("*"):
            if source.suffix.lower() in (".ttf", ".ttc"):
                yield "Fonts", source
    # Wineboot alone can omit WineD3D dependencies from a Proton prefix.
    for directory in ("system32", "syswow64"):
        for name in VKD3D_LIBRARIES:
            yield directory, share / "default_pfx/drive_c/windows" / directory / name


@contextmanager
def launcher_resources(prefix, wine):
    """Expose missing HoYoPlay dependencies from the selected runner for one session."""
    share = Path(wine).parent.parent / "share"
    if not (share / "default_pfx").is_dir():
        yield
        return
    windows = prefix.resolve() / "drive_c/windows"
    created = {}
    existing = {}
    try:
        for directory, source in launcher_files(share):
            folder = windows / directory
            if not source.is_file() or not source.resolve().is_relative_to(share.resolve()):
                continue
            if directory not in existing:
                if not folder.is_dir() or folder.resolve() != folder:
                    continue
                existing[directory] = {entry.name.casefold() for entry in folder.iterdir()}
            name = source.name.casefold()
            if name in existing[directory]:
                continue
            target = folder / source.name
            try:
                target.symlink_to(source)
            except FileExistsError:
                continue
            created[target] = source
            existing[directory].add(name)
        yield
    finally:
        for target, source in created.items():
            try:
                if target.is_symlink() and target.readlink() == source:
                    target.unlink()
            except OSError:
                logging.warning("Could not remove temporary runner link %s", target.name)


def display_settings(settings):
    result = {}
    if settings.get("size"):
        width, height = map(int, settings["size"].split("x"))
        if min(width, height) <= 0:
            raise ValueError("Invalid resolution")
        result.update({WIDTH: width, HEIGHT: height, FULL: int(settings.get("fullscreen", True))})
    if settings.get("hdr"):
        result[HDR] = 1
    return result


class Registry:
    def __init__(self, env):
        self.env = dict(env, LC_ALL="C", WINEDEBUG="-all")

    def run(self, action, name, *args):
        # Wine services can inherit pipes and keep them open after reg exits.
        with TemporaryFile() as output:
            result = subprocess.run(
                [self.env["WINE"], "reg", action, KEY, "/v", name, *args],
                env=self.env, stdout=output, stderr=subprocess.STDOUT, timeout=30)
            output.seek(0)
            text = output.read().decode(errors="replace")
        if result.returncode:
            if action in ("query", "delete") and re.search(
                    r"Unable to find the specified registry (key|value)", text):
                return None
            result.check_returncode()
        return text

    def read(self, name):
        text = self.run("query", name)
        if text is None:
            return None
        match = re.search(r"REG_DWORD\s+(0x[0-9a-f]+|[0-9]+)\s*$", text, re.I)
        if not match:
            raise ValueError(f"Cannot safely restore {name}")
        return int(match[1], 0)

    def write(self, name, value):
        if value is None:
            self.run("delete", name, "/f")
        else:
            self.run("add", name, "/t", "REG_DWORD", "/d", str(value), "/f")

    def flush(self):
        # The last reg.exe can finish before wineserver persists user.reg.
        # A short-lived container may stop as soon as YAAGL returns.
        try:
            wait_for_wine(self.env, timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError("Wine did not finish restoring display settings. "
                               "The recovery file was retained.") from exc


def restore(registry, journal):
    if not journal.exists():
        return
    saved = json.loads(journal.read_text())
    failed = []
    for name, value in saved.items():
        if name not in (WIDTH, HEIGHT, FULL, HDR):
            raise ValueError("Unexpected display setting")
        try:
            registry.write(name, value)
        except (OSError, subprocess.SubprocessError):
            logging.exception("Could not restore %s", name)
            failed.append(name)
    if failed:
        raise RuntimeError("Display restoration failed. Retry with the same Wine prefix.")
    registry.flush()
    journal.unlink()


@contextmanager
def session(data, env, settings):
    with (data / "session.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("YAAGL is already using this prefix") from exc
        registry = Registry(env)
        journal = data / "display-backup.json"
        restore(registry, journal)
        changes = display_settings(settings)
        if changes:
            saved = {name: registry.read(name) for name in changes}
            tmp = journal.with_suffix(".tmp")
            tmp.write_text(json.dumps(saved))
            tmp.replace(journal)
        try:
            logging.info("Applying temporary display settings")
            for name, value in changes.items():
                registry.write(name, value)
            yield
        finally:
            logging.info("Restoring display settings")
            restore(registry, journal)


def wait_for_wine(env, *, timeout=None):
    server = Path(env["WINE"]).with_name("wineserver")
    if server.is_file():
        subprocess.run([str(server), "-w"], env=env, check=True, timeout=timeout)
