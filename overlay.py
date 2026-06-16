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

        # Drag & drop
        self._drag_x = 0
        self._drag_y = 0
        self.root.bind("<ButtonPress-1>",   self._drag_start)
        self.root.bind("<B1-Motion>",       self._drag_move)
        self._label.bind("<ButtonPress-1>", self._drag_start)
        self._label.bind("<B1-Motion>",     self._drag_move)

        self._poll()

    def _poll(self):
        poe2 = self._get_state().get("poe2_focused", False)
        if poe2:
            self._label.config(text="◆ POE2 detected", fg="#50e050")
        else:
            self._label.config(text="◇ POE2 not detected", fg="#666666")
        self.root.after(200, self._poll)

    def _drag_start(self, event):
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _drag_move(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def run(self):
        self.root.mainloop()
