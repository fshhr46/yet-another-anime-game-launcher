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
            for zh in (True, False):
                app.values["zh"].set(zh)
                app.translate()
                deadline = time.monotonic() + 3
                while app.busy and time.monotonic() < deadline:
                    root.update()
                    time.sleep(.02)
                self.assertFalse(app.busy)
                self.assertIn("America", app.version.get())
                self.assertTrue(yaagl.CONFIG.exists())
