"""YBS Araştırma Paneli — Masaüstü Uygulama Başlatıcısı (yalnız standart kütüphane).

Masaüstü kısayolundan terminal penceresi açmadan yerel paneli başlatır ve
Edge/Chrome uygulama kipinde (--app) ayrı bir masaüstü penceresi olarak açar.
Panel sunucusu pencere kapatıldıktan sonra da arka planda çalışmayı sürdürür (sonraki açılış anında olur);
yalnız açılış başarısız olursa bu başlatıcı sunucuyu durdurur. Sunucu çıktısı logs/panel-baslatici.log dosyasına yazılır.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import http.client
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import tomllib
import webbrowser
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
APP_TITLE = "YBS Araştırma Paneli"
WORKER_TITLE = "YBS Asistanı"
START_TIMEOUT = 15.0
ISCI_SHORT_TIMEOUT = 30.0
ISCI_RUN_TIMEOUT = 1800.0
MAX_PLAN_RETRIES = 3
NOTIFY_CLEANUP_DELAY = 5.0
MB_YESNOCANCEL = 0x03
MB_ICONQUESTION = 0x20
MB_SETFOREGROUND = 0x10000
MB_TOPMOST = 0x40000
IDYES = 6

_SHA256_RE = re.compile(r"\b[0-9a-fA-F]{64}\b")
_ACTIVE_WORKER_KEYS: set[str] = set()
_ACTIVE_WORKER_LOCK = threading.Lock()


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


def find_python(root: Path) -> Path:
    candidates = [
        root / ".venv" / "Scripts" / "python.exe",
        root / ".venv" / "Scripts" / "pythonw.exe",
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


# ---------------------------------------------------------------- Arka plan işçisi (CLI alt süreci)

def _redact_sha256(text: str) -> str:
    """Metindeki tam SHA-256 değerlerini en fazla ilk 12 karakterle kısaltır."""
    return _SHA256_RE.sub(lambda m: m.group(0)[:12], text)


def log_worker(root: Path, message: str) -> None:
    """İşçi olaylarını başlatıcı günlüğüne (logs/panel-baslatici.log) yazar; hata yutulur."""
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    safe_msg = _redact_sha256(message)
    try:
        with open(log_file(root), "a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] [isci] {safe_msg}\n")
    except OSError:
        pass


def _worker_mutex_key(root: Path) -> str:
    return hashlib.sha256(str(root.resolve()).lower().encode("utf-8")).hexdigest()[:16]


@contextlib.contextmanager
def worker_mutex(root: Path):
    """Kullanıcı başına adlandırılmış Windows mutex'i + süreç içi kilit ile tek örnek garantisi."""
    key = _worker_mutex_key(root)
    with _ACTIVE_WORKER_LOCK:
        if key in _ACTIVE_WORKER_KEYS:
            yield False
            return
        _ACTIVE_WORKER_KEYS.add(key)

    handle = None
    kernel32 = None
    try:
        if sys.platform == "win32":
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
            kernel32.CreateMutexW.restype = ctypes.c_void_p
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle.restype = wintypes.BOOL
            mutex_name = f"Local\\YBS-Arastirma-Paneli-Isci-{key}"
            handle = kernel32.CreateMutexW(None, False, mutex_name)
            err = ctypes.get_last_error()
            if not handle:
                if err == 5:  # ERROR_ACCESS_DENIED: başka örnek tutuyor
                    yield False
                    return
            elif err == 183:  # ERROR_ALREADY_EXISTS
                kernel32.CloseHandle(handle)
                handle = None
                yield False
                return
        yield True
    finally:
        if handle and kernel32 is not None:
            try:
                kernel32.CloseHandle(handle)
            except Exception:
                pass
        with _ACTIVE_WORKER_LOCK:
            _ACTIVE_WORKER_KEYS.discard(key)


class _NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", ctypes.c_void_p),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", ctypes.c_void_p),
        ("szTip", ctypes.c_wchar * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", ctypes.c_wchar * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", ctypes.c_wchar * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", ctypes.c_void_p),
    ]


