"""Masaüstü panel başlatıcısı (scripts/panel_app.pyw) testleri."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import socket
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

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
                 mock.patch.object(self.app, "start_worker_flow") as mock_worker, \
                 mock.patch.object(self.app.subprocess, "Popen", side_effect=_fake_popen):
                rc = self.app.main([])
            self.assertEqual(rc, 0)
            self.assertFalse(mock_err.called)
            self.assertEqual(mock_worker.call_count, 1)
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


class PanelAppWorkerFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = _load_launcher()

    def _completed(self, payload: dict | str, returncode: int = 0, stderr: str = ""):
        stdout = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        return subprocess.CompletedProcess(args=["python"], returncode=returncode, stdout=stdout, stderr=stderr)

    def _secim(self, rev: int = 1, sha: str = "abc123def456", baslik: str = "ERP Benimseme", soru: str = "KOBİ'lerde ERP nasıl benimsenir?"):
        return {
            "baslik": baslik,
            "arastirma_sorusu": soru,
            "revizyon": rev,
            "sha256": sha,
        }

    def test_plan_sec_confirm_yes_calls_onayla_with_shown_values_and_runs_calistir(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            secim = self._secim(rev=2, sha="deadbeef0011")
            plan_after_sec = {
                "karar": "acilis_onayi_bekliyor",
                "is_var": True,
                "insan_gerekli": True,
                "gerekce": "Onay bekliyor.",
                "hedef_tarih": "2026-12-13",
                "secim": secim,
                "kosu": None,
                "isci_yetkisi": False,
            }
            calls: list[list[str]] = []

            def _fake_run(cmd, **kwargs):
                isci_idx = cmd.index("isci")
                sub = cmd[isci_idx + 1:]
                calls.append(sub)
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "secim_gerekli",
                        "is_var": True,
                        "insan_gerekli": False,
                        "gerekce": "Uygun konu var.",
                        "hedef_tarih": "2026-12-13",
                        "secim": None,
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub == ["--sec", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "secildi", "plan": plan_after_sec})
                if sub[0] == "--onayla":
                    return self._completed({"sonuc": "acildi", "run_id": 7, "gerekce": ""})
                if sub == ["--calistir", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "eleme_bekliyor", "run_id": 7, "gerekce": "Adaylar hazır."})
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True) as mock_confirm, \
                 mock.patch.object(self.app, "show_notification") as mock_notify:
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "eleme_bekliyor")
            mock_confirm.assert_called_once_with("2026-12-13", secim)
            self.assertEqual(calls, [
                ["--plan"],
                ["--sec", "--tarih", "2026-12-13"],
                ["--onayla", "--tarih", "2026-12-13", "--revizyon", "2", "--sha256", "deadbeef0011"],
                ["--calistir", "--tarih", "2026-12-13"],
            ])
            msgs = [c.args[1] for c in mock_notify.call_args_list]
            self.assertEqual(len(msgs), 1)
            self.assertIn("adaylar hazır, kaynak eleme bekliyor (Claude Code oturumu)", msgs[0])

    def test_confirm_no_does_not_call_onayla_or_calistir(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            calls: list[list[str]] = []

            def _fake_run(cmd, **kwargs):
                sub = cmd[cmd.index("isci") + 1:]
                calls.append(sub)
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="aaa111"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                raise AssertionError(f"Hayır sonrası çağrılmamalıydı: {sub}")

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=False) as mock_confirm, \
                 mock.patch.object(self.app, "show_notification") as mock_notify:
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "declined")
            self.assertEqual(mock_confirm.call_count, 1)
            self.assertEqual(calls, [["--plan"]])
            self.assertFalse(mock_notify.called)

    def test_eski_onay_restarts_from_plan_and_shows_new_dialog(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sec1 = self._secim(rev=1, sha="sha_v1", baslik="Eski Konu")
            sec2 = self._secim(rev=2, sha="sha_v2", baslik="Yeni Konu")
            plan_calls = 0
            calls: list[list[str]] = []

            def _fake_run(cmd, **kwargs):
                nonlocal plan_calls
                sub = cmd[cmd.index("isci") + 1:]
                calls.append(sub)
                if sub == ["--plan"]:
                    plan_calls += 1
                    sec = sec1 if plan_calls == 1 else sec2
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": sec,
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub == ["--onayla", "--tarih", "2026-12-13", "--revizyon", "1", "--sha256", "sha_v1"]:
                    return self._completed({"sonuc": "eski_onay", "gerekce": "Seçim değişmiş."}, returncode=1)
                if sub == ["--onayla", "--tarih", "2026-12-13", "--revizyon", "2", "--sha256", "sha_v2"]:
                    return self._completed({"sonuc": "zaten_acik", "run_id": 9, "gerekce": ""})
                if sub == ["--calistir", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "zaten_calisiyor", "gerekce": "Başka işçi çalışıyor."})
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True) as mock_confirm, \
                 mock.patch.object(self.app, "show_notification"):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "zaten_calisiyor")
            self.assertEqual(mock_confirm.call_count, 2)
            self.assertEqual(mock_confirm.call_args_list[0].args, ("2026-12-13", sec1))
            self.assertEqual(mock_confirm.call_args_list[1].args, ("2026-12-13", sec2))
            self.assertEqual(calls, [
                ["--plan"],
                ["--onayla", "--tarih", "2026-12-13", "--revizyon", "1", "--sha256", "sha_v1"],
                ["--plan"],
                ["--onayla", "--tarih", "2026-12-13", "--revizyon", "2", "--sha256", "sha_v2"],
                ["--calistir", "--tarih", "2026-12-13"],
            ])

    def test_timeout_corrupt_json_and_exit2_do_not_block_panel_open(self):
        scenarios = [
            ("timeout", mock.MagicMock(side_effect=subprocess.TimeoutExpired(cmd="isci", timeout=30))),
            ("corrupt_json", mock.MagicMock(return_value=self._completed("{bozuk json", returncode=0))),
            ("exit2", mock.MagicMock(return_value=self._completed({
                "karar": "cakisma",
                "is_var": False,
                "insan_gerekli": True,
                "gerekce": "Seçim ile koşu uyuşmuyor.",
                "hedef_tarih": "2026-12-13",
            }, returncode=2))),
        ]
        for label, run_mock in scenarios:
            with self.subTest(scenario=label), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                threads: list[threading.Thread] = []
                real_start = self.app.start_worker_flow

                def _capture_start(r):
                    t = real_start(r)
                    if t is not None:
                        threads.append(t)
                    return t

                with mock.patch.object(self.app, "repo_root", return_value=root), \
                     mock.patch.object(self.app, "panel_endpoint", return_value=("127.0.0.1", 8765)), \
                     mock.patch.object(self.app, "probe_panel", return_value="panel"), \
                     mock.patch.object(self.app, "find_app_browser", return_value=Path("fake_edge.exe")), \
                     mock.patch.object(self.app.subprocess, "Popen", return_value=mock.MagicMock()) as mock_popen, \
                     mock.patch.object(self.app.subprocess, "run", run_mock), \
                     mock.patch.object(self.app, "show_notification") as mock_notify, \
                     mock.patch.object(self.app, "show_error") as mock_err, \
                     mock.patch.object(self.app, "start_worker_flow", side_effect=_capture_start):
                    rc = self.app.main([])
                    for t in threads:
                        t.join(timeout=5.0)

                self.assertEqual(rc, 0)
                self.assertEqual(mock_popen.call_count, 1)
                self.assertFalse(mock_err.called)
                self.assertTrue(mock_notify.called)
                log_text = self.app.log_file(root).read_text(encoding="utf-8")
                self.assertIn("[isci]", log_text)
                if label == "exit2":
                    self.assertIn("Seçim ile koşu uyuşmuyor.", mock_notify.call_args.args[1])

    def test_already_running_panel_triggers_worker_once(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch.object(self.app, "repo_root", return_value=root), \
                 mock.patch.object(self.app, "panel_endpoint", return_value=("127.0.0.1", 8765)), \
                 mock.patch.object(self.app, "probe_panel", return_value="panel"), \
                 mock.patch.object(self.app, "find_app_browser", return_value=Path("fake_edge.exe")), \
                 mock.patch.object(self.app.subprocess, "Popen", return_value=mock.MagicMock()) as mock_popen, \
                 mock.patch.object(self.app, "start_panel_server") as mock_srv, \
                 mock.patch.object(self.app, "start_worker_flow") as mock_worker:
                rc = self.app.main([])

            self.assertEqual(rc, 0)
            self.assertFalse(mock_srv.called)
            self.assertEqual(mock_popen.call_count, 1)
            mock_worker.assert_called_once_with(root)

    def test_second_launcher_does_not_open_second_confirm_dialog(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            in_dialog = threading.Event()
            release_dialog = threading.Event()
            confirm_count = 0
            count_lock = threading.Lock()

            def _blocking_confirm(tarih, secim):
                nonlocal confirm_count
                with count_lock:
                    confirm_count += 1
                in_dialog.set()
                release_dialog.wait(timeout=5.0)
                return False

            plan_payload = {
                "karar": "acilis_onayi_bekliyor",
                "is_var": True,
                "insan_gerekli": True,
                "gerekce": "Onay bekliyor.",
                "hedef_tarih": "2026-12-13",
                "secim": self._secim(),
                "kosu": None,
                "isci_yetkisi": False,
            }

            with mock.patch.object(self.app.subprocess, "run", return_value=self._completed(plan_payload)), \
                 mock.patch.object(self.app, "confirm_open_run", side_effect=_blocking_confirm), \
                 mock.patch.object(self.app, "show_notification"):
                results: list[str] = []
                t1 = threading.Thread(target=lambda: results.append(self.app.run_worker_flow(root)))
                t1.start()
                self.assertTrue(in_dialog.wait(timeout=5.0))
                res2 = self.app.run_worker_flow(root)
                release_dialog.set()
                t1.join(timeout=5.0)

            self.assertEqual(res2, "already_running")
            self.assertEqual(results, ["declined"])
            self.assertEqual(confirm_count, 1)

    def test_other_plan_decisions_and_dialog_text(self):
        title, text = self.app.format_confirm_dialog("2026-12-13", self._secim(baslik="Yapay Zeka", soru="YBS etkisi nedir?"))
        self.assertEqual(title, "YBS Asistanı — 2026-12-13 konusu")
        self.assertIn("Yapay Zeka", text)
        self.assertIn("YBS etkisi nedir?", text)
        self.assertIn("Sentez/denetim/yayın otomatik yapılmaz.", text)
        self.assertIn("Koşuyu aç ve kaynak elemeye kadar tara", text)
        self.assertIn("Şimdi değil", text)

        cases = [
            ("eleme_bekliyor", "adaylar hazır, kaynak eleme bekliyor"),
            ("acilis_yarim_kaldi", "Koşu açılışı yarım kaldı"),
            ("insan_incelemesinde", "koşu onayınızı/incelemenizi bekliyor"),
            ("uygun_konu_yok", None),
            ("tamamlandi", None),
            ("elle_acilmis_kosu", None),
        ]
        for karar, expected_substr in cases:
            with self.subTest(karar=karar), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                payload = {
                    "karar": karar,
                    "is_var": False,
                    "insan_gerekli": karar in {"eleme_bekliyor", "acilis_yarim_kaldi", "insan_incelemesinde"},
                    "gerekce": "Detay bilgi.",
                    "hedef_tarih": "2026-12-13",
                    "secim": None,
                    "kosu": None,
                    "isci_yetkisi": False,
                }
                with mock.patch.object(self.app.subprocess, "run", return_value=self._completed(payload)), \
                     mock.patch.object(self.app, "confirm_open_run") as mock_confirm, \
                     mock.patch.object(self.app, "show_notification") as mock_notify:
                    self.app.run_worker_flow(root)
                self.assertFalse(mock_confirm.called)
                if expected_substr is None:
                    self.assertFalse(mock_notify.called)
                else:
                    self.assertTrue(mock_notify.called)
                    self.assertIn(expected_substr, mock_notify.call_args.args[1])

    def test_notification_waits_and_cleans_up_on_same_thread_with_peekmessage(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            thread_ids: dict[str, int] = {}
            fake_user32 = mock.MagicMock()

            def _create_win(*args):
                thread_ids["create"] = threading.get_ident()
                return 12345

            def _destroy_win(hwnd):
                thread_ids["destroy"] = threading.get_ident()
                return 1

            peek_returns = iter([1, 0])

            def _peek_msg(*args):
                thread_ids["peek"] = threading.get_ident()
                return next(peek_returns, 0)

            fake_user32.CreateWindowExW.side_effect = _create_win
            fake_user32.DestroyWindow.side_effect = _destroy_win
            fake_user32.PeekMessageW.side_effect = _peek_msg
            fake_user32.LoadIconW.return_value = 67890
            fake_shell32 = mock.MagicMock()

            full_sha = "1234567890ab" + "cdef0123456789ab" * 3 + "cdef"
            seen_szinfo: list[str] = []

            def _fake_notify_icon(msg_id, ptr):
                if msg_id == 0x00:
                    thread_ids["add"] = threading.get_ident()
                    seen_szinfo.append(ptr._obj.szInfo)
                elif msg_id == 0x02:
                    thread_ids["delete"] = threading.get_ident()
                return 1

            fake_shell32.Shell_NotifyIconW.side_effect = _fake_notify_icon

            def _fake_windll(name, **kwargs):
                return fake_user32 if name == "user32" else fake_shell32

            with mock.patch.object(self.app, "NOTIFY_CLEANUP_DELAY", 0.02), \
                 mock.patch.object(self.app.ctypes, "WinDLL", side_effect=_fake_windll), \
                 mock.patch.object(self.app.threading, "Thread") as mock_thread:
                ok = self.app.show_notification("YBS Asistanı", f"Durum {full_sha}", root=root)

            self.assertTrue(ok)
            self.assertFalse(mock_thread.called)
            caller_tid = threading.get_ident()
            self.assertEqual(thread_ids, {
                "create": caller_tid,
                "add": caller_tid,
                "peek": caller_tid,
                "delete": caller_tid,
                "destroy": caller_tid,
            })
            self.assertTrue(fake_user32.TranslateMessage.called)
            self.assertTrue(fake_user32.DispatchMessageW.called)
            nim_calls = [c.args[0] for c in fake_shell32.Shell_NotifyIconW.call_args_list]
            self.assertEqual(nim_calls, [0x00, 0x02])  # NIM_ADD -> NIM_DELETE
            self.assertEqual(seen_szinfo, [f"Durum {full_sha[:12]}"])
            fake_user32.DestroyWindow.assert_called_once_with(12345)

    def test_calistir_zaten_calisiyor_and_is_yok_are_completely_silent(self):
        for sonuc in ("zaten_calisiyor", "is_yok"):
            with self.subTest(sonuc=sonuc), tempfile.TemporaryDirectory() as td:
                root = Path(td)

                def _fake_run(cmd, **kwargs):
                    sub = cmd[cmd.index("isci") + 1:]
                    if sub == ["--plan"]:
                        return self._completed({
                            "karar": "kosu_suruyor",
                            "is_var": True,
                            "insan_gerekli": False,
                            "gerekce": "Devam ediyor.",
                            "hedef_tarih": "2026-12-13",
                            "secim": self._secim(),
                            "kosu": {"run_id": 5},
                            "isci_yetkisi": True,
                        })
                    if sub == ["--calistir", "--tarih", "2026-12-13"]:
                        return self._completed({"sonuc": sonuc, "gerekce": "Sessiz durum."})
                    raise AssertionError(f"Beklenmeyen çağrı: {sub}")

                with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                     mock.patch.object(self.app, "show_notification") as mock_notify:
                    res = self.app.run_worker_flow(root)

                self.assertEqual(res, sonuc)
                self.assertEqual(mock_notify.call_count, 0)

    def test_confirm_dialog_uses_yesnocancel_and_handles_yes_no_cancel(self):
        seen_flags: list[int] = []
        responses = iter([6, 7, 2])  # IDYES, IDNO, IDCANCEL (×/Esc)

        def _fake_msgbox(hwnd, text, title, flags):
            seen_flags.append(flags)
            return next(responses)

        fake_user32 = mock.MagicMock()
        fake_user32.MessageBoxW.side_effect = _fake_msgbox
        with mock.patch.object(self.app.ctypes, "windll", mock.MagicMock(user32=fake_user32)):
            self.assertTrue(self.app.confirm_open_run("2026-12-13", self._secim()))
            self.assertFalse(self.app.confirm_open_run("2026-12-13", self._secim()))
            self.assertFalse(self.app.confirm_open_run("2026-12-13", self._secim()))

        self.assertEqual(len(seen_flags), 3)
        for fl in seen_flags:
            self.assertEqual(fl & 0x0F, 0x03)  # MB_YESNOCANCEL

    def test_onayla_timeout_checks_plan_and_runs_calistir_and_redacts_sha256(self):
        full_sha = "a1b2c3d4e5f6" + "0123456789abcdef" * 3 + "1234"
        self.assertEqual(len(full_sha), 64)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_calls = 0
            calls: list[list[str]] = []

            def _fake_run(cmd, **kwargs):
                nonlocal plan_calls
                sub = cmd[cmd.index("isci") + 1:]
                calls.append(sub)
                if sub == ["--plan"]:
                    plan_calls += 1
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha=full_sha),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    plan_calls += 1
                    return self._completed({
                        "karar": "kosu_suruyor",
                        "is_var": True,
                        "insan_gerekli": False,
                        "gerekce": "Koşu açılmış.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha=full_sha),
                        "kosu": {"run_id": 11},
                        "isci_yetkisi": True,
                    })
                if sub[0] == "--onayla":
                    raise subprocess.TimeoutExpired(cmd=cmd, timeout=30)
                if sub == ["--calistir", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "eleme_bekliyor", "run_id": 11, "gerekce": "Hazır."})
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification") as mock_notify:
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "eleme_bekliyor")
            self.assertEqual(calls, [
                ["--plan"],
                ["--onayla", "--tarih", "2026-12-13", "--revizyon", "1", "--sha256", full_sha],
                ["--plan", "--tarih", "2026-12-13"],
                ["--calistir", "--tarih", "2026-12-13"],
            ])
            msgs = [c.args[1] for c in mock_notify.call_args_list]
            self.assertTrue(any("Onay sonucu doğrulanamadı; durum kontrol ediliyor" in m for m in msgs))
            self.assertTrue(any("adaylar hazır, kaynak eleme bekliyor (Claude Code oturumu)" in m for m in msgs))
            for m in msgs:
                self.assertNotIn(full_sha, m)
            log_text = self.app.log_file(root).read_text(encoding="utf-8")
            self.assertNotIn(full_sha, log_text)

    def test_onayla_sonuc_hata_checks_plan_with_tarih_before_notifying(self):
        # Durum A: onayla sonuc="hata" dönse bile koşu bağlanmış ve yetkili -> bildirim göstermeden --plan --tarih ile doğrulayıp --calistir'e geçer
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            events: list[str] = []

            def _fake_run(cmd, **kwargs):
                sub = cmd[cmd.index("isci") + 1:]
                events.append(f"cmd:{' '.join(sub[:3])}")
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub[0] == "--onayla":
                    return self._completed({"sonuc": "hata", "gerekce": "son doğrulama başarısız"}, returncode=1)
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    return self._completed({
                        "karar": "kosu_suruyor",
                        "is_var": True,
                        "insan_gerekli": False,
                        "gerekce": "Koşu bağlı ve yetkili.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": {"run_id": 12},
                        "isci_yetkisi": True,
                    })
                if sub == ["--calistir", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "eleme_bekliyor", "run_id": 12, "gerekce": "Hazır."})
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            def _fake_notify(title, message, root=None, level="info"):
                events.append(f"notify:{message}")
                return True

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification", side_effect=_fake_notify):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "eleme_bekliyor")
            self.assertEqual(events[:4], [
                "cmd:--plan",
                "cmd:--onayla --tarih 2026-12-13",
                "cmd:--plan --tarih 2026-12-13",
                "cmd:--calistir --tarih 2026-12-13",
            ])
            self.assertEqual(len([e for e in events if e.startswith("notify:")]), 1)

        # Durum B: onayla sonuc="hata" ve koşu açılmamış -> önce --plan --tarih çağrılır, sonra bildirim gösterilir
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            events: list[str] = []

            def _fake_run_b(cmd, **kwargs):
                sub = cmd[cmd.index("isci") + 1:]
                events.append(f"cmd:{' '.join(sub[:3])}")
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub[0] == "--onayla":
                    return self._completed({"sonuc": "hata", "gerekce": "kilit alınamadı"}, returncode=1)
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            def _fake_notify_b(title, message, root=None, level="info"):
                events.append(f"notify:{message}")
                return True

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run_b), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification", side_effect=_fake_notify_b):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "acilis_onayi_bekliyor")
            self.assertEqual(events, [
                "cmd:--plan",
                "cmd:--onayla --tarih 2026-12-13",
                "cmd:--plan --tarih 2026-12-13",
                "notify:2026-12-13: kilit alınamadı",
            ])
            self.assertIn(full_sha[:12], log_text)

    def test_onayla_corrupt_json_checks_plan_and_notifies_decision(self):
        full_sha = "f0e1d2c3b4a5" + "abcdef0123456789" * 3 + "abcd"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_calls = 0
            calls: list[list[str]] = []

            def _fake_run(cmd, **kwargs):
                nonlocal plan_calls
                sub = cmd[cmd.index("isci") + 1:]
                calls.append(sub)
                if sub == ["--plan"]:
                    plan_calls += 1
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha=full_sha),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    plan_calls += 1
                    return self._completed({
                        "karar": "acilis_yarim_kaldi",
                        "is_var": False,
                        "insan_gerekli": True,
                        "gerekce": f"Bağ yazılmadı ({full_sha})",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha=full_sha),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub[0] == "--onayla":
                    return self._completed("{bozuk", returncode=0)
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            notified: list[str] = []

            def _capture_notify(title, message, root=None, level="info"):
                # Redaction'ın show_notification içinde çalıştığını doğrulamak için gerçek _redact_sha256 uygula
                notified.append(self.app._redact_sha256(message))
                return True

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification", side_effect=_capture_notify):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "acilis_yarim_kaldi")
            self.assertEqual(len(calls), 3)  # plan -> onayla -> plan (calistir yok)
            self.assertTrue(any("Onay sonucu doğrulanamadı; durum kontrol ediliyor" in m for m in notified))
            self.assertTrue(any("Koşu açılışı yarım kaldı" in m for m in notified))
            for m in notified:
                self.assertNotIn(full_sha, m)
            log_text = self.app.log_file(root).read_text(encoding="utf-8")
            self.assertNotIn(full_sha, log_text)

    def test_onayla_sonuc_hata_checks_plan_with_tarih_before_notifying(self):
        # Durum A: onayla sonuc="hata" dönse bile koşu bağlanmış ve yetkili -> bildirim göstermeden --plan --tarih ile doğrulayıp --calistir'e geçer
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            events: list[str] = []

            def _fake_run(cmd, **kwargs):
                sub = cmd[cmd.index("isci") + 1:]
                events.append(f"cmd:{' '.join(sub[:3])}")
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub[0] == "--onayla":
                    return self._completed({"sonuc": "hata", "gerekce": "son doğrulama başarısız"}, returncode=1)
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    return self._completed({
                        "karar": "kosu_suruyor",
                        "is_var": True,
                        "insan_gerekli": False,
                        "gerekce": "Koşu bağlı ve yetkili.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": {"run_id": 12},
                        "isci_yetkisi": True,
                    })
                if sub == ["--calistir", "--tarih", "2026-12-13"]:
                    return self._completed({"sonuc": "eleme_bekliyor", "run_id": 12, "gerekce": "Hazır."})
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            def _fake_notify(title, message, root=None, level="info"):
                events.append(f"notify:{message}")
                return True

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification", side_effect=_fake_notify):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "eleme_bekliyor")
            self.assertEqual(events[:4], [
                "cmd:--plan",
                "cmd:--onayla --tarih 2026-12-13",
                "cmd:--plan --tarih 2026-12-13",
                "cmd:--calistir --tarih 2026-12-13",
            ])
            self.assertEqual(len([e for e in events if e.startswith("notify:")]), 1)

        # Durum B: onayla sonuc="hata" ve koşu açılmamış -> önce --plan --tarih çağrılır, sonra bildirim gösterilir
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            events: list[str] = []

            def _fake_run_b(cmd, **kwargs):
                sub = cmd[cmd.index("isci") + 1:]
                events.append(f"cmd:{' '.join(sub[:3])}")
                if sub == ["--plan"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                if sub[0] == "--onayla":
                    return self._completed({"sonuc": "hata", "gerekce": "kilit alınamadı"}, returncode=1)
                if sub == ["--plan", "--tarih", "2026-12-13"]:
                    return self._completed({
                        "karar": "acilis_onayi_bekliyor",
                        "is_var": True,
                        "insan_gerekli": True,
                        "gerekce": "Onay bekliyor.",
                        "hedef_tarih": "2026-12-13",
                        "secim": self._secim(rev=1, sha="abc123def456"),
                        "kosu": None,
                        "isci_yetkisi": False,
                    })
                raise AssertionError(f"Beklenmeyen çağrı: {sub}")

            def _fake_notify_b(title, message, root=None, level="info"):
                events.append(f"notify:{message}")
                return True

            with mock.patch.object(self.app.subprocess, "run", side_effect=_fake_run_b), \
                 mock.patch.object(self.app, "confirm_open_run", return_value=True), \
                 mock.patch.object(self.app, "show_notification", side_effect=_fake_notify_b):
                res = self.app.run_worker_flow(root)

            self.assertEqual(res, "acilis_onayi_bekliyor")
            self.assertEqual(events, [
                "cmd:--plan",
                "cmd:--onayla --tarih 2026-12-13",
                "cmd:--plan --tarih 2026-12-13",
                "notify:2026-12-13: kilit alınamadı",
            ])


if __name__ == "__main__":
    unittest.main()
