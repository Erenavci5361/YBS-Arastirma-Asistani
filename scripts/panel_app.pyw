"""YBS Araştırma Paneli — Masaüstü Uygulama Başlatıcısı (yalnız standart kütüphane).

Masaüstü kısayolundan terminal penceresi açmadan yerel paneli başlatır ve
Edge/Chrome uygulama kipinde (--app) ayrı bir masaüstü penceresi olarak açar.
Panel sunucusu pencere kapatıldıktan sonra da arka planda çalışmayı sürdürür (sonraki açılış anında olur);
yalnız açılış başarısız olursa bu başlatıcı sunucuyu durdurur. Sunucu çıktısı logs/panel-baslatici.log dosyasına yazılır.
"""
from __future__ import annotations

import argparse
import ctypes
import http.client
import ipaddress
import os
import shutil
import socket
import subprocess
import sys
import time
import tomllib
import webbrowser
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
APP_TITLE = "YBS Araştırma Paneli"
START_TIMEOUT = 15.0


def repo_root() -> Path:
    env = os.environ.get("YBS_HOME")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[1]


def load_settings(root: Path) -> dict:
    for name in ("settings.toml", "settings.example.toml"):
        p = root / "config" / name
        if p.is_file():
            try:
                cfg = tomllib.loads(p.read_text(encoding="utf-8"))
                return cfg if isinstance(cfg, dict) else {}
            except (OSError, tomllib.TOMLDecodeError):
                pass
    return {}


def logs_dir(root: Path) -> Path:
    """Sunucuyla aynı günlük klasörü ([paths] logs; varsayılan logs/)."""
    paths = load_settings(root).get("paths", {})
    rel = paths.get("logs", "logs") if isinstance(paths, dict) else "logs"
    return root / str(rel)


def panel_endpoint(root: Path) -> tuple[str, int]:
    cfg = load_settings(root)
    panel = cfg.get("panel", {})
    panel = panel if isinstance(panel, dict) else {}
    host = str(panel.get("host", "127.0.0.1"))
    port = int(os.environ.get("YBS_PANEL_PORT") or panel.get("port", 8765))
    return host, port


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def log_file(root: Path) -> Path:
    d = logs_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    return d / "panel-baslatici.log"


def log_hint(root: Path) -> str:
    try:
        return f"Ayrıntı için günlüğe bakın: {log_file(root)}"
    except OSError:
        return "Günlük klasörü (logs/) oluşturulamadı; paneli terminalden başlatıp çıktıyı inceleyin."


def probe_panel(host: str, port: int, timeout: float = 0.5) -> str:
    """Port durumunu döner: 'panel' (YBS paneli hazır), 'error' (panel hata dönüyor), 'other' (başka süreç), 'free'."""
    conn: http.client.HTTPConnection | None = None
    try:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        conn.request("GET", "/")
        resp = conn.getresponse()
        resp.read(0)
        if not resp.getheader("X-YBS-Panel"):
            return "other"
        return "panel" if resp.status == 200 else "error"   # panel yanıt veriyor ama hazır değil (421/500)
    except http.client.HTTPException:
        return "other"
    except OSError:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return "other"
        except OSError:
            return "free"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def find_pythonw(root: Path) -> Path:
    candidates = [
        root / ".venv" / "Scripts" / "pythonw.exe",
        root / ".venv" / "Scripts" / "python.exe",
        Path(sys.executable),
    ]
    for c in candidates:
        if c.is_file():
            return c
    return Path(sys.executable)


def find_app_browser() -> Path | None:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    pf86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    candidates = [
        pf86 / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        pf / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        local / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        pf / "Google" / "Chrome" / "Application" / "chrome.exe",
        pf86 / "Google" / "Chrome" / "Application" / "chrome.exe",
        local / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    for c in candidates:
        if c.is_file():
            return c
    for name in ("msedge", "chrome"):
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def profile_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    d = base / "YBS-Arastirma-Paneli" / "profile"
    d.mkdir(parents=True, exist_ok=True)
    return d


def show_error(message: str) -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, APP_TITLE, 0x10)
            return
        except Exception:
            pass
    print(f"[{APP_TITLE}] {message}", file=sys.stderr)