def show_notification(
    title: str,
    message: str,
    root: Path | None = None,
    level: str = "info",
) -> bool:
    """Windows bildirim çubuğu balon bildirimi (Shell_NotifyIconW). Hata durumunda sessizce günlüğe yazar."""
    title = _redact_sha256(title)
    message = _redact_sha256(message)
    if sys.platform != "win32":
        if root is not None:
            log_worker(root, f"bildirim ({title}): {message}")
        return False
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)

        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ]
        user32.CreateWindowExW.restype = ctypes.c_void_p
        user32.DestroyWindow.argtypes = [ctypes.c_void_p]
        user32.DestroyWindow.restype = wintypes.BOOL
        user32.LoadImageW.argtypes = [
            ctypes.c_void_p, wintypes.LPCWSTR, wintypes.UINT,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        user32.LoadImageW.restype = ctypes.c_void_p
        user32.LoadIconW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        user32.LoadIconW.restype = ctypes.c_void_p
        user32.DestroyIcon.argtypes = [ctypes.c_void_p]
        user32.DestroyIcon.restype = wintypes.BOOL
        user32.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG), ctypes.c_void_p, wintypes.UINT, wintypes.UINT, wintypes.UINT,
        ]
        user32.PeekMessageW.restype = wintypes.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.TranslateMessage.restype = wintypes.BOOL
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.DispatchMessageW.restype = ctypes.c_ssize_t
        shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_NOTIFYICONDATAW)]
        shell32.Shell_NotifyIconW.restype = wintypes.BOOL

        hwnd = user32.CreateWindowExW(0, "STATIC", "YBSNotify", 0, 0, 0, 0, 0, None, None, None, None)
        if not hwnd:
            return False

        hicon = None
        owned_icon = False
        ok = False
        nid = _NOTIFYICONDATAW()
        try:
            if root is not None:
                ico = root / "scripts" / "ybs_panel.ico"
                if ico.is_file():
                    hicon = user32.LoadImageW(None, str(ico), 1, 0, 0, 0x0010)  # IMAGE_ICON, LR_LOADFROMFILE
                    owned_icon = bool(hicon)
            if not hicon:
                hicon = user32.LoadIconW(None, ctypes.c_void_p(32516))  # IDI_INFORMATION

            flags_map = {"info": 0x01, "warning": 0x02, "error": 0x03}
            nid.cbSize = ctypes.sizeof(_NOTIFYICONDATAW)
            nid.hWnd = hwnd
            nid.uID = 1
            nid.uFlags = 0x02 | 0x04 | 0x10  # NIF_ICON | NIF_TIP | NIF_INFO
            nid.hIcon = hicon
            nid.szTip = APP_TITLE[:127]
            nid.szInfoTitle = title[:63]
            nid.szInfo = message[:255]
            nid.dwInfoFlags = flags_map.get(level, 0x01)
            nid.uTimeoutOrVersion = 5000

            ok = bool(shell32.Shell_NotifyIconW(0x00, ctypes.byref(nid)))  # NIM_ADD
            if ok and NOTIFY_CLEANUP_DELAY > 0:
                msg = wintypes.MSG()
                deadline = time.monotonic() + NOTIFY_CLEANUP_DELAY
                while True:
                    while user32.PeekMessageW(ctypes.byref(msg), hwnd, 0, 0, 0x0001):  # PM_REMOVE
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    time.sleep(min(0.05, remaining))
            return ok
        finally:
            try:
                if ok:
                    shell32.Shell_NotifyIconW(0x02, ctypes.byref(nid))  # NIM_DELETE
                if owned_icon and hicon:
                    user32.DestroyIcon(hicon)
                user32.DestroyWindow(hwnd)
            except Exception:
                pass
    except Exception as exc:
        if root is not None:
            log_worker(root, f"bildirim gösterilemedi ({type(exc).__name__}: {exc})")
        return False


def format_confirm_dialog(hedef_tarih: str, secim: dict) -> tuple[str, str]:
    """Koşu açılış onay penceresi için başlık ve gövde metnini üretir."""
    title = f"{WORKER_TITLE} — {hedef_tarih} konusu"
    baslik = str(secim.get("baslik") or "").strip()
    soru = str(secim.get("arastirma_sorusu") or "").strip()
    parts: list[str] = []
    if baslik:
        parts.append(baslik)
    if soru:
        parts.append(f"Araştırma sorusu: {soru}")
    parts.append(
        "Onaylarsanız koşu açılır, seçim kilitlenir ve işçi kaynak elemesine kadar arka planda tarar. "
        "Sentez/denetim/yayın otomatik yapılmaz."
    )
    parts.append(
        "Evet: Koşuyu aç ve kaynak elemeye kadar tara\n"
        "Hayır: Şimdi değil"
    )
    return title, "\n\n".join(parts)


