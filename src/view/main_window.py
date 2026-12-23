"""Fenêtre principale : import, liste des séances, training load et graphique FC."""
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .profile_window import ProfileWindow

ZONE_COLORS = ["#7fb3d5", "#82e0aa", "#f7dc6f", "#f0b27a", "#ec7063"]
ZONE_NAMES = ["Z1 Récupération", "Z2 Endurance", "Z3 Tempo", "Z4 Seuil", "Z5 Maximal"]


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PulseTrack")
        self.attributes("-fullscreen", True)
        self.bind("<Escape>", self._toggle_fullscreen)
        self.withdraw()  # on masque la fenêtre principale tant que le profil n'est pas choisi
        self.controller = None
        self._updating_list = False
        self._build()

    def _toggle_fullscreen(self, event=None):
        """Active ou désactive le plein écran."""
        self.attributes(
            "-fullscreen",
            not self.attributes("-fullscreen")
        )
    
    def set_controller(self, controller):
        self.controller = controller

    def show(self):
        """Affiche la fenêtre principale."""
        self.deiconify()
        self.lift()

    # ------------------------------------------------ construction
    def _build(self):
        top = ttk.Frame(self, padding=(12, 10))
        top.pack(fill="x")
        ttk.Button(top, text="Importer des données", command=lambda: self.controller.import_requested()
                   ).pack(side="left")
        self.user_label = ttk.Label(top, text="")
        self.user_label.pack(side="right")

        body = ttk.Frame(self, padding=(12, 0, 12, 12))
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 12))
        ttk.Label(left, text="Séances", font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        self.tree = ttk.Treeview(left, columns=("date", "trimp"), show="headings",
                                 height=20, selectmode="browse")
        self.tree.heading("date", text="Date")
        self.tree.heading("trimp", text="TRIMP")
        self.tree.column("date", width=140)
        self.tree.column("trimp", width=70, anchor="e")
        self.tree.pack(fill="y", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        self.load_label = ttk.Label(right, text="Training load (Edwards) : —",
                                    font=("TkDefaultFont", 20, "bold"))
        self.load_label.pack(anchor="w")
        self.detail_label = ttk.Label(right, text="Importe un fichier CSV pour commencer.",
                                      justify="left")
        self.detail_label.pack(anchor="w", pady=(2, 8))

        self.figure = Figure(figsize=(8, 4.6), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------ événements
    def _on_select(self, _event):
        if self._updating_list:
            return
        selection = self.tree.selection()
        if selection:
            self.controller.session_selected(int(selection[0]))

    # ------------------------------------------------ interface attendue par le contrôleur
    def ask_profile(self, profiles=None, error=None, previous=None):
        return ProfileWindow.ask(self, profiles, error, previous)

    def ask_file(self):
        return filedialog.askopenfilename(
            parent=self, title="Choisir un fichier de fréquence cardiaque",
            filetypes=[("Fichiers de FC", "*.csv *.gpx *.tcx *.json"), ("CSV", "*.csv"), ("Tous", "*.*")])

    def ask_date(self):
        while True:
            text = simpledialog.askstring(
                "Date de la séance",
                "Aucune date trouvée dans le fichier.\nDate de la séance (AAAA-MM-JJ) :", parent=self)
            if text is None:
                return None
            try:
                return datetime.strptime(text.strip(), "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Date invalide", "Format attendu : AAAA-MM-JJ (ex. 2026-12-18).",
                                     parent=self)

    def show_error(self, title, message):
        messagebox.showerror(title, message, parent=self)

    def set_user(self, pseudo):
        self.user_label.config(text=f"Profil : {pseudo}")

    def set_sessions(self, sessions, selected_id=None):
        self._updating_list = True
        self.tree.delete(*self.tree.get_children())
        for s in sessions:
            date = s["date"].strftime("%Y-%m-%d %H:%M") if s["date"] else "—"
            trimp = f"{s['trimp_edwards']:.0f}" if s["trimp_edwards"] is not None else "—"
            self.tree.insert("", "end", iid=str(s["id"]), values=(date, trimp))
        if selected_id is not None and self.tree.exists(str(selected_id)):
            self.tree.selection_set(str(selected_id))
        self._updating_list = False

    def show_session(self, date, result, samples):
        self.load_label.config(text=f"Training load (Edwards) : {result.trimp:.0f} UA")
        zones = "   ".join(f"Z{i + 1} : {m:.1f} min" for i, m in enumerate(result.minutes_per_zone))
        date_text = date.strftime("%d/%m/%Y %H:%M") if date else "—"
        self.detail_label.config(text=(
            f"{date_text}  •  durée {result.duration_min:.1f} min  •  FC moy. {result.avg_hr:.0f} bpm  •  "
            f"FC max {result.max_hr} bpm  •  FCmax de référence {result.fcmax_used:.0f} bpm\n{zones}"))

        self.ax.clear()
        for i, (low, high) in enumerate(result.zone_bounds):
            self.ax.axhspan(low, high, color=ZONE_COLORS[i], alpha=0.25,
                            label=f"{ZONE_NAMES[i]} ({low:.0f}–{high:.0f})")
        self.ax.plot(samples["time"] / 60, samples["heart_rate"], color="#1f4e79", linewidth=1.2)
        self.ax.axhline(result.avg_hr, color="red", linestyle="--", linewidth=1,
                        label=f"Moyenne : {result.avg_hr:.0f} bpm")
        self.ax.set_xlabel("Temps (min)")
        self.ax.set_ylabel("Fréquence cardiaque (bpm)")
        self.ax.set_title("Fréquence cardiaque et zones d'Edwards")
        self.ax.set_xlim(0, max(samples["time"].max() / 60, 0.1))
        self.ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
        self.figure.tight_layout()
        self.canvas.draw()

    def close(self):
        self.destroy()
