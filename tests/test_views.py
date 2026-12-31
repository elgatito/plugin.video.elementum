# Run: python3 -I tests/test_views.py   (a small Kodi that keeps views like the real one)
import os
import sqlite3
import sys
import tempfile
import types
import unittest

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "site-packages")
ELEMENTUM = "plugin://plugin.video.elementum"
settings = {}


class Kodi(object):
    """ Shows a new address in view 50, and one it knows in the view it had. A view changes only on the next frame. """
    window = 10025

    def __init__(self):
        self.path, self.type, self.view, self.saved, self.commands, self.spinner = "", "", "", {}, [], False
        self.props, self.sort, self.refreshed = {}, "Default", 0

    def open(self, path, content_type="movies"):
        self.path, self.type, self.view = path, content_type, self.saved.get(path, "50")

    def choose(self, view):
        self.view = self.saved[self.path] = view

    def frame(self):
        for command in self.commands:
            if command == "Container.Refresh":
                self.refreshed += 1
                continue
            self.choose(command[len("Container.SetViewMode("):-1])
        self.commands = []

    def getInfoLabel(self, name):
        return {"Container.FolderPath": self.path, "Container.Property(elementum.view)": self.type, "Container.Viewmode": "View " + self.view,
                "Container.SortMethod": self.sort}[name]

    def getCondVisibility(self, condition):
        return not self.spinner and condition == "Control.IsVisible(%s)" % self.view

    def getLocalizedString(self, number):
        return {571: "Default"}[number]

    def executebuiltin(self, command):
        self.commands.append(command)

    def getSkinDir(self):
        return "skin.test"

    def getProperty(self, name):
        return self.props.get(name, "")

    def setProperty(self, name, value):
        self.props[name] = value