def confirm_open_run(hedef_tarih: str, secim: dict) -> bool:
    """Evet/Hayır/İptal yerel onay penceresi (MessageBoxW). Evet=6 -> True; Hayır/İptal/×/Esc -> False."""
    if sys.platform != "win32":
        return False
    title, text = format_confirm_dialog(hedef_tarih, secim)
    try:
        flags = MB_YESNOCANCEL | MB_ICONQUESTION | MB_SETFOREGROUND | MB_TOPMOST
        res = ctypes.windll.user32.MessageBoxW(0, text, title, flags)
        return res == IDYES
    except Exception:
        return False


def run_isci(root: Path, args: list[str], timeout: float = ISCI_SHORT_TIMEOUT) -> tuple[int, dict | None, str | None]:
    """`python -m ybs_asistan isci ...` alt sürecini çalıştırır ve UTF-8 JSON çıktısını döner."""
    py = find_python(root)
    env = os.environ.copy()
    src_path = str(root / "src")
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{prev_pp}" if prev_pp else src_path
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    cmd = [str(py), "-m", "ybs_asistan", "isci", *args]
    kwargs: dict = {
        "cwd": str(root),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": timeout,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW

    safe_args = _redact_sha256(" ".join(args))
    try:
        proc = subprocess.run(cmd, **kwargs)
    except subprocess.TimeoutExpired:
        msg = f"işçi komutu zaman aşımına uğradı ({safe_args})"
        log_worker(root, msg)
        return -1, None, msg
    except OSError as exc:
        msg = f"işçi başlatılamadı ({exc})"
        log_worker(root, msg)
        return -1, None, msg

    raw = (proc.stdout or "").strip()
    try:
        data = json.loads(raw)
    except ValueError as exc:
        err_snip = (proc.stderr or raw)[:200]
        log_worker(root, f"bozuk JSON (çıkış {proc.returncode}, {safe_args}): {exc} | {err_snip}")
        return proc.returncode, None, "işçi çıktısı okunamadı (bozuk JSON)"

    if not isinstance(data, dict):
        log_worker(root, f"beklenmeyen JSON türü ({type(data).__name__}, {safe_args})")
        return proc.returncode, None, "işçi çıktısı beklenmeyen yapıda"

    return proc.returncode, data, None


def _fmt_date_msg(tarih: str, body: str) -> str:
    return f"{tarih}: {body}" if tarih else body


def _run_calistir(root: Path, tarih: str) -> str:
    log_worker(root, f"calistir başlıyor: tarih={tarih}")
    args = ["--calistir", "--tarih", tarih] if tarih else ["--calistir"]
    rc, res, err = run_isci(root, args, timeout=ISCI_RUN_TIMEOUT)
    if err or res is None:
        msg = _fmt_date_msg(tarih, f"tarama tamamlanamadı — {err or 'bilinmeyen hata'}")
        show_notification(WORKER_TITLE, msg, root=root, level="warning")
        return "tarama_hatasi"

    sonuc = str(res.get("sonuc") or "")
    gerekce = str(res.get("gerekce") or "").strip()
    log_worker(root, f"calistir bitti: rc={rc} sonuc={sonuc} run_id={res.get('run_id')} gerekce={gerekce}")

    if sonuc == "eleme_bekliyor":
        show_notification(
            WORKER_TITLE,
            _fmt_date_msg(tarih, "adaylar hazır, kaynak eleme bekliyor (Claude Code oturumu)"),
            root=root,
        )
    elif sonuc == "tarama_hatasi":
        detail = f"tarama tamamlanamadı — {gerekce}" if gerekce else "tarama tamamlanamadı"
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, detail), root=root, level="warning")
    elif sonuc in ("zaten_calisiyor", "is_yok"):
        pass  # sessiz
    else:
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, gerekce or sonuc or "işçi hatası"), root=root, level="error")
    return sonuc or "hata"


def _notify_terminal_plan(root: Path, karar: str, tarih: str, gerekce: str) -> str:
    if karar == "eleme_bekliyor":
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, "adaylar hazır, kaynak eleme bekliyor"), root=root)
        return "eleme_bekliyor"
    if karar == "acilis_yarim_kaldi":
        detail = f"Koşu açılışı yarım kaldı — {gerekce}" if gerekce else "Koşu açılışı yarım kaldı"
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, detail), root=root, level="warning")
        return "acilis_yarim_kaldi"
    if karar == "insan_incelemesinde":
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, "koşu onayınızı/incelemenizi bekliyor"), root=root)
        return "insan_incelemesinde"
    if karar == "kosu_hatali":
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, gerekce or "koşu hatalı"), root=root, level="error")
        return "kosu_hatali"
    log_worker(root, f"sessiz karar: tarih={tarih} karar={karar}")
    return "silent"


