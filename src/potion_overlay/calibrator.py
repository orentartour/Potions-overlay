"""
4-point calibration GUI.

Clicks, in order:
  1. Life MAX        — top of the life liquid at 100%
  2. Life ACTIVATION — level where & should fire
  3. Mana MAX        — top of the mana liquid at 100%
  4. Mana ACTIVATION — level where é should fire

Writes the result into the shared Settings object and persists it to
settings.json. Can run standalone (own Tk root) or as a Toplevel of a running
app (so it can be launched from the overlay menu and apply live).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional

import mss
from PIL import Image, ImageTk

from . import settings as S

CLICK_LABELS = [
    ("Life MAX", "#e05050"),
    ("Life ACTIVATION", "#ff9090"),
    ("Mana MAX", "#5090e0"),
    ("Mana ACTIVATION", "#90c0ff"),
]

INSTRUCTIONS = (
    "Clics dans l'ordre :\n"
    "  1. Life MAX        (sommet de l'orbe vie à 100%)\n"
    "  2. Life ACTIVATION (niveau où & se déclenche)\n"
    "  3. Mana MAX        (sommet de l'orbe mana à 100%)\n"
    "  4. Mana ACTIVATION (niveau où é se déclenche)\n\n"
    "Appuie sur 'Capturer le bas de l'écran' puis clique les 4 points."
)

# Only show the bottom slice of the screen (the orbs live in the bottom
# corners). Generous margin above the orbs so they are never cut off.
CAPTURE_BOTTOM_FRACTION = 0.45


def _find_primary(monitors):
    for m in monitors[1:]:
        if m.get("is_primary"):
            return m
    for m in monitors[1:]:
        if m["left"] == 0 and m["top"] == 0:
            return m
    return monitors[1]


class Calibrator:
    def __init__(
        self,
        cfg: S.Settings,
        master: Optional[tk.Misc] = None,
        on_done: Optional[Callable[[], None]] = None,
    ):
        self.cfg = cfg
        self.on_done = on_done
        self._standalone = master is None

        self.win = tk.Tk() if self._standalone else tk.Toplevel(master)
        self.win.title("POE2 Calibration — 4 points")
        self.win.configure(bg="#1a1a1a")

        self._clicks: list[tuple[int, int]] = []
        self._photo = None
        self._scale = 1.0
        self._monitor = None
        self._crop_top = 0  # captured region's top offset within the monitor

        tk.Label(self.win, text=INSTRUCTIONS, justify="left", fg="#cccccc",
                 bg="#1a1a1a", font=("Consolas", 9)).pack(padx=10, pady=(8, 2))

        self._status = tk.Label(self.win, text="→ Clique sur 'Capturer l'écran'",
                                fg="#ffcc00", bg="#1a1a1a",
                                font=("Consolas", 10, "bold"))
        self._status.pack(pady=2)

        btns = tk.Frame(self.win, bg="#1a1a1a")
        btns.pack(pady=4)
        tk.Button(btns, text="Capturer le bas de l'écran", command=self._capture,
                  bg="#444", fg="white", relief="flat", padx=8, pady=4
                  ).pack(side="left", padx=6)
        self._undo_btn = tk.Button(btns, text="Annuler dernier", command=self._undo,
                                   bg="#444", fg="white", relief="flat",
                                   padx=8, pady=4, state="disabled")
        self._undo_btn.pack(side="left", padx=6)
        self._save_btn = tk.Button(btns, text="Enregistrer", command=self._save,
                                   bg="#226622", fg="white", relief="flat",
                                   padx=8, pady=4, state="disabled")
        self._save_btn.pack(side="left", padx=6)

        frame = tk.Frame(self.win, bg="#1a1a1a")
        frame.pack(fill="both", expand=True, padx=4, pady=4)
        self._canvas = tk.Canvas(frame, bg="black", scrollregion=(0, 0, 1, 1))
        h_scroll = tk.Scrollbar(frame, orient="horizontal", command=self._canvas.xview)
        v_scroll = tk.Scrollbar(frame, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)
        h_scroll.pack(side="bottom", fill="x")
        v_scroll.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._canvas.bind("<Button-1>", self._on_click)
        self._canvas.bind(
            "<MouseWheel>",
            lambda e: self._canvas.yview_scroll(-1 * (e.delta // 120), "units"),
        )
        self._canvas.bind(
            "<Shift-MouseWheel>",
            lambda e: self._canvas.xview_scroll(-1 * (e.delta // 120), "units"),
        )

        if self._standalone:
            self.win.mainloop()

    # ── Capture ───────────────────────────────────────────────────────────────
    def _capture(self):
        self._clicks.clear()
        self._canvas.delete("all")

        with mss.mss() as sct:
            self._monitor = _find_primary(sct.monitors)
            crop_h = int(self._monitor["height"] * CAPTURE_BOTTOM_FRACTION)
            self._crop_top = self._monitor["height"] - crop_h
            region = {
                "left": self._monitor["left"],
                "top": self._monitor["top"] + self._crop_top,
                "width": self._monitor["width"],
                "height": crop_h,
            }
            shot = sct.grab(region)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

        # Short wide banner → make it as large as the screen comfortably allows
        max_w = int(self.win.winfo_screenwidth() * 0.92)
        max_h = int(self.win.winfo_screenheight() * 0.82)
        self._scale = min(max_w / img.width, max_h / img.height)
        disp_w, disp_h = int(img.width * self._scale), int(img.height * self._scale)

        disp = img.resize((disp_w, disp_h), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(disp)
        self._canvas.config(width=min(disp_w, max_w), height=min(disp_h, max_h))
        self._canvas.configure(scrollregion=(0, 0, disp_w, disp_h))
        self._canvas.create_image(0, 0, anchor="nw", image=self._photo, tags="bg")
        self._update_status()

    # ── Click ─────────────────────────────────────────────────────────────────
    def _on_click(self, event):
        if self._photo is None or len(self._clicks) >= 4:
            return
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)
        sx = int(cx / self._scale) + self._monitor["left"]
        sy = int(cy / self._scale) + self._monitor["top"] + self._crop_top
        self._clicks.append((sx, sy))

        label, color = CLICK_LABELS[len(self._clicks) - 1]
        n = len(self._clicks)
        r = 6
        self._canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 fill=color, outline="white", width=1, tags=f"dot{n}")
        self._canvas.create_text(cx + r + 4, cy, anchor="w", text=label, fill=color,
                                 font=("Consolas", 9, "bold"), tags=f"dot{n}")
        if n == 2:
            self._draw_strip(0, "#e05050")
        elif n == 4:
            self._draw_strip(2, "#5090e0")

        self._undo_btn.config(state="normal")
        if n == 4:
            self._save_btn.config(state="normal")
        self._update_status()

    def _draw_strip(self, start_idx, color):
        (sx1, sy1), (sx2, sy2) = self._clicks[start_idx], self._clicks[start_idx + 1]
        cx1 = (sx1 - self._monitor["left"]) * self._scale
        cy1 = (sy1 - self._monitor["top"] - self._crop_top) * self._scale
        cx2 = (sx2 - self._monitor["left"]) * self._scale
        cy2 = (sy2 - self._monitor["top"] - self._crop_top) * self._scale
        self._canvas.create_line(cx1, cy1, cx2, cy2, fill=color, width=2,
                                 dash=(4, 3), tags=f"strip{start_idx}")

    def _undo(self):
        if not self._clicks:
            return
        n = len(self._clicks)
        self._clicks.pop()
        self._canvas.delete(f"dot{n}")
        if n in (2, 4):
            self._canvas.delete(f"strip{n - 2}")
        if not self._clicks:
            self._undo_btn.config(state="disabled")
        self._save_btn.config(state="disabled")
        self._update_status()

    def _update_status(self):
        n = len(self._clicks)
        if n < 4:
            label, color = CLICK_LABELS[n]
            self._status.config(text=f"→ Clic {n + 1}/4 : {label}", fg=color)
        else:
            self._status.config(text="✓ 4 points placés — clique Enregistrer", fg="#50e050")

    # ── Save ──────────────────────────────────────────────────────────────────
    def _save(self):
        if len(self._clicks) < 4:
            messagebox.showerror("Erreur", "4 points requis.")
            return
        (hmx, hmy), (htx, hty), (mmx, mmy), (mtx, mty) = self._clicks
        self.cfg.update(
            health_max_x=hmx, health_max_y=hmy,
            health_thr_x=htx, health_thr_y=hty,
            mana_max_x=mmx, mana_max_y=mmy,
            mana_thr_x=mtx, mana_thr_y=mty,
        )
        S.save(self.cfg)
        messagebox.showinfo(
            "Enregistré",
            f"Calibration sauvegardée !\n\n"
            f"Life MAX        ({hmx}, {hmy})\n"
            f"Life ACTIVATION ({htx}, {hty})\n"
            f"Mana MAX        ({mmx}, {mmy})\n"
            f"Mana ACTIVATION ({mtx}, {mty})",
        )
        if self.on_done:
            self.on_done()
        self.win.destroy()
