"""
Application orchestration: monitor thread + status overlay + F6 hotkey.

The overlay (Tk) runs on the main thread; screen analysis runs on a daemon
thread. Settings are shared by reference so calibration applies live.
"""

from __future__ import annotations

import threading
import time

from pynput import keyboard as kb

from . import settings as S
from .calibrator import Calibrator
from .detector import Detector
from .overlay import StatusOverlay
from .presser import KeyPresser
from .window_guard import is_poe2_focused


class AutoPotionApp:
    def __init__(self):
        self.cfg = S.load()
        self.detector = Detector(self.cfg)
        self.presser = KeyPresser()

        self._stop = threading.Event()
        self._active = threading.Event()
        self._active.set()

        self._lock = threading.Lock()
        self._state = {"poe2_focused": False}

        self.overlay = StatusOverlay(
            get_state=self._get_state,
            on_calibrate=self._calibrate,
            on_toggle=self._toggle,
            on_quit=self._quit,
        )
        self._hotkeys = kb.GlobalHotKeys({"<f6>": self._toggle})

    # ── State helpers ─────────────────────────────────────────────────────────
    def _get_state(self) -> dict:
        with self._lock:
            return dict(self._state)

    def _toggle(self):
        if self._active.is_set():
            self._active.clear()
        else:
            self._active.set()

    def _quit(self):
        self._stop.set()
        try:
            self._hotkeys.stop()
        except Exception:
            pass
        self.overlay.root.destroy()

    # ── Calibration (from overlay menu) ───────────────────────────────────────
    def _calibrate(self):
        was_active = self._active.is_set()
        self._active.clear()  # don't fire flasks while calibrating
        cal = Calibrator(self.cfg, master=self.overlay.root)

        def _resume(event):
            if event.widget is cal.win and was_active:
                self._active.set()

        cal.win.bind("<Destroy>", _resume)

    # ── Monitor loop (daemon thread) ──────────────────────────────────────────
    def _monitor_loop(self):
        interval = 1.0 / S.CAPTURE_FPS
        while not self._stop.is_set():
            t0 = time.monotonic()

            poe2 = is_poe2_focused()
            if self._active.is_set() and poe2:
                if self.detector.health_below_threshold():
                    self.presser.try_press(self.cfg.health_key, self.cfg.health_cooldown)
                if self.detector.mana_below_threshold():
                    self.presser.try_press(self.cfg.mana_key, self.cfg.mana_cooldown)

            with self._lock:
                self._state["poe2_focused"] = poe2

            time.sleep(max(0.0, interval - (time.monotonic() - t0)))

    # ── Run ───────────────────────────────────────────────────────────────────
    def run(self):
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        self._hotkeys.start()
        print("PotionOverlay started.")
        print(f"  Settings : {S.settings_path()}")
        print(f"  Keys     : life={self.cfg.health_key!r}  mana={self.cfg.mana_key!r}")
        print("  F6 = pause/resume · right-click overlay = menu")
        self.overlay.run()


def main():
    AutoPotionApp().run()
