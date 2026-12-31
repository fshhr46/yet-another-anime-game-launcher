import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import game
import releases


def sample():
    return {"retcode": 0, "data": {"game_branches": [
        {"game": {"biz": "hk4e_cn"}, "main": {"tag": "99.0.0"}},
        {"game": {"biz": "hk4e_global"},
         "main": {"tag": "7.10.0", "diff_tags": ["7.9.0", "7.8.0"]},
         "pre_download": {"tag": "7.11.0"}}]}}


class Branches(unittest.TestCase):
    def test_live_and_preload_independent(self):
        with patch("releases.urlopen", return_value=io.BytesIO(json.dumps(sample()).encode())) as get:
            result = releases.fetch_release()
        get.assert_called_once_with(releases.URL, timeout=8)
        self.assertEqual(result.live, "7.10.0")
        self.assertEqual(result.upcoming, "7.11.0")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / game.GAME
            self.assertEqual(result.status(""), "unselected")
            self.assertEqual(result.status(path), "missing")
            path.touch()
            self.assertEqual(result.status(path), "unknown")
            for v, status in [("7.10.0", "current"), ("7.9.0", "incremental"),
                              ("7.0.0", "update"), ("8.0.0", "ahead"), ("bad", "unknown")]:
                with self.subTest(version=v):
                    path.with_name("config.ini").write_text("[general]\ngame_version=" + v)
                    self.assertEqual(result.status(path), status)

    def test_ignores_empty_and_old_preloads(self):
        data = sample()
        for pre in (None, {}, {"tag": "7.10.0"}, {"tag": "7.0.0"}):
            data["data"]["game_branches"][1]["pre_download"] = pre
            self.assertFalse(releases.parse_release(data).upcoming)

    def test_rejects_bad_and_ambiguous_metadata(self):
        data = sample()
        records = data["data"]["game_branches"]
        for branches in ([], records[:1], records * 2,
                         [dict(records[1], main={"tag": "7.3.0-beta"})]):
            with self.assertRaises(ValueError):
                releases.parse_release({"retcode": 0, "data": {"game_branches": branches}})
        with self.assertRaises(ValueError):
            releases.parse_release(dict(data, retcode=-1))
        with patch("releases.urlopen", return_value=io.BytesIO(b" " * (releases.MAX_BYTES + 1))):
            with self.assertRaisesRegex(ValueError, "too large"):
                releases.fetch_release()
