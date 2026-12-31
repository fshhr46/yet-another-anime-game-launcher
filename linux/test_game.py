import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import game


class Game(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.exe = self.root / "Games with spaces" / game.GAME
        self.exe.parent.mkdir()
        self.exe.write_bytes(b"unchanged")
        data = patch("game.DATA", self.root)
        data.start()
        self.addCleanup(data.stop)

    def test_discover(self):
        self.exe.with_name("config.ini").write_text("[General]\ngame_version=5.1.0")
        self.exe.with_name("YuanShen.exe").touch()
        self.root.joinpath("loop").symlink_to(self.root)
        self.assertEqual(game.discover(self.root)[game.GAME], [str(self.exe)])
        self.assertEqual(game.version(self.exe), "5.1.0")

    @patch("session.Registry")
    def test_launch(self, registry):
        registry.return_value.read.return_value = None
        game.launch("game", dict(wine="/bin/echo", game=str(self.exe), size="3840x2160"))
        self.assertIn("-screen-width 3840", (self.root / "wine.log").read_text())
        self.assertEqual(self.exe.read_bytes(), b"unchanged")

    def test_setup_and_update(self):
        hub = self.root / game.HUB
        hub.touch()
        for action in ("setup", "hub"):
            game.launch(action, {"wine": "/bin/echo", action: str(hub)})
            self.assertEqual((self.root / "wine.log").read_text().strip(), str(hub))

    def test_missing(self):
        with self.assertRaises(ValueError):
            game.launch("game", dict(wine="/bin/echo", game=""))

    def test_protection_driver_failure(self):
        def fail(cmd, **kwargs):
            kwargs["stdout"].write(
                b"Library WDFLDR.SYS (which is needed by HoYoKProtect.sys) not found\n")
            raise game.subprocess.CalledProcessError(5, cmd)

        with patch("game.subprocess.run", side_effect=fail):
            for zh in (True, False):
                with self.assertRaisesRegex(game.ProtectionDriverError, "WDFLDR.SYS"):
                    game.launch("game", dict(wine="/bin/true", game=str(self.exe), zh=zh))

    def test_no_false_alarm(self):
        log = self.root / "wine.log"
        self.assertFalse(game.protection_driver_failed(log))
        log.write_text("WDFLDR.SYS not found\nHoYoKProtect.sys")
        self.assertFalse(game.protection_driver_failed(log))

    def test_frame_cap_and_wine_wait(self):
        dll = self.root / "drive_c/windows/system32/d3d11.dll"
        dll.parent.mkdir(parents=True)
        dll.touch()
        (self.root / ".yaagl-dxvk").touch()
        with patch("game.PREFIX", self.root), patch("game.subprocess.run") as run, \
                patch("game.wait_for_wine") as wait:
            game.launch("game", dict(wine="/bin/true", game=str(self.exe), dxvk=True, fps="60"))
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["DXVK_FRAME_RATE"], "60")
            wait.assert_called_once_with(env)
