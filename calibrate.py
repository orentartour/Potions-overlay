"""
Calibration — 4 points sur les orbes.

Usage:
    py calibrate.py

Clics attendus (dans l'ordre) :
  1. Life MAX        — sommet du liquide vie à 100%
  2. Life ACTIVATION — niveau où tu veux que & se déclenche
  3. Mana MAX        — sommet du liquide mana à 100%
  4. Mana ACTIVATION — niveau où tu veux que é se déclenche
"""

import tkinter as tk
from tkinter import messagebox
import mss
import numpy as np
from PIL import Image, ImageTk
import re
import os

CLICK_LABELS = [
    ("Life MAX",        "#e05050"),
    ("Life ACTIVATION", "#ff9090"),
    ("Mana MAX",        "#5090e0"),
    ("Mana ACTIVATION", "#90c0ff"),
]

INSTRUCTIONS = (
    "Clics attendus dans l'ordre :\n"
    "  1. Life MAX        (sommet de l'orbe vie à 100%)\n"
    "  2. Life ACTIVATION (niveau où & se déclenche)\n"
    "  3. Mana MAX        (sommet de l'orbe mana à 100%)\n"
    "  4. Mana ACTIVATION (niveau où é se déclenche)\n\n"
    "Appuie sur 'Capturer' puis clique les 4 points."
)


def _find_primary(monitors):
    for m in monitors[1:]:
        if m.get("is_primary"):
            return m
    # fallback: monitor with left=0, top=0
    for m in monitors[1:]:
        if m["left"] == 0 and m["top"] == 0:
            return m
    return monitors[1]


