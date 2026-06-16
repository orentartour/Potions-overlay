"""
Keystroke sender with per-key cooldown.

pynput delivers the keypress at the OS level so it reaches POE2 even while the
game window holds focus.
"""

from __future__ import annotations

import time

from pynput.keyboard import Controller, KeyCode


class KeyPresser:
    def __init__(self, tap_duration: float = 0.05):
        self._keyboard = Controller()
        self._tap_duration = tap_duration
        self._last_press: dict[str, float] = {}

    def _tap(self, key: str) -> None:
        kc = KeyCode.from_char(key)
        self._keyboard.press(kc)
        time.sleep(self._tap_duration)
        self._keyboard.release(kc)

    def try_press(self, key: str, cooldown: float) -> bool:
        """Press *key* if its cooldown elapsed. Returns True if pressed."""
        now = time.monotonic()
        if now - self._last_press.get(key, 0.0) >= cooldown:
            self._last_press[key] = now
            self._tap(key)
            return True
        return False
