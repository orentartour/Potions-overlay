import tkinter as tk


class OverlayWindow:
    def __init__(self, get_state_fn, on_toggle_fn, on_quit_fn):
        self._get_state = get_state_fn
        self._on_quit   = on_quit_fn

        self.root = tk.Tk()
        self.root.title("")
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.80)
        self.root.configure(bg="#111111")
        self.root.resizable(False, False)
        self.root.geometry("180x28+1680+10")
        self.root.protocol("WM_DELETE_WINDOW", on_quit_fn)
        self.root.overrideredirect(True)  # pas de barre de titre

        self._label = tk.Label(
            self.root, text="", bg="#111111",
            font=("Consolas", 10, "bold"), padx=8,
        )
        self._label.pack(fill="both", expand=True)

        self._poll()

    def _poll(self):
        poe2 = self._get_state().get("poe2_focused", False)
        if poe2:
            self._label.config(text="◆ POE2 detected", fg="#50e050")
        else:
            self._label.config(text="◇ POE2 not detected", fg="#666666")
        self.root.after(200, self._poll)

    def run(self):
        self.root.mainloop()
