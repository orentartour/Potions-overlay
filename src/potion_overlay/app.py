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
from .onboarding import Onboarding, run_onboarding
from .overlay import StatusOverlay
from .presser import KeyPresser
from .window_guard import is_poe2_focused


class AutoPotionApp:
    def __init__(self, cfg: S.Settings | None = None):
        self.cfg = cfg if cfg is not None else S.load()
        self.detector = Detector(self.cfg)
        self.presser = KeyPresser()

        self._stop = threading.Event()
        self._active = threading.Event()
        self._active.set()

        self._lock = threading.Lock()
        self._state = {"poe2_focused": False}

        self.overlay = StatusOverlay(
            get_state=self._get_state,
            on_setup=self._setup_wizard,
            on_calibrate=self._calibrate,
            on_toggle=self._toggle,
            on_quit=self._quit,
        )
        self._hotkeys = kb.GlobalHotKeys({"<f6>": self._toggle})

    # ── State helpers ─────────────────────────────────────────────────────────
    def _get_state(self) -> dict:
        with self._lock:
            state = dict(self._state)
        state["active"] = self._active.is_set()
        return state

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
        self._open_modal(lambda: Calibrator(self.cfg, master=self.overlay.root))

    def _setup_wizard(self):
        self._open_modal(lambda: Onboarding(self.cfg, master=self.overlay.root))

    def _open_modal(self, factory):
        """Open a Toplevel tool, pausing flask firing while it is open."""
        was_active = self._active.is_set()
        self._active.clear()
        tool = factory()

        def _resume(event):
            if event.widget is tool.win and was_active:
                self._active.set()

        tool.win.bind("<Destroy>", _resume)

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


_instance_mutex = None  # kept alive for the process lifetime


def _acquire_single_instance() -> bool:
    """Return True if we are the only instance, False if one is already running.

    Prevents stale/duplicate copies from firing flasks in the background (e.g.
    pausing one window while another keeps pressing keys).
    """
    global _instance_mutex
    import ctypes

    ERROR_ALREADY_EXISTS = 183
    _instance_mutex = ctypes.windll.kernel32.CreateMutexW(
        None, False, "PotionOverlay_SingleInstance"
    )
    return ctypes.windll.kernel32.GetLastError() != ERROR_ALREADY_EXISTS


def main():
    if not _acquire_single_instance():
        import tkinter.messagebox as mb
        mb.showinfo("PotionOverlay", "PotionOverlay est déjà en cours d'exécution.")
        return

    cfg = S.load()
    if not cfg.configured:
        # First launch: run the setup wizard. If the user closes it without
        # finishing, exit so it shows again next time.
        if not run_onboarding(cfg):
            return
    AutoPotionApp(cfg).run()
