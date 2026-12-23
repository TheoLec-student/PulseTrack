"""Fenêtre de création de profil (premier lancement)."""
import tkinter as tk
from tkinter import ttk

FIELDS = [
    ("pseudo", "Pseudo *"), ("age", "Âge *"),
    ("fcmax", "FCmax (bpm)"), ("fcrepos", "FCrepos (bpm)"),
    ("sv1", "SV1 (bpm)"), ("sv2", "SV2 (bpm)"),
]


class ProfileWindow(tk.Toplevel):
    def __init__(self, parent, error=None, defaults=None):
        super().__init__(parent)
        self.title("Créer mon profil")
        self.resizable(False, False)
        self.transient(parent)
        self.result = None
        self.vars = {key: tk.StringVar(value=(defaults or {}).get(key, "")) for key, _ in FIELDS}

        frame = ttk.Frame(self, padding=16)
        frame.pack()
        ttk.Label(frame, text="Bienvenue ! Crée ton profil pour commencer.",
                  font=("TkDefaultFont", 11, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 8))
        if error:
            ttk.Label(frame, text=error, foreground="#c0392b", wraplength=300).grid(
                row=1, column=0, columnspan=2, pady=(0, 8))

        first_entry = None
        for i, (key, label) in enumerate(FIELDS):
            if i == 2:
                ttk.Separator(frame).grid(row=i + 2, column=0, columnspan=2, sticky="ew", pady=6)
            row = i + 2 + (1 if i >= 2 else 0)
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=3, padx=(0, 12))
            entry = ttk.Entry(frame, textvariable=self.vars[key], width=22)
            entry.grid(row=row, column=1, pady=3)
            first_entry = first_entry or entry
        ttk.Label(frame, text="* obligatoire — les autres champs sont optionnels",
                  foreground="gray").grid(row=10, column=0, columnspan=2, pady=(6, 10))

        buttons = ttk.Frame(frame)
        buttons.grid(row=11, column=0, columnspan=2)
        ttk.Button(buttons, text="Créer le profil", command=self._ok).pack(side="left", padx=4)
        ttk.Button(buttons, text="Annuler", command=self.destroy).pack(side="left", padx=4)

        self.bind("<Return>", lambda _e: self._ok())
        self.bind("<Escape>", lambda _e: self.destroy())
        first_entry.focus_set()
        self.wait_visibility()
        self.grab_set()

    def _ok(self):
        self.result = {key: var.get() for key, var in self.vars.items()}
        self.destroy()

    @classmethod
    def ask(cls, parent, error=None, defaults=None):
        dialog = cls(parent, error, defaults)
        parent.wait_window(dialog)
        return dialog.result
