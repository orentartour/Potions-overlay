"""
Minimal always-on-top status overlay.

Shows only whether POE2 is detected. Left-drag to move, right-click for the
menu (Calibrate / Pause-Resume / Quit). The overlay owns the Tk root and runs
the main loop.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable


class StatusOverlay:
    def __init__(
        self,
        get_state: Callable[[], dict],
        on_setup: Callable[[], None],
        on_calibrate: Callable[[], None],
        on_toggle: Callable[[], None],
        on_quit: Callable[[], None],
    ):
        self._get_state = get_state
        self._on_setup = on_setup
        self._on_calibrate = on_calibrate
        self._on_toggle = on_toggle
        self._on_quit = on_quit

        self.root = tk.Tk()
        self.root.title("PotionOverlay")
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.80)
        self.root.configure(bg="#111111")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # no title bar
        self.root.geometry("190x30+1680+10")

        self._label = tk.Label(
            self.root, text="", bg="#111111",
            font=("Consolas", 10, "bold"), padx=8,
        )
        self._label.pack(fill="both", expand=True)

        # Right-click context menu
        self._menu = tk.Menu(self.root, tearoff=0)
        self._menu.add_command(label="Configuration…", command=self._on_setup)
        self._menu.add_command(label="Calibrate…", command=self._on_calibrate)
        self._menu.add_command(label="Pause / Resume", command=self._on_toggle)
        self._menu.add_separator()
        self._menu.add_command(label="Quit", command=self._on_quit)

        self._drag = (0, 0)
        for widget in (self.root, self._label):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
            widget.bind("<ButtonPress-3>", self._show_menu)

        self._poll()

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _drag_start(self, event):
        self._drag = (event.x_root - self.root.winfo_x(),
                      event.y_root - self.root.winfo_y())

    def _drag_move(self, event):
        self.root.geometry(
            f"+{event.x_root - self._drag[0]}+{event.y_root - self._drag[1]}"
        )

    def _show_menu(self, event):
        self._menu.tk_popup(event.x_root, event.y_root)

    # ── Refresh ────────────────────────────────────────────────────────────────
    def _poll(self):
        state = self._get_state()
        if not state.get("active", True):
            # Paused: no point showing detection info.
            self._label.config(text="⏸ Paused", fg="#e0a030")
        elif state.get("poe2_focused", False):
            self._label.config(text="◆ POE2 detected", fg="#50e050")
        else:
            self._label.config(text="◇ POE2 not detected", fg="#666666")
        self.root.after(200, self._poll)

    def run(self):
        self.root.mainloop()
