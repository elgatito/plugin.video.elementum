# Run: python3 -I tests/test_views.py   (a small Kodi that keeps views like the real one)
import os
import sys
import types
import unittest

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "site-packages")
ELEMENTUM = "plugin://plugin.video.elementum"
settings = {}


class Kodi(object):
    """ Shows a new address in view 50, and one it knows in the view it had. A view changes only on the next frame. """

    def __init__(self):
        self.path, self.type, self.view, self.saved, self.commands, self.spinner = "", "", "", {}, [], False

    def open(self, path, content_type="movies"):
        self.path, self.type, self.view = path, content_type, self.saved.get(path, "50")

    def choose(self, view):
        self.view = self.saved[self.path] = view

    def frame(self):
        for command in self.commands:
            self.choose(command[len("Container.SetViewMode("):-1])
        self.commands = []

    def getInfoLabel(self, name):
        return {"Container.FolderPath": self.path, "Container.Property(elementum.view)": self.type, "Container.Viewmode": "View " + self.view}[name]

    def getCondVisibility(self, condition):
        return not self.spinner and condition == "Control.IsVisible(%s)" % self.view

    def executebuiltin(self, command):
        self.commands.append(command)


def stub(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


def current_view():
    return next((v for v in ("50", "51", "55", "500") if kodi.getCondVisibility("Control.IsVisible(%s)" % v)), None)


kodi = None
stub("kodi_six", xbmc=types.SimpleNamespace(**dict((n, lambda *a, n=n: getattr(kodi, n)(*a)) for n in ("getInfoLabel", "getCondVisibility", "executebuiltin"))))
stub("elementum").__path__ = [os.path.join(SITE, "elementum")]
stub("elementum.addon", ADDON=types.SimpleNamespace(getSetting=lambda k: settings.get(k, "")))
stub("elementum.util", current_view=current_view)
from elementum.views import ViewKeeper, configured_view  # noqa: E402


class Views(unittest.TestCase):
    def setUp(self):
        global kodi
        kodi = Kodi()
        settings.clear()
        self.keeper = ViewKeeper()

    def look(self):
        for _ in range(3):
            self.keeper.check()
            kodi.frame()

    def opened(self, path, content_type="movies"):
        kodi.open(ELEMENTUM + path, content_type)
        self.look()
        return kodi.view

    def choose(self, view):
        kodi.choose(view)
        self.look()

    def test_default_view_is_used_everywhere(self):
        self.opened("/a")
        self.opened("/a?page=2")
        self.choose("500")
        settings["viewmode_movies"] = "500"
        self.assertEqual(self.opened("/a"), "500")  # Kodi shows its copy, the plugin does not run
        self.assertEqual(self.opened("/b"), "500")
        self.choose("51")  # only for this list
        self.assertEqual(self.opened("/a?page=2"), "500")
        self.assertEqual(self.opened("/b"), "500")

    def test_view_is_kept_without_a_default(self):
        self.assertEqual(self.opened("/a"), "50")
        self.choose("500")
        self.assertEqual(self.opened("/a?page=2"), "500")
        self.choose("51")
        self.assertEqual(self.opened("/a"), "51")
        self.assertEqual(self.opened("/shows", "tvshows"), "50")  # each type has its own
        self.assertEqual(self.opened("/b"), "51")

    def test_first_list_decides_until_the_user_does(self):
        kodi.saved[ELEMENTUM + "/a"] = "55"
        self.assertEqual(self.opened("/a"), "55")
        self.assertEqual(self.opened("/b"), "55")

    def test_view_chosen_before_the_spinner(self):
        self.opened("/a")
        kodi.choose("500")
        kodi.spinner = True
        self.look()
        self.assertEqual(self.keeper.seen, {"movies": "50"})  # nothing can be told now
        kodi.spinner = False
        self.look()
        self.assertEqual(self.keeper.seen, {"movies": "500"})

    def test_view_before_kodi_switched_is_no_choice(self):
        self.opened("/a")
        self.choose("500")
        kodi.open(ELEMENTUM + "/b")
        self.keeper.check()
        self.keeper.check()  # still 50, SetViewMode waits for the next frame
        self.assertEqual(self.keeper.seen, {"movies": "500"})

    def test_list_changes_during_the_check(self):
        self.opened("/a")
        self.choose("500")
        label = kodi.getInfoLabel

        def changing(name):
            if name == "Container.Viewmode":  # the check has read the address already
                kodi.open(ELEMENTUM + "/b")
            return label(name)
        kodi.getInfoLabel = changing
        self.keeper.check()
        kodi.getInfoLabel = label
        self.look()
        self.assertEqual(kodi.view, "500")

    def test_other_lists_are_left_alone(self):
        settings["viewmode_movies"] = "500"
        kodi.open("plugin://plugin.video.other/movies", "")
        self.look()
        self.assertEqual((kodi.view, self.keeper.seen), ("50", {}))

    def test_configured_view(self):
        self.assertEqual(configured_view("movies"), "")
        settings["viewmode_movies"] = "0"
        self.assertEqual(configured_view("movies"), "")
        settings["viewmode_movies"] = "54"
        self.assertEqual(configured_view("movies"), "54")
        settings.update({"viewmode_global_enabled": "true", "viewmode_global_id": "52"})
        self.assertEqual(configured_view("movies"), "52")


if __name__ == "__main__":
    unittest.main()
