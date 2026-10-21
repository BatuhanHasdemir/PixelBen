"""Windows yardımcıları: DPI, ekran çalışma alanı, en üstte tutma, açılışta başlatma."""
import ctypes
import os
import sys
from ctypes import wintypes

APP_NAME = "PixelBen"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
IS_WIN = sys.platform == "win32"


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]


def enable_dpi_awareness():
    if not IS_WIN:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def already_running():
    """Aynı anda iki kopya açılmasın diye isimli mutex kullanır."""
    if not IS_WIN:
        return False
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    already_running.handle = k32.CreateMutexW(None, False, APP_NAME + "_tek_ornek")
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def work_area(x, y, root):
    """(x, y) noktasının bulunduğu monitörün görev çubuğu hariç alanı."""
    try:
        user32 = ctypes.windll.user32
        user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        user32.MonitorFromPoint.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
        mon = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        user32.GetMonitorInfoW(mon, ctypes.byref(mi))
        r = mi.rcWork
        return r.left, r.top, r.right, r.bottom
    except Exception:
        return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def make_tool_window(win):
    """Görev çubuğunda ve Alt+Tab'da görünmesin."""
    if not IS_WIN:
        return
    try:
        hwnd = int(win.wm_frame(), 16)
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, -20)           # GWL_EXSTYLE
        user32.SetWindowLongW(hwnd, -20, (style | 0x80) & ~0x40000)  # TOOLWINDOW, APPWINDOW yok
    except Exception:
        pass


def force_topmost(win):
    if not IS_WIN:
        win.attributes("-topmost", True)
        return
    try:
        hwnd = int(win.wm_frame(), 16)
        # HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        ctypes.windll.user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x2 | 0x1 | 0x10)
    except Exception:
        win.attributes("-topmost", True)


def _startup_command(script):
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return f'"{pyw}" "{os.path.abspath(script)}"'


def startup_enabled():
    if not IS_WIN:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
        return True
    except OSError:
        return False


def set_startup(on, script):
    if not IS_WIN:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, _startup_command(script))
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass
