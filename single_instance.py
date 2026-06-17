"""Гарантия одного экземпляра бота (lock-файл; Windows mutex / Linux flock)."""
from __future__ import annotations

import os
import sys

LOCK_FILE = os.path.join(os.path.dirname(__file__), ".bot.lock")
MUTEX_NAME = "Global\\tgBOTvalyrianst_bot_mutex"
_mutex_handle = None
_lock_file = None


def acquire_single_instance() -> None:
    """Запретить второй запуск polling для того же токена."""
    if sys.platform == "win32":
        _acquire_windows()
        with open(LOCK_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    else:
        _acquire_unix()


def _acquire_windows() -> None:
    import ctypes

    global _mutex_handle
    kernel32 = ctypes.windll.kernel32
    _mutex_handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        print(
            "[!] Bot already running in another window/process.\n"
            "Close the previous instance or run stop.bat."
        )
        sys.exit(1)


def _acquire_unix() -> None:
    import fcntl

    global _lock_file
    _lock_file = open(LOCK_FILE, "w", encoding="utf-8")
    try:
        fcntl.flock(_lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("[!] Bot already running. Stop the service or other process first.")
        sys.exit(1)
    _lock_file.write(str(os.getpid()))
    _lock_file.flush()


def release_single_instance() -> None:
    """Освободить lock."""
    global _mutex_handle, _lock_file
    try:
        if _lock_file is None and os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(LOCK_FILE)
    except OSError:
        pass

    if sys.platform == "win32" and _mutex_handle:
        import ctypes

        ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        _mutex_handle = None
    elif _lock_file:
        import fcntl

        try:
            fcntl.flock(_lock_file.fileno(), fcntl.LOCK_UN)
            _lock_file.close()
            if os.path.exists(LOCK_FILE):
                os.remove(LOCK_FILE)
        except OSError:
            pass
        _lock_file = None
