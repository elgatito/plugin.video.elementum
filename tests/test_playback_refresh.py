"""Characterize the add-on side of the playback Refresh RPC without Kodi."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import threading
import json
import socket
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def addon(monkeypatch):
    modules = (
        "kodi_six kodi_six.utils six six.moves "
        "elementum elementum.addon elementum.logger elementum.config elementum.osarch elementum.settings_file "
        "elementum.util elementum.overlay elementum.dialog_select elementum.dialog_insert "
        "elementum.kodiutils elementum.unicode"
    )
    for name in modules.split():
        monkeypatch.setitem(sys.modules, name, MagicMock())
    xbmc = sys.modules["kodi_six"].xbmc
    path = Path(__file__).resolve().parents[1] / "resources/site-packages/elementum/rpc.py"
    monkeypatch.syspath_prepend(str(path.parents[1]))
    spec = spec_from_file_location("playback_rpc", path)
    rpc = module_from_spec(spec)
    spec.loader.exec_module(rpc)
    xbmc.getInfoLabel.return_value = "plugin://plugin.video.elementum/show/1/episodes"
    xbmc.getCondVisibility.return_value = False
    return rpc, xbmc, rpc.ElementumRPCServer(None)


def test_refresh_dispatches_when_idle(addon):
    _, xbmc, server = addon
    server.Refresh()
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


def test_refresh_skips_busy_window_after_timeout(addon, monkeypatch):
    rpc, xbmc, server = addon
    monkeypatch.setattr(rpc, "time", MagicMock())
    xbmc.getCondVisibility.return_value = True
    server.Refresh()
    xbmc.executebuiltin.assert_not_called()


def settle(rpc):
    for _ in range(4):
        rpc.playback_refresh.poll()


def test_idle_coalesces_across_connections(addon):
    rpc, xbmc, server = addon
    server.RefreshAfterPlayback()
    rpc.ElementumRPCServer(None).RefreshAfterPlayback()
    xbmc.executebuiltin.assert_not_called()
    settle(rpc)
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


def test_overlapping_loads_and_stabilization(addon):
    rpc, xbmc, server = addon
    server.DirectoryStarted("one")
    server.RefreshAfterPlayback()
    server.DirectoryStarted("two")
    server.DirectoryFinished("one")
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()
    server.DirectoryFinished("two")
    rpc.playback_refresh.poll()
    xbmc.executebuiltin.assert_not_called()
    settle(rpc)
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


@pytest.mark.parametrize("condition", [
    "Window.IsActive(busydialog)", "Window.IsActive(busydialognocancel)",
    "Container.IsUpdating", "Player.HasMedia", "Window.IsActive(fullscreenvideo)",
])
def test_wait_for_kodi(addon, condition):
    rpc, xbmc, server = addon
    server.RefreshAfterPlayback()
    xbmc.getCondVisibility.side_effect = lambda name: name == condition
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()
    xbmc.getCondVisibility.side_effect = None
    settle(rpc)
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


def test_navigation_cancels_pending_refresh(addon):
    rpc, xbmc, server = addon
    server.RefreshAfterPlayback()
    old = xbmc.getInfoLabel.return_value
    xbmc.getInfoLabel.return_value = old + "/other"
    settle(rpc)
    xbmc.getInfoLabel.return_value = old
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()


def test_no_unrelated_folder(addon):
    rpc, xbmc, server = addon
    xbmc.getInfoLabel.return_value = "plugin://another.addon/"
    server.RefreshAfterPlayback()
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()


def test_abandoned_load_expires_without_late_refresh(addon, monkeypatch):
    rpc, xbmc, server = addon
    clock = [0]
    monkeypatch.setattr(rpc.playback_refresh, "clock", lambda: clock[0])
    server.DirectoryStarted("aborted")
    server.RefreshAfterPlayback()
    clock[0] += 600
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()
    server.RefreshAfterPlayback()
    settle(rpc)
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


def test_fullscreen_return_uses_playback_folder(addon):
    rpc, xbmc, server = addon
    original = xbmc.getInfoLabel.return_value
    server.DirectoryStarted("play")
    server.DirectoryFinished("play", original)
    xbmc.getInfoLabel.return_value = ""
    server.RefreshAfterPlayback()
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()
    xbmc.getInfoLabel.return_value = original
    settle(rpc)
    xbmc.executebuiltin.assert_called_once_with("Container.Refresh")


def test_changed_folder_before_rpc(addon):
    rpc, xbmc, server = addon
    server.DirectoryStarted("play")
    server.DirectoryFinished("play", xbmc.getInfoLabel.return_value)
    xbmc.getInfoLabel.return_value += "/other"
    server.RefreshAfterPlayback()
    settle(rpc)
    xbmc.executebuiltin.assert_not_called()


def test_service_rpc_over_loopback(addon, monkeypatch):
    rpc, xbmc, _ = addon
    monkeypatch.setitem(rpc.bjsonrpc.bjsonrpc_options, "threaded", True)
    server = rpc.bjsonrpc.createserver(port=0, handler_factory=rpc.ElementumRPCServer)
    address = server.socket.getsockname()
    # Use the real navigation-side client in a separate module, as in Kodi.
    monkeypatch.setitem(sys.modules, "elementum.infotag_helper", MagicMock())
    monkeypatch.setattr(sys, "argv", ["plugin://plugin.video.elementum/", "1", ""])
    sys.modules["elementum.config"].JSONRPC_EXT_PORT = address[1]
    sys.modules["elementum.addon"].ADDON.getSetting.return_value = "0.0.0.0"
    sys.modules["elementum.util"].json = json
    spec = spec_from_file_location("navigation_rpc", Path(rpc.__file__).with_name("navigation.py"))
    nav = module_from_spec(spec)
    spec.loader.exec_module(nav)
    stop = threading.Event()

    class Monitor:
        abortRequested = stop.is_set

    worker = threading.Thread(target=server.serve, args=(Monitor(),), daemon=True)
    worker.start()

    def call(method, *args):
        with socket.create_connection(address, timeout=2) as conn:
            conn.sendall((json.dumps(dict(method=method, params=args, id=1)) + "\n").encode())
            with conn.makefile("rb") as stream:
                return json.loads(stream.readline())

    try:
        nav._directory_event("DirectoryStarted", "load")
        assert "load" in rpc.playback_refresh.loads
        assert call("RefreshAfterPlayback")["result"] == ""
        settle(rpc)
        xbmc.executebuiltin.assert_not_called()
        nav._directory_event("DirectoryFinished", "load")
        assert not rpc.playback_refresh.loads
        settle(rpc)
        xbmc.executebuiltin.assert_called_once_with("Container.Refresh")
        assert call("Missing")["error"] == "Unknown method 'Missing'"
    finally:
        stop.set()
        worker.join(timeout=2)