class Calibrator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("POE2 Calibration — 4 points")
        self.root.configure(bg="#1a1a1a")
        self.root.resizable(True, True)

        self._clicks  = []   # list of (screen_x, screen_y)
        self._photo   = None
        self._scale   = 1.0
        self._monitor = None

        # ── Instructions ──────────────────────────────────────────────
        tk.Label(self.root, text=INSTRUCTIONS, justify="left", fg="#cccccc",
                 bg="#1a1a1a", font=("Consolas", 9)).pack(padx=10, pady=(8, 2))

        self._status = tk.Label(
            self.root,
            text="→ Clique sur 'Capturer l'écran'",
            fg="#ffcc00", bg="#1a1a1a", font=("Consolas", 10, "bold"),
        )
        self._status.pack(pady=2)

        # ── Buttons ───────────────────────────────────────────────────
        btn_frame = tk.Frame(self.root, bg="#1a1a1a")
        btn_frame.pack(pady=4)

        tk.Button(btn_frame, text="Capturer l'écran", command=self._capture,
                  bg="#444", fg="white", relief="flat", padx=8, pady=4
                  ).pack(side="left", padx=6)

        self._undo_btn = tk.Button(btn_frame, text="Annuler dernier", command=self._undo,
                                   bg="#444", fg="white", relief="flat", padx=8, pady=4,
                                   state="disabled")
        self._undo_btn.pack(side="left", padx=6)

        self._save_btn = tk.Button(btn_frame, text="Enregistrer", command=self._save,
                                   bg="#226622", fg="white", relief="flat", padx=8, pady=4,
                                   state="disabled")
        self._save_btn.pack(side="left", padx=6)

        # ── Canvas (scrollable) ───────────────────────────────────────
        canvas_frame = tk.Frame(self.root, bg="#1a1a1a")
        canvas_frame.pack(fill="both", expand=True, padx=4, pady=4)

        self._canvas = tk.Canvas(canvas_frame, bg="black",
                                 scrollregion=(0, 0, 1, 1))
        h_scroll = tk.Scrollbar(canvas_frame, orient="horizontal",
                                command=self._canvas.xview)
        v_scroll = tk.Scrollbar(canvas_frame, orient="vertical",
                                command=self._canvas.yview)
        self._canvas.configure(xscrollcommand=h_scroll.set,
                               yscrollcommand=v_scroll.set)

        h_scroll.pack(side="bottom", fill="x")
        v_scroll.pack(side="right",  fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._canvas.bind("<Button-1>", self._on_click)
        # Mouse-wheel scroll
        self._canvas.bind("<MouseWheel>",
                          lambda e: self._canvas.yview_scroll(-1 * (e.delta // 120), "units"))
        self._canvas.bind("<Shift-MouseWheel>",
                          lambda e: self._canvas.xview_scroll(-1 * (e.delta // 120), "units"))

        self.root.mainloop()

    # ── Capture ───────────────────────────────────────────────────────
    def _capture(self):
        self._clicks.clear()
        self._canvas.delete("all")

        with mss.mss() as sct:
            self._monitor = _find_primary(sct.monitors)
            shot = sct.grab(self._monitor)
            img  = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

        # Scale so that the image fits in ~80% of screen width/height
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        max_w = int(sw * 0.85)
        max_h = int(sh * 0.80)
        self._scale = min(max_w / img.width, max_h / img.height)

        disp_w = int(img.width  * self._scale)
        disp_h = int(img.height * self._scale)

        disp = img.resize((disp_w, disp_h), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(disp)

        self._canvas.config(width=min(disp_w, max_w), height=min(disp_h, max_h))
        self._canvas.configure(scrollregion=(0, 0, disp_w, disp_h))
        self._canvas.create_image(0, 0, anchor="nw", image=self._photo, tags="bg")

        self._update_status()

    # ── Click handler ─────────────────────────────────────────────────
    def _on_click(self, event):
        if self._photo is None or len(self._clicks) >= 4:
            return

        # Canvas coords (account for scroll offset)
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)

        # Convert to screen coordinates
        sx = int(cx / self._scale) + self._monitor["left"]
        sy = int(cy / self._scale) + self._monitor["top"]
        self._clicks.append((sx, sy))

        # Draw marker
        label, color = CLICK_LABELS[len(self._clicks) - 1]
        r = 6
        self._canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 fill=color, outline="white", width=1,
                                 tags=f"dot{len(self._clicks)}")
        self._canvas.create_text(cx + r + 4, cy, anchor="w",
                                 text=label, fill=color,
                                 font=("Consolas", 9, "bold"),
                                 tags=f"dot{len(self._clicks)}")

        # Draw vertical line to show the strip
        if len(self._clicks) == 2:
            self._draw_strip(0, "#e05050")
        elif len(self._clicks) == 4:
            self._draw_strip(2, "#5090e0")

        self._undo_btn.config(state="normal")
        if len(self._clicks) == 4:
            self._save_btn.config(state="normal")

        self._update_status()

    def _draw_strip(self, start_idx, color):
        """Draw a vertical line between two consecutive points."""
        (sx1, sy1), (sx2, sy2) = self._clicks[start_idx], self._clicks[start_idx + 1]
        cx1 = (sx1 - self._monitor["left"]) * self._scale
        cy1 = (sy1 - self._monitor["top"])  * self._scale
        cx2 = (sx2 - self._monitor["left"]) * self._scale
        cy2 = (sy2 - self._monitor["top"])  * self._scale
        self._canvas.create_line(cx1, cy1, cx2, cy2,
                                 fill=color, width=2, dash=(4, 3),
                                 tags=f"strip{start_idx}")

    # ── Undo ──────────────────────────────────────────────────────────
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

    # ── Status label ──────────────────────────────────────────────────
    def _update_status(self):
        n = len(self._clicks)
        if n < 4:
            label, color = CLICK_LABELS[n]
            self._status.config(text=f"→ Clic {n + 1}/4 : {label}", fg=color)
        else:
            self._status.config(text="✓ 4 points placés — clique Enregistrer", fg="#50e050")

    # ── Save ──────────────────────────────────────────────────────────
    def _save(self):
        if len(self._clicks) < 4:
            messagebox.showerror("Erreur", "4 points requis.")
            return

        (hx_max, hy_max), (hx_thr, hy_thr), (mx_max, my_max), (mx_thr, my_thr) = self._clicks

        cfg_path = os.path.join(os.path.dirname(__file__), "config.py")
        with open(cfg_path, "r", encoding="utf-8") as f:
            src = f.read()

        def replace_point(src, name, x, y):
            pattern = rf'{re.escape(name)}\s*=\s*\{{[^}}]*\}}'
            return re.sub(pattern, f'{name} = {{"x": {x}, "y": {y}}}', src)

        src = replace_point(src, "HEALTH_MAX_POINT",       hx_max, hy_max)
        src = replace_point(src, "HEALTH_THRESHOLD_POINT", hx_thr, hy_thr)
        src = replace_point(src, "MANA_MAX_POINT",         mx_max, my_max)
        src = replace_point(src, "MANA_THRESHOLD_POINT",   mx_thr, my_thr)

        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write(src)

        messagebox.showinfo(
            "Enregistré",
            f"config.py mis à jour !\n\n"
            f"Life MAX        ({hx_max}, {hy_max})\n"
            f"Life ACTIVATION ({hx_thr}, {hy_thr})\n"
            f"Mana MAX        ({mx_max}, {my_max})\n"
            f"Mana ACTIVATION ({mx_thr}, {my_thr})",
        )
        self.root.destroy()


if __name__ == "__main__":
    Calibrator()
