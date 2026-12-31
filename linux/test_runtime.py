import os
import unittest
from unittest.mock import patch
import runtime as r


class Runtime(unittest.TestCase):
    def test_isolation(self):
        before = os.environ.copy()
        env = r.environment("/bin/true", True, "a"*32)
        self.assertEqual(env["WINEPREFIX"], str(r.PREFIX))
        self.assertEqual(env["DXVK_FILTER_DEVICE_UUID"], "a"*32)
        self.assertEqual(before, dict(os.environ))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            r.environment("/bin/true", True, "0")

    def test_wow64_is_profile_opt_in(self):
        with patch.dict(os.environ, WINEARCH="win32"):
            self.assertEqual(r.environment("/bin/true")["WINEARCH"], "win64")
            self.assertEqual(r.environment("/bin/true", wow64=True)["WINEARCH"], "wow64")
            self.assertEqual(os.environ["WINEARCH"], "win32")

    @patch("runtime.probe")
    def test_twins(self, probe):
        probe.side_effect = ["580", "".join(
            f"apiVersion = 1.3.0\ndeviceName = NVIDIA RTX 4090\ndeviceUUID = {n*32}\n"
            for n in "ab")]
        self.assertEqual(len(r.inventory()[0]), 2)
