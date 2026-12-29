# Run: python3 -I tests/test_view_memory.py   (Kodi and the add-on modules navigation.py imports are stubbed)
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

settings, labels, props = {}, {}, {}


class Window(object):
    def __init__(self, _id):
        pass

    def getProperty(self, k):
        return props.get(k, "")

    def setProperty(self, k, v):
        props[k] = v


def stub(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


kodi = stub("kodi_six")
kodi.xbmc = stub("kodi_six.xbmc", getInfoLabel=lambda k: labels.get(k, ""))
kodi.xbmcgui = stub("kodi_six.xbmcgui", Window=Window)
kodi.xbmcplugin = stub("kodi_six.xbmcplugin")
stub("kodi_six.utils", py2_decode=lambda s: s)
stub("elementum")
stub("elementum.kodiutils", restart_signal=None)
stub("elementum.logger", log=types.SimpleNamespace(debug=print))
stub("elementum.config", ELEMENTUMD_HOST="")
stub("elementum.addon", ADDON=types.SimpleNamespace(getSetting=lambda k: settings.get(k, "")), ADDON_ID="plugin.video.elementum", ADDON_PATH="")
stub("elementum.infotag_helper", InfoTagHelper=None)
stub("elementum.osarch", PLATFORM={})
stub("elementum.unicode", to_unicode=None)
stub("elementum.util", current_view=lambda: view[0], notify=None, getLocalizedString=None, getLocalizedLabel=None,
     getLocalizedText=None, interface_language=None, json=None)
view = ["500"]

sys.argv[1:] = ["1", ""]  # the plugin handle Kodi passes
spec = importlib.util.spec_from_file_location("navigation", os.path.join(HERE, "..", "resources", "site-packages", "elementum", "navigation.py"))
nav = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nav)


class ViewMemory(unittest.TestCase):
    def setUp(self):
        settings.clear()
        labels.clear()
        props.clear()
        view[0] = "500"

    def on(self, path, content):
        labels.update({"Container.FolderPath": path, "Container.Content": content})

    def test_remembers_view_of_elementum_listing(self):
        self.on("plugin://plugin.video.elementum/movies/popular?page=2", "movies")
        nav.remember_view()
        self.assertEqual(props, {"elementum.view.movies": "500"})

    def test_ignores_other_containers_and_menus(self):
        self.on("plugin://plugin.video.other/movies", "movies")
        nav.remember_view()
        self.on("plugin://plugin.video.elementum/movies/", "")
        nav.remember_view()
        self.assertEqual(props, {})

    def test_configured_view_wins(self):
        settings.update({"viewmode_movies": "54"})
        self.on("plugin://plugin.video.elementum/movies/popular", "movies")
        nav.remember_view()
        self.assertEqual(props, {})
        self.assertEqual(nav.configured_view("movies"), "54")
        settings.update({"viewmode_global_enabled": "true", "viewmode_global_id": "52"})
        self.assertEqual(nav.configured_view("movies"), "52")

    def test_unset_view(self):
        settings.update({"viewmode_movies": "0"})
        self.assertEqual(nav.configured_view("movies"), "")
        self.assertEqual(nav.configured_view("tvshows"), "")

    def test_unknown_view_keeps_remembered(self):
        props["elementum.view.movies"] = "500"
        view[0] = None
        self.on("plugin://plugin.video.elementum/movies/popular", "movies")
        nav.remember_view()
        self.assertEqual(props, {"elementum.view.movies": "500"})


class DirectoryLifecycle(unittest.TestCase):
    def test_playback_records_original_folder(self):
        from unittest.mock import patch
        events = []
        origin = "plugin://plugin.video.elementum/show/1/episodes"
        with patch.object(nav, "_directory_event", side_effect=lambda *args: events.append(args)), \
                patch.object(nav.xbmc, "getInfoLabel", return_value=origin), \
                patch.object(nav, "_run", return_value=nav._PLAYBACK_RESOLVED):
            nav.run()
        self.assertEqual(events[1], ("DirectoryFinished", events[0][1], origin))

    def test_error_releases_load(self):
        from unittest.mock import patch
        events = []
        with patch.object(nav, "_directory_event", side_effect=lambda *args: events.append(args)), \
                patch.object(nav, "_run", side_effect=ValueError("broken listing")):
            with self.assertRaises(ValueError):
                nav.run()
        self.assertEqual([event[0] for event in events], ["DirectoryStarted", "DirectoryFinished"])
        self.assertEqual(events[0][1], events[1][1])


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])  # sys.argv now holds the plugin handle
