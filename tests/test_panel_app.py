"""Masaüstü panel başlatıcısı (scripts/panel_app.pyw) testleri."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import socket
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_launcher():
    p = ROOT / "scripts" / "panel_app.pyw"
    loader = importlib.machinery.SourceFileLoader("panel_app_mod", str(p))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _OtherHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, fmt, *args):
        pass


class PanelAppLauncherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = _load_launcher()

    def test_panel_endpoint_reads_config_and_env(self):
        with tempfile.TemporaryDirectory() as td:
            r = Path(td)
            (r / "config").mkdir()
            (r / "config" / "settings.toml").write_text("[panel]\nhost = '127.0.0.1'\nport = 8899\n", encoding="utf-8")
            old = os.environ.pop("YBS_PANEL_PORT", None)
            try:
                self.assertEqual(self.app.panel_endpoint(r), ("127.0.0.1", 8899))
                os.environ["YBS_PANEL_PORT"] = "9901"
                self.assertEqual(self.app.panel_endpoint(r), ("127.0.0.1", 9901))
            finally:
                if old is None:
                    os.environ.pop("YBS_PANEL_PORT", None)
                else:
                    os.environ["YBS_PANEL_PORT"] = old

    def test_probe_distinguishes_free_and_other(self):
        port = _free_port()
        self.assertEqual(self.app.probe_panel("127.0.0.1", port, timeout=0.2), "free")
        srv = HTTPServer(("127.0.0.1", port), _OtherHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            self.assertEqual(self.app.probe_panel("127.0.0.1", port, timeout=0.5), "other")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_start_wait_and_stop_real_panel_server(self):
        port = _free_port()
        proc = self.app.start_panel_server(ROOT, "127.0.0.1", port)
        try:
            self.assertTrue(self.app.wait_for_panel("127.0.0.1", port, proc, timeout=6.0))
            self.assertEqual(self.app.probe_panel("127.0.0.1", port, timeout=0.5), "panel")
        finally:
            self.app.stop_server(proc)
        self.assertEqual(self.app.probe_panel("127.0.0.1", port, timeout=0.3), "free")

    def test_icon_and_browser_exist(self):
        self.assertTrue((ROOT / "scripts" / "ybs_panel.ico").is_file())
        self.assertTrue(self.app.find_pythonw(ROOT).is_file())
        self.assertIsNotNone(self.app.find_app_browser())

    def test_main_keeps_server_alive_when_browser_launcher_exits_immediately(self):
        from unittest import mock

        port = _free_port()
        spawned: list = []
        browser_cmds: list = []
        real_popen = self.app.subprocess.Popen

        def _fake_popen(cmd, *args, **kwargs):
            if cmd and str(cmd[0]).endswith("fake_edge.exe"):
                browser_cmds.append(cmd)
                return mock.MagicMock()
            proc = real_popen(cmd, *args, **kwargs)
            spawned.append(proc)
            return proc

        old_port = os.environ.get("YBS_PANEL_PORT")
        os.environ["YBS_PANEL_PORT"] = str(port)
        try:
            with mock.patch.object(self.app, "find_app_browser", return_value=Path("fake_edge.exe")), \
                 mock.patch.object(self.app, "show_error") as mock_err, \
                 mock.patch.object(self.app.subprocess, "Popen", side_effect=_fake_popen):
                rc = self.app.main([])
            self.assertEqual(rc, 0)
            self.assertFalse(mock_err.called)
            self.assertEqual(len(spawned), 1)
            self.assertEqual(len(browser_cmds), 1)
            # Edge hemen dönse bile sunucu ayakta kalmalı
            self.assertEqual(self.app.probe_panel("127.0.0.1", port, timeout=0.5), "panel")
        finally:
            for p in spawned:
                self.app.stop_server(p)
            if old_port is None:
                os.environ.pop("YBS_PANEL_PORT", None)
            else:
                os.environ["YBS_PANEL_PORT"] = old_port


if __name__ == "__main__":
    unittest.main()