def _verify_after_onayla_error(
    root: Path,
    shown_tarih: str,
    err: str | None,
    *,
    announce_check: bool = True,
) -> str:
    if announce_check:
        show_notification(
            WORKER_TITLE,
            _fmt_date_msg(shown_tarih, "Onay sonucu doğrulanamadı; durum kontrol ediliyor"),
            root=root,
            level="warning",
        )
    log_worker(root, f"onayla sonucu doğrulanamadı ({err}); tek seferlik --plan kontrolü yapılıyor")
    plan_args = ["--plan", "--tarih", shown_tarih] if shown_tarih else ["--plan"]
    rc, plan, p_err = run_isci(root, plan_args, timeout=ISCI_SHORT_TIMEOUT)
    if p_err or plan is None:
        show_notification(WORKER_TITLE, f"İşçi durumu alınamadı: {p_err}", root=root, level="warning")
        return "error"

    karar = str(plan.get("karar") or "")
    tarih = str(plan.get("hedef_tarih") or shown_tarih)
    gerekce = str(plan.get("gerekce") or "").strip()
    log_worker(
        root,
        f"onayla sonrası plan: rc={rc} tarih={tarih} karar={karar} "
        f"is_var={plan.get('is_var')} isci_yetkisi={plan.get('isci_yetkisi')}",
    )
    if rc == 2 or karar in ("cakisma", "okuma_hatasi"):
        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, gerekce or karar), root=root, level="error")
        return "blocked"
    if rc != 0:
        show_notification(
            WORKER_TITLE,
            _fmt_date_msg(tarih, gerekce or f"işçi planı hata verdi (çıkış {rc})"),
            root=root,
            level="error",
        )
        return "error"
    if karar == "kosu_suruyor" and plan.get("isci_yetkisi") is True:
        return _run_calistir(root, tarih)
    if karar == "acilis_onayi_bekliyor":
        show_notification(
            WORKER_TITLE,
            _fmt_date_msg(tarih, err or gerekce or "koşu açılmadı; onay bekleniyor"),
            root=root,
            level="warning",
        )
        return "acilis_onayi_bekliyor"
    return _notify_terminal_plan(root, karar, tarih, gerekce)


