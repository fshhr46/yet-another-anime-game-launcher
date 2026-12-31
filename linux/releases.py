"""Read-only Global version comparison using HoYoPlay's public branch metadata."""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

import game

URL = ("https://sg-hyp-api.hoyoverse.com/hyp/hyp-connect/api/getGameBranches"
       "?launcher_id=VYTpXlbWo8&language=en-us")
MAX_BYTES = 2 * 1024 * 1024


def numbers(version):
    if isinstance(version, str) and re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){2}", version):
        return tuple(map(int, version.split(".")))
    return None


@dataclass(frozen=True)
class Release:
    live: str
    incremental_from: tuple[str, ...]
    upcoming: str = ""

    def status(self, exe):
        """Compare versions only. HoYoPlay owns transfer state and repair."""
        if not exe:
            return "unselected"
        path = Path(exe)
        if path.name.casefold() != game.GAME.casefold() or not path.is_file():
            return "missing"
        local = game.version(path)
        installed = numbers(local)
        if not installed:
            return "unknown"
        target = numbers(self.live)
        if installed == target:
            return "current"
        if installed > target:
            return "ahead"
        return "incremental" if local in self.incremental_from else "update"


def parse_release(payload):
    try:
        if payload["retcode"] != 0:
            raise ValueError
        branch, = (item for item in payload["data"]["game_branches"]
                   if item["game"]["biz"] == "hk4e_global")
        live = branch["main"]["tag"]
        diffs = branch["main"].get("diff_tags") or []
        if not numbers(live) or not isinstance(diffs, list):
            raise ValueError
        future = branch.get("pre_download") or {}
        tag = future.get("tag")
        upcoming = tag if numbers(tag) and numbers(tag) > numbers(live) else ""
        return Release(live, tuple(v for v in diffs if numbers(v)), upcoming)
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError("Invalid HoYoPlay Global branch metadata") from exc


def fetch_release():
    with urlopen(URL, timeout=8) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("HoYoPlay response too large")
    return parse_release(json.loads(data))