def stub(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


def current_view():
    return next((v for v in ("50", "51", "55", "500") if kodi.getCondVisibility("Control.IsVisible(%s)" % v)), None)


kodi = None
database = ""
logged = []
stub("kodi_six", xbmc=types.SimpleNamespace(**dict((n, lambda *a, n=n: getattr(kodi, n)(*a)) for n in ("getInfoLabel", "getCondVisibility", "executebuiltin", "getSkinDir", "getLocalizedString"))),
     xbmcgui=types.SimpleNamespace(Window=lambda _id: kodi, getCurrentWindowId=lambda: kodi.window))
stub("elementum").__path__ = [os.path.join(SITE, "elementum")]
stub("elementum.addon", ADDON=types.SimpleNamespace(getSetting=lambda k: settings.get(k, "")))
stub("elementum.logger", log=types.SimpleNamespace(debug=lambda m: logged.append(m)))
stub("elementum.util", current_view=current_view, translatePath=lambda p: p.replace("special://database", database))
from elementum.views import ViewKeeper, configured_view, save_view  # noqa: E402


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
        self.assertEqual(kodi.props, {"elementum.view.movies": "50"})  # nothing can be told now
        kodi.spinner = False
        self.look()
        self.assertEqual(kodi.props, {"elementum.view.movies": "500"})

    def test_view_before_kodi_switched_is_no_choice(self):
        self.opened("/a")
        self.choose("500")
        kodi.open(ELEMENTUM + "/b")
        self.keeper.check()
        self.keeper.check()  # still 50, SetViewMode waits for the next frame
        self.assertEqual(kodi.props, {"elementum.view.movies": "500"})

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
        self.assertEqual((kodi.view, kodi.props), ("50", {}))

    def sorted_by(self, method):
        kodi.sort = method
        self.look()
        return kodi.refreshed

    def test_default_sorting_reloads_the_list(self):
        self.opened("/a")
        self.assertEqual(self.sorted_by("Date"), 0)
        self.assertEqual(self.sorted_by(""), 0)  # nothing can be told now
        self.assertEqual(self.sorted_by("Default"), 1)
        self.assertEqual(self.sorted_by("Default"), 1)  # once is enough
        self.assertEqual(self.sorted_by("Name"), 1)
        self.assertEqual(self.sorted_by("Default"), 2)

    def test_opening_a_list_is_no_choice_of_sorting(self):
        self.opened("/a")
        self.sorted_by("Date")
        kodi.sort = "Default"  # as Kodi saved it for the other list
        self.opened("/b")
        self.assertEqual(kodi.refreshed, 0)

    def test_configured_view(self):
        self.assertEqual(configured_view("movies"), "")
        settings["viewmode_movies"] = "0"
        self.assertEqual(configured_view("movies"), "")
        settings["viewmode_movies"] = "54"
        self.assertEqual(configured_view("movies"), "54")
        settings.update({"viewmode_global_enabled": "true", "viewmode_global_id": "52"})
        self.assertEqual(configured_view("movies"), "52")


class SaveView(unittest.TestCase):
    """ The database is made like Kodi's (ViewDatabase.cpp) """

    def setUp(self):
        global kodi, database
        kodi = Kodi()
        settings.clear()
        del logged[:]
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        database = folder.name
        self.db = sqlite3.connect(os.path.join(database, "ViewModes6.db"))
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE view (idView integer primary key,window integer,path text,viewMode integer,sortMethod integer,sortOrder integer,sortAttributes integer,skin text)")
        self.add("/old", 6 << 16 | 500, "skin.other")
        self.add("/a", 2 << 16 | 500)
        self.add("/b", 1 << 16 | 50, sort=14)
        kodi.props["elementum.view.movies"] = "500"

    def add(self, path, mode, skin="skin.test", sort=0):
        with self.db:
            self.db.execute("INSERT INTO view VALUES (NULL, 10025, ?, ?, ?, 1, 0, ?)", (ELEMENTUM + path + "/", mode, sort, skin))

    def rows(self, path):
        return self.db.execute("SELECT window, viewMode, sortMethod, sortOrder, sortAttributes, skin FROM view WHERE path = ?", (ELEMENTUM + path,)).fetchall()

    def test_new_address(self):
        save_view("movies", ELEMENTUM + "/a", "?page=2")
        self.assertEqual(self.rows("/a/?page=2"), [(10025, 2 << 16 | 500, 0, 1, 0, "skin.test")])
        save_view("movies", ELEMENTUM + "/", "")
        self.assertEqual(len(self.rows("/")), 1)
        self.assertEqual(logged, [])

    def test_known_address_keeps_its_sorting(self):
        save_view("movies", ELEMENTUM + "/b", "")
        self.assertEqual(self.rows("/b/"), [(10025, 2 << 16 | 500, 14, 1, 0, "skin.test")])

    def test_default_view_wins(self):
        settings["viewmode_movies"] = "50"
        save_view("movies", ELEMENTUM + "/c", "")
        self.assertEqual(self.rows("/c/")[0][1], 1 << 16 | 50)

    def test_refreshed_list_keeps_its_view(self):
        kodi.open(ELEMENTUM + "/b")
        save_view("movies", ELEMENTUM + "/b", "")
        self.assertEqual(self.rows("/b/")[0][1], 1 << 16 | 50)

    def test_nothing_to_save(self):
        save_view("tvshows", ELEMENTUM + "/c", "")  # no view yet
        settings["viewmode_movies"] = "55"  # no list had it, so its kind is unknown
        save_view("movies", ELEMENTUM + "/c", "")
        settings.clear()
        kodi.window = 10000  # a widget
        save_view("movies", ELEMENTUM + "/c", "")
        self.assertEqual((self.rows("/c/"), logged), ([], []))

    def test_no_database(self):
        global database
        database = os.path.join(database, "missing")
        save_view("movies", ELEMENTUM + "/c", "")
        self.assertEqual((os.path.exists(database), logged), (False, []))

    def test_locked_database_does_not_stop_the_list(self):
        self.db.execute("BEGIN EXCLUSIVE")
        save_view("movies", ELEMENTUM + "/c", "")
        self.db.rollback()
        self.assertEqual((self.rows("/c/"), len(logged)), ([], 1))


if __name__ == "__main__":
    unittest.main()