def run_worker_flow(root: Path) -> str:
    """Arka plan işçi akışı (plan -> sec -> onay -> onayla -> calistir). Hata paneli etkilemez."""
    try:
        with worker_mutex(root) as acquired:
            if not acquired:
                log_worker(root, "başka bir başlatıcı işçi akışını yürütüyor; atlandı")
                return "already_running"

            for attempt in range(MAX_PLAN_RETRIES):
                rc, plan, err = run_isci(root, ["--plan"], timeout=ISCI_SHORT_TIMEOUT)
                if err or plan is None:
                    show_notification(WORKER_TITLE, f"İşçi durumu alınamadı: {err}", root=root, level="warning")
                    return "error"

                karar = str(plan.get("karar") or "")
                tarih = str(plan.get("hedef_tarih") or "")
                gerekce = str(plan.get("gerekce") or "").strip()
                log_worker(
                    root,
                    f"plan (deneme {attempt + 1}): rc={rc} tarih={tarih} karar={karar} "
                    f"is_var={plan.get('is_var')} isci_yetkisi={plan.get('isci_yetkisi')}",
                )

                if rc == 2 or karar in ("cakisma", "okuma_hatasi"):
                    show_notification(WORKER_TITLE, _fmt_date_msg(tarih, gerekce or karar), root=root, level="error")
                    return "blocked"
                if rc != 0:
                    show_notification(
                        WORKER_TITLE,
                        _fmt_date_msg(tarih, gerekce or f"işçi planı hata verdi (çıkış {rc})"),
                        root=root,
                        level="error",
                    )
                    return "error"

                if karar == "secim_gerekli":
                    sec_args = ["--sec", "--tarih", tarih] if tarih else ["--sec"]
                    rc, sec_res, err = run_isci(root, sec_args, timeout=ISCI_SHORT_TIMEOUT)
                    if err or sec_res is None:
                        show_notification(
                            WORKER_TITLE,
                            _fmt_date_msg(tarih, f"konu seçimi yapılamadı — {err}"),
                            root=root,
                            level="warning",
                        )
                        return "error"
                    sec_sonuc = str(sec_res.get("sonuc") or "")
                    log_worker(root, f"sec: rc={rc} sonuc={sec_sonuc} tarih={tarih}")
                    if rc == 2 or sec_sonuc == "hata":
                        sec_plan = sec_res.get("plan") if isinstance(sec_res.get("plan"), dict) else {}
                        msg = str(sec_res.get("gerekce") or sec_plan.get("gerekce") or "konu seçimi yapılamadı").strip()
                        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, msg), root=root, level="error")
                        return "error"
                    next_plan = sec_res.get("plan")
                    if not isinstance(next_plan, dict):
                        log_worker(root, "sec çıktısında geçerli plan alanı yok")
                        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, "konu seçimi planı okunamadı"), root=root, level="warning")
                        return "error"
                    plan = next_plan
                    karar = str(plan.get("karar") or "")
                    tarih = str(plan.get("hedef_tarih") or tarih)
                    gerekce = str(plan.get("gerekce") or "").strip()
                    if karar in ("cakisma", "okuma_hatasi"):
                        show_notification(WORKER_TITLE, _fmt_date_msg(tarih, gerekce or karar), root=root, level="error")
                        return "blocked"

                if karar == "acilis_onayi_bekliyor":
                    secim = plan.get("secim") if isinstance(plan.get("secim"), dict) else {}
                    shown_tarih = str(plan.get("hedef_tarih") or tarih)
                    shown_rev = secim.get("revizyon")
                    shown_sha = secim.get("sha256")
                    if not confirm_open_run(shown_tarih, secim):
                        log_worker(root, f"kullanıcı onay vermedi: tarih={shown_tarih}")
                        return "declined"
                    if not shown_tarih or shown_rev is None or not shown_sha:
                        log_worker(root, f"onay için seçim alanları eksik: tarih={shown_tarih} rev={shown_rev}")
                        show_notification(WORKER_TITLE, _fmt_date_msg(shown_tarih, "seçim bilgisi eksik"), root=root, level="error")
                        return "error"
                    onay_args = [
                        "--onayla",
                        "--tarih", shown_tarih,
                        "--revizyon", str(shown_rev),
                        "--sha256", str(shown_sha),
                    ]
                    rc, onay_res, err = run_isci(root, onay_args, timeout=ISCI_SHORT_TIMEOUT)
                    if err or onay_res is None:
                        return _verify_after_onayla_error(root, shown_tarih, err)
                    onay_sonuc = str(onay_res.get("sonuc") or "")
                    onay_gerekce = str(onay_res.get("gerekce") or "").strip()
                    log_worker(root, f"onayla: rc={rc} sonuc={onay_sonuc} run_id={onay_res.get('run_id')} gerekce={onay_gerekce}")
                    if onay_sonuc in ("acildi", "zaten_acik"):
                        return _run_calistir(root, shown_tarih)
                    if onay_sonuc == "eski_onay":
                        log_worker(root, "seçim değişmiş (eski_onay); 1. adımdan yeniden deneniyor")
                        continue
                    if onay_sonuc == "hata":
                        return _verify_after_onayla_error(
                            root, shown_tarih, onay_gerekce or "hata", announce_check=False
                        )
                    show_notification(
                        WORKER_TITLE,
                        _fmt_date_msg(shown_tarih, onay_gerekce or onay_sonuc or "koşu açılamadı"),
                        root=root,
                        level="error",
                    )
                    return onay_sonuc or "error"

                if karar == "kosu_suruyor" and plan.get("isci_yetkisi") is True:
                    return _run_calistir(root, tarih)

                return _notify_terminal_plan(root, karar, tarih, gerekce)

            log_worker(root, "eski_onay yeniden deneme sınırı aşıldı")
            show_notification(WORKER_TITLE, "Seçim değiştiği için onay tamamlanamadı; yeniden deneyin.", root=root, level="warning")
            return "eski_onay_limit"
    except Exception as exc:
        log_worker(root, f"beklenmeyen işçi akış hatası ({type(exc).__name__}: {exc})")
        show_notification(WORKER_TITLE, f"İşçi akışı hata verdi: {type(exc).__name__}", root=root, level="warning")
        return "error"


def start_worker_flow(root: Path) -> threading.Thread | None:
    """İşçi akışını paneli bloklamadan arka plan iş parçacığında başlatır."""
    try:
        t = threading.Thread(target=run_worker_flow, args=(root,), name="ybs-isci-akis", daemon=False)
        t.start()
        return t
    except Exception as exc:
        log_worker(root, f"işçi iş parçacığı başlatılamadı ({type(exc).__name__}: {exc})")
        return None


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
        start_worker_flow(root)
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
    start_worker_flow(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
