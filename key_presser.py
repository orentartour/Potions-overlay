"""
Sends keystrokes with per-key cooldown tracking.
Uses pynput so the keypresses arrive even when the game window is focused.
"""

import time
from pynput.keyboard import Controller, KeyCode

_keyboard = Controller()
_last_press: dict[str, float] = {}


def _press(key: str) -> None:
    """Tap a key by character value."""
    kc = KeyCode.from_char(key)
    _keyboard.press(kc)
    time.sleep(0.05)
    _keyboard.release(kc)


def try_press(key: str, cooldown: float) -> bool:
    """
    Press *key* if the cooldown has elapsed since the last press.
    Returns True when the key was actually pressed.
    """
    now = time.monotonic()
    if now - _last_press.get(key, 0.0) >= cooldown:
        _last_press[key] = now
        _press(key)
        return True
    return False
