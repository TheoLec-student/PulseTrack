"""Fenêtre de profil : sélection au lancement, ou création."""
import tkinter as tk
from tkinter import ttk, filedialog

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

FIELDS = [
    ("pseudo", "Pseudo *"), ("age", "Âge *"),
    ("fcmax", "FCmax (bpm)"), ("fcrepos", "FCrepos (bpm)"),
    ("sv1", "SV1 (bpm)"), ("sv2", "SV2 (bpm)"),
]
MAX_CARDS = 5
PHOTO_SIZE = 96


class ProfileWindow(tk.Toplevel):
    """result vaut ("select", id), ("create", données) ou None (fermé)."""

    def __init__(self, parent, profiles=None, error=None, defaults=None):
        super().__init__(parent)
        self.state("zoomed")
        self.resizable(False, False)
        # transient sur une fenêtre masquée rendrait celle-ci invisible
        if parent.winfo_viewable():
            self.transient(parent)

        self.result = None
        # Les plus utilisés en premier (de gauche à droite)
        self.profiles = sorted(profiles or [],
                               key=lambda p: p.get("use_count") or 0, reverse=True)
        self._images = []  # Tk perd les images si on ne garde pas de référence
        self._frame = None
        keys = [key for key, _ in FIELDS] + ["photo_path"]
        self.vars = {k: tk.StringVar(value=(defaults or {}).get(k, "")) for k in keys}

        self.bind("<Escape>", lambda _e: self.destroy())
        if not self.profiles or error or defaults:
            self._show_create(error)
        else:
            self._show_select()

        self.wait_visibility()
        self.grab_set()

    # ---------- Vues ----------

    def _new_frame(self, title):
        if self._frame:
            self._frame.destroy()
        self.unbind("<Return>")
        self.title(title)
        self._frame = ttk.Frame(self, padding=16)
        self._frame.pack()
        return self._frame

    def _show_select(self):
        frame = self._new_frame("Choisir un profil")
        self._images.clear()
        ttk.Label(frame, text="Qui s'entraîne ?",
                  font=("TkDefaultFont", 14, "bold")).pack(pady=(0, 12))
        row = ttk.Frame(frame)
        row.pack()

        for profile in self.profiles[:MAX_CARDS]:
            image = self._photo(profile)
            tk.Button(row, text=self._short(profile["pseudo"]), image=image,
                      compound="top", width=120, height=140, cursor="hand2",
                      command=lambda pid=profile["id"]: self._select(pid)
                      ).pack(side="left", padx=6)

        side = ttk.Frame(row)
        side.pack(side="left", padx=(12, 0))
        tk.Button(side, text="+", font=("TkDefaultFont", 24), width=3, cursor="hand2",
                  command=self._show_create).pack(pady=4)

        others = self.profiles[MAX_CARDS:]
        if others:
            menu = tk.Menu(self, tearoff=False)
            for profile in others:
                menu.add_command(label=profile["pseudo"],
                                 command=lambda pid=profile["id"]: self._select(pid))
            more = tk.Button(side, text="…", font=("TkDefaultFont", 24), width=3,
                             cursor="hand2")
            more.configure(command=lambda: menu.tk_popup(
                more.winfo_rootx(), more.winfo_rooty() + more.winfo_height()))
            more.pack(pady=4)

    def _show_create(self, error=None):
        frame = self._new_frame("Créer mon profil")
        ttk.Label(frame, text="Crée ton profil pour commencer.",
                  font=("TkDefaultFont", 11, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 8))
        if error:
            ttk.Label(frame, text=error, foreground="#c0392b", wraplength=300).grid(
                row=1, column=0, columnspan=2, pady=(0, 8))

        first_entry = None
        for i, (key, label) in enumerate(FIELDS):
            if i == 2:
                ttk.Separator(frame).grid(row=4, column=0, columnspan=2, sticky="ew", pady=6)
            row = i + 2 + (1 if i >= 2 else 0)
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=3, padx=(0, 12))
            entry = ttk.Entry(frame, textvariable=self.vars[key], width=22)
            entry.grid(row=row, column=1, pady=3)
            first_entry = first_entry or entry

        ttk.Label(frame, text="Photo").grid(row=9, column=0, sticky="w", pady=3)
        photo_row = ttk.Frame(frame)
        photo_row.grid(row=9, column=1, sticky="ew")
        ttk.Entry(photo_row, textvariable=self.vars["photo_path"], width=14,
                  state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(photo_row, text="Choisir", width=8,
                   command=self._browse).pack(side="left", padx=(4, 0))

        ttk.Label(frame, text="* obligatoire, les autres champs sont optionnels",
                  foreground="gray").grid(row=10, column=0, columnspan=2, pady=(6, 10))

        buttons = ttk.Frame(frame)
        buttons.grid(row=11, column=0, columnspan=2)
        ttk.Button(buttons, text="Créer le profil", command=self._create).pack(side="left", padx=4)
        if self.profiles:
            ttk.Button(buttons, text="Retour", command=self._show_select).pack(side="left", padx=4)
        else:
            ttk.Button(buttons, text="Annuler", command=self.destroy).pack(side="left", padx=4)

        self.bind("<Return>", lambda _e: self._create())
        first_entry.focus_set()

    # ---------- Actions ----------

    def _photo(self, profile):
        """Photo du profil, ou son initiale si absente ou illisible."""
        size = (PHOTO_SIZE, PHOTO_SIZE)
        image = None
        if profile.get("photo_path"):
            try:
                with Image.open(profile["photo_path"]) as source:
                    image = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"), size)
            except OSError:
                pass
        if image is None:
            image = Image.new("RGB", size, "#2f6f8f")
            ImageDraw.Draw(image).text(
                (PHOTO_SIZE / 2, PHOTO_SIZE / 2), profile["pseudo"][:1].upper(),
                fill="white", anchor="mm", font=ImageFont.load_default(size=44))
        photo = ImageTk.PhotoImage(image, master=self)
        self._images.append(photo)
        return photo

    @staticmethod
    def _short(text):
        return text if len(text) <= 14 else text[:13] + "…"

    def _browse(self):
        path = filedialog.askopenfilename(
            parent=self, title="Choisir une photo",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp")])
        if path:
            self.vars["photo_path"].set(path)

    def _select(self, profile_id):
        self.result = ("select", profile_id)
        self.destroy()

    def _create(self):
        self.result = ("create", {key: var.get() for key, var in self.vars.items()})
        self.destroy()

    @classmethod
    def ask(cls, parent, profiles=None, error=None, defaults=None):
        dialog = cls(parent, profiles, error, defaults)
        parent.wait_window(dialog)
        return dialog.result