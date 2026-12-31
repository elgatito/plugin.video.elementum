# Run: python3 -I tests/test_release_notes.py
import os
import subprocess
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "release_notes.sh")


def notes(version):
    """ Lines of the release description, None if whatsnew.txt has no such version """
    result = subprocess.run([SCRIPT, version], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    return result.stdout.splitlines() if result.returncode == 0 else None


class ReleaseNotesTest(unittest.TestCase):
    def test_only_the_section_of_the_version(self):
        self.assertEqual(notes("0.1.98"), [
            "- Newer Go version is used.",
            "- Fixed issue with adding multi-file torrent from Web.",
            "- Fixed issue with leaving torrents in libtorrent that are not resolved.",
        ])

    def test_ranges(self):
        self.assertEqual(notes("0.1.110"), notes("0.1.111"))
        self.assertEqual(notes("0.1.80"), notes("0.1.82"))
        self.assertIn("- Added service.lt2http to repository.elementum.", notes("0.1.80"))
        self.assertNotEqual(notes("0.1.9"), notes("0.1.99"))

    def test_kodi_markup_is_removed(self):
        self.assertIn("- This is a big change release, if you encounter a bug, please report it on github.com!", notes("v0.0.29"))

    def test_missing_version(self):
        self.assertIsNone(notes("0.0.28"))


if __name__ == "__main__":
    unittest.main()
