import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import desktop


class Desktop(unittest.TestCase):
    def test_profile_processes_and_truncated_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for pid, name, prefix in [(10, "HYP.exe", "/other"), (11, "HYP.exe", "/one"),
                                      (12, "GenshinImpact.e", "/one"), (13, "launcher.exe", "/one")]:
                proc = root / str(pid)
                proc.mkdir()
                (proc / "comm").write_text(name + "\n")
                (proc / "environ").write_bytes(b"LANG=C\0WINEPREFIX=" + prefix.encode() + b"\0")
            self.assertEqual(desktop.active_apps("/one", root), desktop.ActiveApps(11, 12))
            self.assertEqual(desktop.active_apps("/ot", root), desktop.ActiveApps())
            self.assertEqual(desktop.active_apps("/other", root), desktop.ActiveApps(10))

    @patch.dict(os.environ, DISPLAY=":0")
    @patch("desktop.subprocess.run")
    @patch("desktop.subprocess.check_output")
    def test_window_requires_matching_pid_and_title(self, listing, activate):
        listing.return_value = "0x10 0 11 test HoYoPlay\n0x12 0 12 test Log\n"
        self.assertEqual(desktop.show_hub(12), "hidden")
        activate.assert_not_called()
        self.assertEqual(desktop.show_hub(11), "requested")
        self.assertEqual(activate.call_args.args[0], ["wmctrl", "-ia", "0x10"])
        listing.side_effect = FileNotFoundError()
        self.assertEqual(desktop.show_hub(11), "unavailable")
