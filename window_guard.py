"""
Checks whether the foreground window belongs to POE2.
Uses only ctypes (no extra packages needed).
"""

import ctypes
import ctypes.wintypes

_user32 = ctypes.windll.user32

# The POE2 window title contains this string
POE2_TITLE = "Path of Exile"


def is_poe2_focused() -> bool:
    """Return True if the current foreground window is POE2."""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return False
    length = _user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return False
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buf, length + 1)
    return POE2_TITLE.lower() in buf.value.lower()
