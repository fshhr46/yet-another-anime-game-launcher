import hashlib
import json
import os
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

    def test_hoyoplay_relocation_uses_active_global_drive(self):
        prefix = self.root / "prefix"
        drives = prefix / "dosdevices"
        drives.mkdir(parents=True)
        (drives / "g:").symlink_to(self.root)
        reg = prefix / "user.reg"
        reg.write_text(r'[Software\\Cognosphere\\HYP\\1_0\\hk4e_global] 123' + "\n"
                       r'"GameInstallPath"="G:\\Games with spaces"' + "\n")
        with patch("game.PREFIX", prefix), patch("game.HOME", self.root):
            self.assertEqual(game.discover()[game.GAME], [str(self.exe)])
        original = reg.read_text()
        for bad in (original.replace("hk4e_global", "hk4e_cn"),
                    original.replace("G:", "X:"), original.replace("G:", "G:bad"),
                    original.replace("G:", r"G:\\.."), original.rstrip()[:-1]):
            reg.write_text(bad)
            self.assertIsNone(game.registered_game(prefix))

    def test_clean_prefix_finds_installed_game_on_mapped_drive(self):
        prefix = self.root / "prefix"
        drives = prefix / "dosdevices"
        drives.mkdir(parents=True)
        folder = self.root / "external" / "Genshin Impact game"
        folder.mkdir(parents=True)
        exe = folder / game.GAME
        exe.touch()
        (folder / "config.ini").write_text("[General]\ngame_version=7.3.0")
        (drives / "g:").symlink_to(folder.parent)
        (drives / "h:").symlink_to(folder)
        (drives / "j:").symlink_to(self.root / "missing")
        (drives / "k:").symlink_to("k:")
        with patch("game.PREFIX", prefix), patch("game.HOME", self.root):
            self.assertEqual(game.discover()[game.GAME], [])
            (folder / "pkg_version").touch()
            self.assertEqual(game.discover()[game.GAME], [str(exe)])
            self.assertEqual(game.discover(prefix)[game.GAME], [])
            (drives / "i:").symlink_to(self.root)
            registry = prefix / "user.reg"
            registry.write_text(r'[Software\\Cognosphere\\HYP\\1_0\\hk4e_global]' + "\n"
                                r'"GameInstallPath"="I:\\Games with spaces"' + "\n")
            self.assertEqual(game.discover()[game.GAME], [str(self.exe)])
            registry.unlink()
            exe.unlink()
            exe.symlink_to(self.exe)
            self.assertEqual(game.discover()[game.GAME], [])

    def test_mapped_drive_scan_is_shallow_and_skips_host_drive(self):
        prefix = self.root / "prefix"
        drives = prefix / "dosdevices"
        drives.mkdir(parents=True)
        folder = self.root / "external" / "unrelated"
        folder.mkdir(parents=True)
        for name in (game.GAME, "pkg_version", "config.ini"):
            (folder / name).touch()
        (drives / "g:").symlink_to(folder.parent)
        (drives / "z:").symlink_to(folder)
        (drives / "h::").symlink_to(folder)
        with patch("game.PREFIX", prefix), patch("game.HOME", self.root):
            self.assertEqual(game.discover()[game.GAME], [])
            (drives / "h:").symlink_to(folder)
            self.assertEqual(game.discover()[game.GAME], [str(folder / game.GAME)])

    def entry(self, name):
        return json.dumps(dict(remoteName=name, fileSize=9,
                               md5=hashlib.md5(b"unchanged", usedforsecurity=False).hexdigest()))

    def test_verify_all_local_manifests_read_only(self):
        folder = self.exe.parent
        (folder / "pkg_version").write_text(self.entry(game.GAME))
        (folder / "beyond_pkg_version").write_text(self.entry("missing.bin"))
        (folder / "Audio_English(US)_pkg_version").write_text(
            self.entry("short") + "\n" + self.entry("corrupt"))
        (folder / "short").write_bytes(b"x")
        (folder / "corrupt").write_bytes(b"corrupted")
        self.assertEqual(dict(game.verify_files(folder)), {
            game.GAME: "", "missing.bin": "missing", "short": "size mismatch",
            "corrupt": "MD5 mismatch"})
        self.assertEqual((folder / "corrupt").read_bytes(), b"corrupted")
        self.assertFalse((folder / "missing.bin").exists())

    def test_verify_rejects_invalid_or_unsafe_inputs(self):
        manifest = self.exe.with_name("pkg_version")
        self.exe.with_name("link").symlink_to(self.exe)
        with self.assertRaises(ValueError):
            list(game.verify_files(self.exe.parent))
        for line in ("", "{", "{}", self.entry("../escape"), self.entry("link"),
                     self.entry(str(self.exe))):
            with self.subTest(line=line), self.assertRaises(ValueError):
                manifest.write_text(line)
                list(game.verify_files(self.exe.parent))
        manifest.unlink()
        manifest.symlink_to(self.exe)
        with self.assertRaises(ValueError):
            list(game.verify_files(self.exe.parent))

    def test_progress_and_cancel_between_entries(self):
        self.exe.with_name("pkg_version").write_text(
            self.entry(game.GAME) + "\n" + self.entry("missing.bin"))
        job = game.Verification()
        stream = game.verify_files(self.exe.parent, job)
        self.assertEqual(next(stream), (game.GAME, ""))
        job.cancel.set()
        self.assertEqual(list(stream), [])
        self.assertEqual(job.progress, (1, 2, 9, 18))
        job = game.Verification()
        with self.assertLogs(level="WARNING"):
            self.assertEqual(job.run(self.exe.parent), (2, 1))
        self.assertEqual(job.progress, (2, 2, 18, 18))
        self.assertEqual(job.bytes_read, 9)

    @patch("game.time.monotonic", return_value=100)
    def test_verification_speed_and_remaining_time(self, clock):
        job = game.Verification()
        self.assertIsNone(job.estimate(100))
        job.started = 99.5
        job.bytes_read = 4 * 1024**2
        self.assertIsNone(job.estimate(100))
        job.started = 98
        self.assertEqual(job.estimate(121 * 1024**2), (2, "01:01"))
        self.assertIsNone(job.estimate(0))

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
            args = str(hub) + (" --disable-gpu" if action == "hub" else "")
            self.assertEqual((self.root / "wine.log").read_text().strip(), args)

    def test_display_setup_waits_before_launch_and_handles_busy_prefix(self):
        events = []

        def wait(env, *, timeout):
            events.append(("wait", timeout))
            raise game.subprocess.TimeoutExpired("wineserver", timeout)

        with patch("session.Registry") as registry, patch("game.wait_for_wine", wait), \
                patch("game.run_process", side_effect=lambda *args: events.append("launch")), \
                self.assertLogs(level="WARNING"):
            registry.return_value.read.return_value = None
            registry.return_value.write.side_effect = lambda *args: events.append("write")
            game.launch("game", dict(wine="/bin/true", game=str(self.exe), hdr=True))
        self.assertEqual(events, ["write", ("wait", 15), "launch", "write"])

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

    def test_report_other_driver_status_on_exit(self):
        def fail(cmd, **kwargs):
            kwargs["stdout"].write(b"ZwLoadDriver failed for HoYoProtect: c0000355\n")
            return game.subprocess.CompletedProcess(cmd, 5)

        with patch("game.subprocess.run", side_effect=fail):
            with self.assertRaisesRegex(game.ProtectionDriverError, "0xC0000355"):
                game.launch("game", dict(wine="/bin/true", game=str(self.exe)))

    def test_read_only_game_error(self):
        path = self.exe.with_name("driverError.log")
        data = b"unrelated data\r\ninitDriver Failed: Error [4,643,0]."
        path.write_bytes(data)
        stamp = path.stat().st_mtime_ns
        self.assertIsNone(game.fresh_driver_code(self.exe, stamp + 1))
        self.assertEqual(game.fresh_driver_code(self.exe, stamp), "[4,643,0]")
        self.assertEqual(path.read_bytes(), data)
        for invalid in (data[:-2], data + b" extra", b"x" * 4096 + data):
            path.write_bytes(invalid)
            self.assertIsNone(game.fresh_driver_code(self.exe, 0))
        path.unlink()
        os.mkfifo(path)
        self.assertIsNone(game.fresh_driver_code(self.exe, 0))
        path.unlink()
        elsewhere = self.root / "other"
        elsewhere.write_bytes(data)
        path.symlink_to(elsewhere)
        self.assertIsNone(game.fresh_driver_code(self.exe, 0))

    def test_failed_direct_launch_without_wine_status(self):
        path = self.exe.with_name("driverError.log")
        path.write_bytes(b"initDriver Failed: Error [4,1114,0].")
        os.utime(path, ns=(100, 100))
        with self.assertRaises(game.subprocess.CalledProcessError):
            game.launch("game", dict(wine="/bin/false", game=str(self.exe)))
        with patch("game.time.time_ns", side_effect=[99, 101]):
            with self.assertRaisesRegex(game.ProtectionDriverError, "4,1114,0"):
                game.launch("game", dict(wine="/bin/false", game=str(self.exe)))

    def test_frame_cap_and_wine_wait(self):
        dll = self.root / "drive_c/windows/system32/d3d11.dll"
        dll.parent.mkdir(parents=True)
        dll.touch()
        dll.with_name("dxgi.dll").touch()
        (self.root / ".yaagl-dxvk").touch()
        with patch("game.PREFIX", self.root), patch("game.subprocess.run") as run, \
                patch("game.wait_for_wine") as wait:
            game.launch("game", dict(wine="/bin/true", game=str(self.exe), dxvk=True, fps="60"))
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["DXVK_FRAME_RATE"], "60")
            wait.assert_called_once_with(env)

    @patch("game.wait_for_wine")
    def test_official_entry(self, wait):
        hub = self.root / "HoYoPlay/launcher.exe"
        hub.parent.mkdir()
        hub.touch()
        other = self.root / "launcher.exe"
        other.touch()
        self.assertEqual(game.discover(self.root)[game.HUB], [str(hub)])
        game.launch("hub", dict(wine="/bin/echo", hub=str(hub)))
        wait.assert_called_once()
        with self.assertRaises(ValueError):
            game.launch("hub", dict(wine="/bin/echo", hub=str(other)))

    def test_hub_inherits_graphics_settings(self):
        hub = self.root / "HoYoPlay/launcher.exe"
        hub.parent.mkdir()
        hub.touch()
        dlls = self.root / "drive_c/windows/system32"
        dlls.mkdir(parents=True)
        for dll in ("d3d11.dll", "dxgi.dll"):
            (dlls / dll).touch()
        (self.root / ".yaagl-dxvk").touch()
        with patch("game.PREFIX", self.root), patch("game.run_process") as run:
            game.launch("hub", dict(wine="/bin/true", hub=str(hub), dxvk=True,
                                    gpu="a" * 32, fps="30"))
            _, _, cmd, env, cwd = run.call_args.args
            self.assertEqual(cmd, ["/bin/true", str(hub), "--disable-gpu"])
            self.assertEqual(env["DXVK_FILTER_DEVICE_UUID"], "a" * 32)
            self.assertEqual(env["DXVK_FRAME_RATE"], "30")
            self.assertEqual(cwd, hub.parent)

    def test_hub_applies_and_restores_game_display_in_wow64(self):
        hub = self.root / game.HUB
        hub.touch()
        settings = dict(wine="/bin/true", hub=str(hub), wow64=True,
                        size="1920x1080", fullscreen=False)
        with patch("session.Registry") as registry, patch("game.wait_for_wine"), \
                patch("game.run_process") as run:
            registry.return_value.read.return_value = None
            game.launch("hub", settings)
            _, _, cmd, env, _ = run.call_args.args
            self.assertEqual(cmd, ["/bin/true", str(hub), "--disable-gpu"])
            self.assertEqual(env["WINEARCH"], "wow64")
            self.assertEqual([call.args[1] for call in registry.return_value.write.call_args_list],
                             [1920, 1080, 0, None, None, None])
            with self.assertRaisesRegex(ValueError, "WIDTHxHEIGHT"):
                game.launch("hub", dict(settings, size="1920x"))
            run.assert_called_once()

    def test_live_errors_ignore_history_and_survive_rotation(self):
        log = self.root / "wine.log"
        missing = b"Library WDFLDR.SYS (needed by HoYoKProtect.sys) not found\n"
        log.write_bytes(missing)
        monitor = game.LaunchMonitor(log)
        self.assertIsNone(monitor.poll())
        with log.open("ab") as stream:
            stream.write(missing[:20])
            stream.flush()
            self.assertIsNone(monitor.poll())
            stream.write(missing[20:])
        self.assertEqual(monitor.poll(), "WDFLDR.SYS")
        self.assertIsNone(monitor.poll())
        self.assertEqual(log.read_bytes(), missing * 2)
        with log.open("ab") as stream:
            stream.write(b"ZwLoadDriver failed for HoYoProtect: c0000142\n")
        self.assertIsNone(monitor.poll())
        log.rename(self.root / "previous")
        log.write_bytes(b"ZwLoadDriver failed for HoYoProtect: c0000355\n")
        self.assertEqual(monitor.poll(), "HoYoProtect (0xC0000355)")

    def test_live_errors_do_not_blame_missing_library_for_other_failures(self):
        log = self.root / "wine.log"
        monitor = game.LaunchMonitor(log)
        self.assertIsNone(monitor.poll())
        log.write_bytes(b"ZwLoadDriver failed for another service\n" * 4)
        self.assertIsNone(monitor.poll())
        log.write_bytes(b"ZwLoadDriver failed for HoYoProtect: c0000355\n")
        self.assertEqual(monitor.poll(), "HoYoProtect (0xC0000355)")
