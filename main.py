"""
POE2 Auto-Potion — entry point.

Usage:
    python main.py

Press F6 at any time to toggle the bot on/off without switching windows.
"""

import time
import threading
import sys

from pynput import keyboard as kb

import config
from screen_monitor import get_health, get_mana
from key_presser import try_press
from window_guard import is_poe2_focused
from overlay import OverlayWindow


# ── Shared state ──────────────────────────────────────────────────────────────
_state = {
    "hp":           1.0,
    "mana":         1.0,
    "active":       True,
    "poe2_focused": False,
    "hp_pressed":   False,
    "mana_pressed": False,
}
_state_lock  = threading.Lock()
_running     = True


def _get_state():
    with _state_lock:
        return dict(_state)


def _toggle():
    with _state_lock:
        _state["active"] = not _state["active"]


def _quit():
    global _running
    _running = False
    sys.exit(0)


# ── Global hotkey (F6) ────────────────────────────────────────────────────────
def _on_hotkey():
    _toggle()


hotkey_listener = kb.GlobalHotKeys({"<f6>": _on_hotkey})
hotkey_listener.daemon = True
hotkey_listener.start()


# ── Monitor loop ──────────────────────────────────────────────────────────────
def monitor_loop():
    interval = 1.0 / config.CAPTURE_FPS
    while _running:
        t0 = time.monotonic()

        hp,   hp_trigger   = get_health()
        mana, mana_trigger = get_mana()

        hp_pressed   = False
        mana_pressed = False

        poe2 = is_poe2_focused()

        with _state_lock:
            active = _state["active"]

        if active and poe2:
            if hp_trigger:
                hp_pressed = try_press(config.HEALTH_KEY, config.HEALTH_COOLDOWN)
            if mana_trigger:
                mana_pressed = try_press(config.MANA_KEY, config.MANA_COOLDOWN)

        with _state_lock:
            _state["hp"]           = hp
            _state["mana"]         = mana
            _state["poe2_focused"] = poe2
            _state["hp_pressed"]   = hp_pressed
            _state["mana_pressed"] = mana_pressed

        elapsed = time.monotonic() - t0
        sleep   = max(0.0, interval - elapsed)
        time.sleep(sleep)


monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
monitor_thread.start()


# ── Overlay (runs on main thread) ─────────────────────────────────────────────
print("POE2 Auto-Potion started.")
print(f"  Health key : {config.HEALTH_KEY!r}")
print(f"  Mana key   : {config.MANA_KEY!r}")
print("  Press F6 to toggle on/off.")
print("  Close the overlay window (or Ctrl-C) to quit.")

win = OverlayWindow(_get_state, _toggle, _quit)
win.run()
