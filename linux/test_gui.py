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
    def wait_for_worker(self, root, app):
        deadline = time.monotonic() + 3
        while app.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        self.assertFalse(app.busy)

    def test_on_demand_global_check(self):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl, "CONFIG", Path(tmp) / "settings.json"), patch.object(
                yaagl.Launcher, "refresh"), patch("releases.fetch_release") as fetch:
            exe = Path(tmp) / yaagl.game.GAME
            exe.touch()
            exe.with_name("config.ini").write_text("[General]\ngame_version=7.3.0")
            app = yaagl.Launcher(root)
            app.values["game"].set(str(exe))
            app.values["zh"].set(False)
            fetch.assert_not_called()
            fetch.return_value = yaagl.releases.Release("7.3.0", (), "7.4.0")
            app.check_button.invoke()
            self.wait_for_worker(root, app)
            self.assertIn("Versions match", app.version.get())
            self.assertIn("Preload 7.4.0", app.version.get())
            app.language.invoke()
            self.assertIn("版本一致", app.version.get())
            fetch.side_effect = TimeoutError
            with self.assertLogs(level="WARNING"):
                app.check_button.invoke()
                self.wait_for_worker(root, app)
            self.assertIn("无法查询", app.status.get())
            self.assertIn("7.3.0", app.version.get())
            self.assertNotIn("7.4.0", app.version.get())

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
                self.wait_for_worker(root, app)
                self.assertIn("America", app.version.get())
                self.assertTrue(json.loads(yaagl.CONFIG.read_text())["wow64"])

    def test_verify_and_cancel(self):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl, "CONFIG", Path(tmp) / "settings.json"), patch.object(
                yaagl.Launcher, "refresh"):
            exe = Path(tmp) / yaagl.game.GAME
            exe.write_bytes(b"abc")
            exe.with_name("pkg_version").write_text(json.dumps({
                "remoteName": exe.name, "fileSize": 3, "md5": "900150983cd24fb0d6963f7d28e17f72"}))
            app = yaagl.Launcher(root)
            app.values["zh"].set(False)
            app.values["game"].set(str(exe))
            app.verify_button.invoke()
            self.assertTrue(app.fields["game"].instate(["disabled"]))
            app.verify_button.invoke()
            self.wait_for_worker(root, app)
            self.assertIn("cancelled", app.status.get())
            self.assertFalse(app.fields["game"].instate(["disabled"]))
            app.verify_button.invoke()
            self.wait_for_worker(root, app)
            self.assertIn("All 1", app.status.get())
            exe.write_bytes(b"bad")
            app.language.invoke()
            with self.assertLogs(level="WARNING"):
                app.verify_button.invoke()
                self.wait_for_worker(root, app)
            self.assertIn("1 项异常", app.status.get())
            self.assertEqual(exe.read_bytes(), b"bad")

    @patch("desktop.active_apps")
    def test_live_log_while_hub_is_open(self, active):
        active.return_value = yaagl.desktop.ActiveApps(hub=123, game=456)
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
            self.assertIsNone(app.notice)
            active.return_value = yaagl.desktop.ActiveApps(hub=123)
            app.sync_apps()
            self.assertTrue(app.notice.winfo_exists())
            self.assertIsNone(root.grab_current())
            app.language.invoke()
            self.assertIn("缺少", app.failure.get())
            self.assertTrue(app.busy)

    @patch("desktop.active_apps")
    def test_history_is_inline_only(self, active):
        active.return_value = yaagl.desktop.ActiveApps(hub=123)
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl.rt, "DATA", Path(tmp)), patch.object(yaagl.Launcher, "refresh"):
            (Path(tmp) / "wine.log").write_bytes(b"ZwLoadDriver failed for HoYoProtect: c0000355\n")
            app = yaagl.Launcher(root)
            app.watch_launch()
            self.assertIn("0xC0000355", app.failure.get())
            self.assertIsNone(app.notice)

    def test_delayed_driver_code_requires_new_wine_failure(self):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                yaagl.rt, "DATA", Path(tmp)), patch.object(yaagl.Launcher, "refresh"):
            app = yaagl.Launcher(root)
            app.values["game"].set(str(Path(tmp) / yaagl.game.GAME))
            path = Path(tmp) / "driverError.log"
            path.write_bytes(b"initDriver Failed: Error [4,1114,0].")
            os.utime(path, ns=(100, 100))
            app.watch_launch()
            self.assertIsNone(app.game_code)
            (Path(tmp) / "wine.log").write_bytes(b"ZwLoadDriver failed for HoYoProtect: c0000355\n")
            with self.assertLogs(level="WARNING"):
                app.watch_launch()
            self.assertIsNone(app.game_code)
            path.write_bytes(b"initDriver Failed: Error [4,643,0].")
            os.utime(path, ns=(app.watch_since, app.watch_since))
            app.watch_launch()
            self.assertIn("[4,643,0]", app.failure.get())
            self.assertIn("0xC0000355", app.failure.get())
            self.assertNotIn("1114", app.failure.get())

    @patch("desktop.active_apps")
    @patch("desktop.show_hub", return_value="hidden")
    def test_existing_hub_and_game(self, focus, active):
        root = yaagl.tk.Tk()
        self.addCleanup(root.destroy)
        active.return_value = yaagl.desktop.ActiveApps(hub=123)
        with patch.object(yaagl.Launcher, "refresh"), patch.object(yaagl.Launcher, "run") as run:
            app = yaagl.Launcher(root)
            app.values["zh"].set(False)
            self.assertTrue(app.play_button.instate(["disabled"]))
            app.hub_button.invoke()
            focus.assert_called_once_with(123)
            self.assertIn("tray", app.status.get())
            active.return_value = yaagl.desktop.ActiveApps(game=456)
            app.sync_apps()
            self.assertIn("process", app.activity.get())
            app.start("game")
            run.assert_not_called()
            active.return_value = yaagl.desktop.ActiveApps()
            app.sync_apps()
            self.assertFalse(app.play_button.instate(["disabled"]))