def start_panel_server(root: Path, host: str, port: int) -> subprocess.Popen:
    py = find_pythonw(root)
    env = os.environ.copy()
    src_path = str(root / "src")
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{prev_pp}" if prev_pp else src_path
    env.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        out = open(log_file(root), "a", encoding="utf-8")  # alt süreç devralır; burada kapatılabilir
    except OSError:
        out = None
    kwargs: dict = {
        "cwd": str(root),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": out or subprocess.DEVNULL,
        "stderr": subprocess.STDOUT if out else subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    kwargs["close_fds"] = True
    try:
        return subprocess.Popen(
            [str(py), "-m", "ybs_panel", "--host", host, "--port", str(port)],
            **kwargs,
        )
    finally:
        if out is not None:
            out.close()


def wait_for_panel(host: str, port: int, proc: subprocess.Popen, timeout: float = START_TIMEOUT) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        if probe_panel(host, port, timeout=0.3) == "panel":
            return True
        time.sleep(0.1)
    return False


def failure_reason(host: str, port: int, proc: subprocess.Popen) -> str:
    """Açılış başarısızlığının kısa nedeni (hata kutusu için)."""
    if proc.poll() is not None:
        return f"Panel sunucusu {host}:{port} üzerinde başlarken kapandı."
    if probe_panel(host, port, timeout=0.5) == "error":
        return f"Panel sunucusu {host}:{port} üzerinde açıldı ama hata döndürüyor."
    return f"Panel sunucusu {host}:{port} üzerinde yanıt vermedi."


def stop_server(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=2.0)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="panel_app")
    ap.parse_args(argv)

    root = repo_root()
    host, port = panel_endpoint(root)
    url = f"http://{host}:{port}/"
    if not is_loopback(host):
        show_error(
            f"Panel yalnız yerel adreste çalışır (127.0.0.1, ::1, localhost); ayarlardaki adres: {host}.\n"
            "config/settings.toml içindeki [panel] host ayarını düzeltin."
        )
        return 1

    state = probe_panel(host, port)
    if state == "error":
        show_error(
            f"{host}:{port} adresindeki panel hata döndürüyor.\n"
            f"Paneli kapatıp yeniden açın. Sunucu günlüğü: {logs_dir(root) / 'panel.log'}"
        )
        return 1
    if state == "other":
        show_error(
            f"{host}:{port} adresi başka bir program tarafından kullanılıyor.\n"
            "config/settings.toml içindeki [panel] port ayarını değiştirebilirsiniz."
        )
        return 1

    server_proc: subprocess.Popen | None = None
    if state == "free":
        try:
            server_proc = start_panel_server(root, host, port)
        except OSError as exc:
            show_error(f"Panel sunucusu başlatılamadı:\n{exc}")
            return 1
        if not wait_for_panel(host, port, server_proc):
            reason = failure_reason(host, port, server_proc)
            stop_server(server_proc)
            show_error(
                f"{reason}\n"
                f"{log_hint(root)}\n"
                "Proje ortamını (.venv) ve ayarları kontrol edin."
            )
            return 1

    browser = find_app_browser()
    if browser is None:
        webbrowser.open(url)
        return 0

    cmd = [
        str(browser),
        f"--app={url}",
        f"--user-data-dir={profile_dir()}",
        "--window-size=1360,880",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    try:
        # Edge/Chrome Windows'ta ana süreci devredip hemen dönebildiği için sunucuyu
        # burada kapatmıyoruz; yerel sunucu arka planda kalır ve sonraki açılışlar anında olur.
        subprocess.Popen(cmd, cwd=str(root), close_fds=True)
    except OSError as exc:
        show_error(f"Uygulama penceresi açılamadı:\n{exc}")
        stop_server(server_proc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
