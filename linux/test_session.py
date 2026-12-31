import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import session as s


class Session(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.journal = self.data / "display-backup.json"
        mock = patch("session.Registry")
        self.addCleanup(mock.stop)
        self.reg = mock.start().return_value
        self.values = {s.WIDTH: 1920, s.HDR: 0}
        self.reg.read.side_effect = self.values.get
        self.reg.write.side_effect = self.write

    def write(self, name, value):
        if value is None:
            self.values.pop(name, None)
        else:
            self.values[name] = value

    def test_hub_fonts_preserve_existing_files_and_clean_up_after_failure(self):
        fonts = self.data / "drive_c/windows/Fonts"
        fonts.mkdir(parents=True)
        (fonts / "Arial.ttf").write_text("existing")
        share = self.data / "runner/share"
        (share / "default_pfx").mkdir(parents=True)
        (share / "fonts").mkdir()
        (share / "wine/fonts").mkdir(parents=True)
        for name in ("fonts/arial.ttf", "fonts/msyhbd.ttf", "wine/fonts/symbol.ttf", "fonts/test.dll"):
            (share / name).touch()
        with self.assertRaises(InterruptedError):
            with s.launcher_resources(self.data, self.data / "runner/bin/wine"):
                self.assertEqual(len(list(fonts.iterdir())), 3)
                self.assertTrue((fonts / "msyhbd.ttf").samefile(share / "fonts/msyhbd.ttf"))
                (fonts / "symbol.ttf").unlink()
                (fonts / "symbol.ttf").write_text("replacement")
                raise InterruptedError
        self.assertFalse((fonts / "msyhbd.ttf").is_symlink())
        self.assertEqual((fonts / "symbol.ttf").read_text(), "replacement")
        self.assertEqual((fonts / "Arial.ttf").read_text(), "existing")

        fonts.rename(fonts.with_name("elsewhere"))
        fonts.symlink_to(fonts.with_name("elsewhere"))
        with s.launcher_resources(self.data, self.data / "runner/bin/wine"):
            self.assertFalse((fonts / "msyhbd.ttf").is_symlink())

    def test_exception_restores_original_and_missing_values(self):
        before = self.values.copy()
        with self.assertRaises(InterruptedError):
            with s.session(self.data, {}, dict(size="1280x720", hdr=True, fullscreen=False)):
                self.assertEqual(self.values, {s.WIDTH: 1280, s.HEIGHT: 720, s.FULL: 0, s.HDR: 1})
                raise InterruptedError
        self.assertEqual(self.values, before)
        self.assertFalse(self.journal.exists())

    def test_bundled_graphics_dependencies_match_architecture(self):
        wine = self.data / "runner/bin/wine"
        template = wine.parent.parent / "share/default_pfx/drive_c/windows"
        windows = self.data / "drive_c/windows"
        for directory in ("system32", "syswow64"):
            (windows / directory).mkdir(parents=True)
            (template / directory).mkdir(parents=True)
            for name in (*s.VKD3D_LIBRARIES, "dxgi.dll", "other.dll"):
                (template / directory / name).write_text(directory)
        original = windows / "system32/LIBVKD3D-1.DLL"
        original.write_text("installed")
        outside = self.data / "outside"
        outside.touch()
        link = template / "syswow64/libvkd3d-shader-1.dll"
        link.unlink()
        link.symlink_to(outside)
        with s.launcher_resources(self.data, wine):
            for directory in ("system32", "syswow64"):
                folder = windows / directory
                self.assertEqual((folder / "libvkd3d-utils-1.dll").read_text(), directory)
                self.assertFalse((folder / "dxgi.dll").exists())
                self.assertFalse((folder / "other.dll").exists())
            self.assertFalse((windows / "system32/libvkd3d-1.dll").exists())
            self.assertFalse((windows / "syswow64/libvkd3d-shader-1.dll").exists())
        self.assertEqual(list(windows.glob("*/*")), [original])
        self.assertEqual(original.read_text(), "installed")

    def test_recovery_and_lock(self):
        self.journal.write_text(json.dumps({s.WIDTH: 2560}))
        with s.session(self.data, {}, {}):
            self.assertEqual(self.values[s.WIDTH], 2560)
            with self.assertRaises(RuntimeError):
                with s.session(self.data, {}, {}):
                    self.fail("Concurrent launch should fail")

    def test_partial_application(self):
        def fail_once(name, value):
            if name == s.HEIGHT and value == 720:
                raise subprocess.CalledProcessError(1, "reg")
            self.write(name, value)
        self.reg.write.side_effect = fail_once
        before = self.values.copy()
        with self.assertRaises(subprocess.CalledProcessError):
            with s.session(self.data, {}, dict(size="1280x720")):
                self.fail("Launch should not run")
        self.assertEqual(self.values, before)

    def test_failed_restore_keeps_backup(self):
        with self.assertRaises(RuntimeError), self.assertLogs(level="ERROR"):
            with s.session(self.data, {}, dict(hdr=True)):
                self.reg.write.side_effect = OSError("test")
        self.assertEqual(json.loads(self.journal.read_text()), {s.HDR: 0})

    def test_flush_before_deleting_backup_and_retry_on_timeout(self):
        before = self.values.copy()

        def busy():
            self.assertEqual(self.values, before)
            self.assertTrue(self.journal.exists())
            raise RuntimeError("still busy")

        self.reg.flush.side_effect = busy
        with self.assertRaisesRegex(RuntimeError, "still busy"):
            with s.session(self.data, {}, dict(hdr=True)):
                pass
        self.assertTrue(self.journal.exists())
        self.reg.flush.side_effect = None
        with s.session(self.data, {}, {}):
            self.assertFalse(self.journal.exists())
        self.assertEqual(self.reg.flush.call_count, 2)


class RegistryFlush(unittest.TestCase):
    @patch("session.wait_for_wine", side_effect=subprocess.TimeoutExpired("wineserver", 15))
    def test_timeout_is_bounded(self, wait):
        registry = s.Registry({"WINE": "/runner/wine"})
        with self.assertRaisesRegex(RuntimeError, "recovery file"):
            registry.flush()
        wait.assert_called_once_with(registry.env, timeout=15)
