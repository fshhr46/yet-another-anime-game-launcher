import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import yaagl


@unittest.skipUnless(os.getenv("DISPLAY"), "requires X display")
class GUI(unittest.TestCase):
    def test_window(self):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl, "CONFIG", Path(tmp) / "config.json"), patch.object(
                yaagl.Launcher, "scan", return_value=(({}, "test"), {
                    yaagl.game.GAME: [], yaagl.game.HUB: []})):
            app = yaagl.Launcher(root)
            app.values["zh"].set(False)
            self.assertFalse(app.values["wow64"].get())
            app.values["wow64"].set(True)
            for zh in (True, False):
                app.language.invoke()
                self.assertEqual(app.values["zh"].get(), zh)
                self.assertIn("English" if zh else "Chinese", app.language["text"])
                deadline = time.monotonic() + 3
                while app.busy and time.monotonic() < deadline:
                    root.update()
                    time.sleep(.02)
                self.assertFalse(app.busy)
                self.assertIn("America", app.version.get())
                self.assertTrue(json.loads(yaagl.CONFIG.read_text())["wow64"])

    def test_live_log_while_hub_is_open(self):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl.rt, "DATA", Path(tmp)), patch.object(
                yaagl, "CONFIG", Path(tmp) / "settings.json"), patch.object(
                yaagl.Launcher, "refresh"):
            app = yaagl.Launcher(root)
            app.busy = True
            app.values["zh"].set(False)
            log = Path(tmp) / "wine.log"
            log.write_bytes(b"Library WDFLDR.SYS (needed by HoYoKProtect.sys) not found\n")
            with self.assertLogs(level="WARNING"):
                app.watch_launch()
            self.assertIn("WDFLDR.SYS", app.failure.get())
            app.language.invoke()
            self.assertIn("缺少", app.failure.get())
            self.assertTrue(app.busy)
