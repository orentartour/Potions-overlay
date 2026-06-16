"""
Detects whether POE2 is the focused foreground window (Win32, ctypes only).
"""

from __future__ import annotations

import ctypes

_user32 = ctypes.windll.user32

POE2_TITLE = "Path of Exile"


def is_poe2_focused() -> bool:
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return False
    length = _user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return False
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buf, length + 1)
    return POE2_TITLE.lower() in buf.value.lower()
