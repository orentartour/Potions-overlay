"""
First-run setup wizard.

Walks a new user through configuring the app for their own screen:
  1. Welcome
  2. Flask keys (life / mana) — supports any keyboard layout
  3. Calibration (the 4-point picker)
  4. Done — explains the lightweight everyday behaviour

Runs standalone (own Tk root) on first launch, or as a Toplevel when reopened
from the overlay menu. On finish it flips Settings.configured to True and
persists everything, so subsequent launches go straight to the overlay.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from . import settings as S
from .calibrator import Calibrator

BG = "#1a1a1a"
FG = "#dddddd"
ACCENT = "#50e050"
MUTED = "#888888"


class Onboarding:
    def __init__(
        self,
        cfg: S.Settings,
        master: Optional[tk.Misc] = None,
        on_finish: Optional[Callable[[], None]] = None,
    ):
        self.cfg = cfg
        self.on_finish = on_finish
        self.completed = False
        self._standalone = master is None

        # If the app was already configured (menu re-run), calibration exists.
        self._calibrated = cfg.configured

        self.win = tk.Tk() if self._standalone else tk.Toplevel(master)
        self.win.title("PotionOverlay — Configuration")
        self.win.configure(bg=BG)
        self.win.resizable(False, False)
        self.win.geometry(self._center(580, 440))

        self._health_key = tk.StringVar(value=cfg.health_key)
        self._mana_key = tk.StringVar(value=cfg.mana_key)
        self._capturing: Optional[str] = None

        self._content = tk.Frame(self.win, bg=BG)
        self._content.pack(fill="both", expand=True, padx=24, pady=(20, 8))

        nav = tk.Frame(self.win, bg=BG)
        nav.pack(fill="x", padx=24, pady=(0, 16))
        self._back_btn = tk.Button(nav, text="◀ Retour", command=self._back,
                                   bg="#333", fg="white", relief="flat", padx=10, pady=5)
        self._next_btn = tk.Button(nav, text="Suivant ▶", command=self._next,
                                   bg="#226622", fg="white", relief="flat", padx=10, pady=5)
        self._back_btn.pack(side="left")
        self._next_btn.pack(side="right")

        self._pages = [self._page_welcome, self._page_keys,
                       self._page_calibrate, self._page_done]
        self._index = 0
        self._show_page()

        self.win.protocol("WM_DELETE_WINDOW", self._on_close)
        if self._standalone:
            self.win.mainloop()

    # ── Geometry helper ───────────────────────────────────────────────────────
    def _center(self, w: int, h: int) -> str:
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        return f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 3}"

    # ── Navigation ────────────────────────────────────────────────────────────
    def _show_page(self):
        for widget in self._content.winfo_children():
            widget.destroy()
        self._pages[self._index]()
        self._refresh_nav()

    def _refresh_nav(self):
        self._back_btn.config(state="normal" if self._index > 0 else "disabled")
        last = self._index == len(self._pages) - 1
        if last:
            self._next_btn.config(text="Terminer ✓", command=self._finish, state="normal")
        else:
            # Calibration page (index 2) gates Next until calibrated
            gate = self._index == 2 and not self._calibrated
            self._next_btn.config(text="Suivant ▶", command=self._next,
                                  state="disabled" if gate else "normal")

    def _back(self):
        if self._index > 0:
            self._index -= 1
            self._show_page()

    def _next(self):
        if self._index == 1:
            self._commit_keys()
        if self._index < len(self._pages) - 1:
            self._index += 1
            self._show_page()

    # ── Pages ─────────────────────────────────────────────────────────────────
    def _title(self, text):
        tk.Label(self._content, text=text, bg=BG, fg="white",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 10))

    def _body(self, text):
        tk.Label(self._content, text=text, bg=BG, fg=FG, justify="left",
                 font=("Segoe UI", 10), wraplength=520).pack(anchor="w", pady=2)

    def _page_welcome(self):
        self._title("Bienvenue dans PotionOverlay 🧪")
        self._body(
            "Ce petit outil surveille tes orbes de vie et de mana dans "
            "Path of Exile 2, et boit automatiquement les flasques quand un "
            "niveau descend trop bas — uniquement quand POE2 est au premier plan."
        )
        self._body("")
        self._body(
            "On va le configurer pour TON écran en 3 étapes rapides :\n"
            "   1.  Tes touches de flasque\n"
            "   2.  La position de tes orbes (vie + mana)\n"
            "   3.  C'est tout !"
        )
        self._body("")
        tk.Label(self._content,
                 text="Une fois configuré, tu n'auras plus qu'à lancer l'appli : une\n"
                      "petite fenêtre indiquera si POE2 est détecté, et rien d'autre.",
                 bg=BG, fg=MUTED, justify="left", font=("Segoe UI", 9, "italic"),
                 ).pack(anchor="w", pady=(12, 0))

    def _page_keys(self):
        self._title("Étape 1 — Tes touches de flasque")
        self._body(
            "Quelle touche bois ta flasque de VIE, et laquelle pour la MANA ?\n"
            "Clique sur « Capturer » puis appuie sur la touche, ou tape-la "
            "directement dans le champ."
        )
        self._body("")

        grid = tk.Frame(self._content, bg=BG)
        grid.pack(anchor="w", pady=8)
        self._key_row(grid, 0, "❤ Vie  :", self._health_key, "health", "#e05050")
        self._key_row(grid, 1, "🔷 Mana :", self._mana_key, "mana", "#5090e0")

        self._capture_hint = tk.Label(self._content, text="", bg=BG, fg=ACCENT,
                                      font=("Segoe UI", 9, "italic"))
        self._capture_hint.pack(anchor="w", pady=(10, 0))

    def _key_row(self, parent, row, label, var, which, color):
        tk.Label(parent, text=label, bg=BG, fg=color,
                 font=("Consolas", 12, "bold")).grid(row=row, column=0, sticky="w", pady=6)
        entry = tk.Entry(parent, textvariable=var, width=4, justify="center",
                         font=("Consolas", 14), bg="#222", fg="white",
                         insertbackground="white", relief="flat")
        entry.grid(row=row, column=1, padx=10)
        tk.Button(parent, text="Capturer", command=lambda: self._capture_key(which),
                  bg="#444", fg="white", relief="flat", padx=8
                  ).grid(row=row, column=2, padx=4)

    def _capture_key(self, which):
        self._capturing = which
        self._capture_hint.config(text="→ Appuie sur la touche…")
        self.win.bind("<Key>", self._on_key_capture)

    def _on_key_capture(self, event):
        if not self._capturing:
            return
        ch = event.char
        if ch and ch.isprintable() and ch != " ":
            (self._health_key if self._capturing == "health" else self._mana_key).set(ch)
            self._capture_hint.config(text=f"✓ Touche enregistrée : {ch!r}")
        else:
            self._capture_hint.config(text="✗ Touche non valide, réessaie")
        self._capturing = None
        self.win.unbind("<Key>")

    def _commit_keys(self):
        h = (self._health_key.get() or "&")[:1]
        m = (self._mana_key.get() or "é")[:1]
        self.cfg.health_key = h
        self.cfg.mana_key = m
        self._health_key.set(h)
        self._mana_key.set(m)

    def _page_calibrate(self):
        self._title("Étape 2 — Position de tes orbes")
        self._body(
            "On va repérer où se trouvent tes orbes à l'écran. Clique sur le "
            "bouton ci-dessous : une capture de ton écran s'ouvre et tu cliques "
            "4 points (sommet + niveau de déclenchement, pour la vie puis la mana)."
        )
        self._body("")
        self._body("Astuce : sois à 100% de vie et de mana au moment de la capture.")

        tk.Button(self._content, text="🎯  Ouvrir la calibration",
                  command=self._open_calibration, bg="#335", fg="white",
                  relief="flat", padx=14, pady=8, font=("Segoe UI", 11)
                  ).pack(anchor="w", pady=16)

        self._cal_status = tk.Label(
            self._content,
            text=("✓ Déjà calibré (tu peux recommencer si besoin)"
                  if self._calibrated else "○ Pas encore calibré"),
            bg=BG, fg=(ACCENT if self._calibrated else MUTED),
            font=("Segoe UI", 10, "bold"))
        self._cal_status.pack(anchor="w")

    def _open_calibration(self):
        Calibrator(self.cfg, master=self.win, on_done=self._on_calibrated)

    def _on_calibrated(self):
        self._calibrated = True
        if self._cal_status.winfo_exists():
            self._cal_status.config(text="✓ Calibration enregistrée !", fg=ACCENT)
        self._refresh_nav()

    def _page_done(self):
        self._title("C'est prêt ! 🎉")
        self._body(
            f"Tes flasques : vie = {self.cfg.health_key!r}   mana = {self.cfg.mana_key!r}"
        )
        self._body("")
        self._body(
            "À partir de maintenant, lance simplement PotionOverlay : une petite "
            "fenêtre apparaîtra en haut de l'écran indiquant si POE2 est détecté. "
            "C'est tout — ultra léger, ça tourne en fond."
        )
        self._body("")
        tk.Label(self._content,
                 text="Clic-droit sur cette fenêtre à tout moment pour :\n"
                      "   • Recalibrer\n"
                      "   • Mettre en pause / reprendre  (ou touche F6)\n"
                      "   • Quitter",
                 bg=BG, fg=MUTED, justify="left", font=("Segoe UI", 9),
                 ).pack(anchor="w", pady=(8, 0))

    # ── Finish / close ────────────────────────────────────────────────────────
    def _finish(self):
        self._commit_keys()
        self.cfg.configured = True
        S.save(self.cfg)
        self.completed = True
        if self.on_finish:
            self.on_finish()
        self.win.destroy()

    def _on_close(self):
        # Closing the wizard early leaves configured=False → it reappears later.
        self.win.destroy()


def run_onboarding(cfg: S.Settings) -> bool:
    """Run the wizard standalone (first launch). Returns True if completed."""
    return Onboarding(cfg).completed
