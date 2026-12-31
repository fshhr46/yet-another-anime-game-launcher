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

    def test_exception_restores_original_and_missing_values(self):
        before = self.values.copy()
        with self.assertRaises(InterruptedError):
            with s.session(self.data, {}, dict(size="1280x720", hdr=True, fullscreen=False)):
                self.assertEqual(self.values, {s.WIDTH: 1280, s.HEIGHT: 720, s.FULL: 0, s.HDR: 1})
                raise InterruptedError
        self.assertEqual(self.values, before)
        self.assertFalse(self.journal.exists())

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
