# Run: python3 -I tests/test_osarch.py
import os
import platform
import sys
import types
import unittest
from unittest import mock

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "site-packages")


def detect(machine, bits, condition="system.platform.android", setting="Auto"):
    """ Runs osarch.py as Kodi of the given bitness would, with the test libraries failing to load """
    xbmc = types.SimpleNamespace(getInfoLabel=lambda name: "21.2 (21.2.0)", getCondVisibility=lambda name: name == condition)
    modules = {
        "kodi_six": types.SimpleNamespace(xbmc=xbmc),
        "elementum": types.ModuleType("elementum"),
        "elementum.addon": types.SimpleNamespace(ADDON=types.SimpleNamespace(getSetting=lambda name: setting)),
        "elementum.logger": types.SimpleNamespace(log=mock.Mock()),
        "platform_detect": types.ModuleType("platform_detect"),
        "platform_detect.platform": types.SimpleNamespace(detect_platform=lambda: None),
    }
    scope = {"__name__": "elementum.osarch"}
    with open(os.path.join(SITE, "elementum", "osarch.py")) as f:
        code = f.read()
    with mock.patch.dict(sys.modules, modules), mock.patch.object(platform, "machine", lambda: machine), mock.patch.object(sys, "maxsize", 2 ** (bits - 1) - 1):
        exec(code, scope)
    return "%(os)s_%(arch)s" % scope["PLATFORM"]


class OsArch(unittest.TestCase):
    def test_android_follows_bitness_of_kodi(self):
        for machine, bits, expected in [
            ("armv8l", 64, "android_arm64"),  # #1232
            ("aarch64", 64, "android_arm64"),
            ("armv8l", 32, "android_arm"),
            ("aarch64", 32, "android_arm"),
            ("armv7l", 32, "android_arm"),
            ("x86_64", 64, "android_x64"),
            ("i686", 32, "android_x86"),
        ]:
            self.assertEqual(detect(machine, bits), expected, (machine, bits))

    def test_platform_chosen_in_settings(self):
        for chosen in ("android_arm64", "linux_armv7", "linux_armv7_softfp"):
            self.assertEqual(detect("x86_64", 64, "", chosen), chosen)


if __name__ == "__main__":
    unittest.main()
