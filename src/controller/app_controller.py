"""Contrôleur : orchestre profil → import → stockage → calcul → affichage.

Il ne dépend pas de Tkinter : la vue est injectée et doit fournir
ask_profile, ask_file, ask_date, show_error, set_user, set_sessions, show_session, close.
"""
import shutil
from pathlib import Path

from src.model.database import Database
from src.model.importer import ImportErrorHR, parse_file
from src.model.profile import Profile
from src.model.training_load import compute_edwards, reference_fcmax


class AppController:
    def __init__(self, db: Database, view, profile_dir):
        self.db = db
        self.view = view
        self.profile_dir = Path(profile_dir)
        self.user = None

    # ------------------------------------------------ 1. profil
    def start(self):
        self.user = self.db.get_user()
        if self.user is None:                       # premier lancement
            profile = self._ask_profile_until_valid()
            if profile is None:                     # fenêtre fermée : on quitte
                self.view.close()
                return
            profile.id = self.db.create_user(profile)
            self.user = profile
        self.view.set_user(self.user.pseudo)
        sessions = self.db.list_sessions(self.user.id)
        self.view.set_sessions(sessions)
        if sessions:
            self.session_selected(sessions[0]["id"])

    def _ask_profile_until_valid(self):
        error, previous = None, None
        while True:
            raw = self.view.ask_profile(error, previous)
            if raw is None:
                return None
            try:
                return Profile.from_form(raw)
            except ValueError as exc:
                error, previous = str(exc), raw

    # ------------------------------------------------ 2-3-4-5. import → stockage → calcul → affichage
    def import_requested(self):
        path = self.view.ask_file()
        if not path:
            return
        try:
            parsed = parse_file(path)
        except ImportErrorHR as exc:
            self.view.show_error("Import impossible", str(exc))
            return

        date = parsed.session_date
        if date is None:                            # pas de date dans le fichier : on la demande
            date = self.view.ask_date()
            if date is None:
                return

        raw_path = self._unique_raw_path(date, Path(path).suffix.lower())
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, raw_path)                # fichier brut conservé tel quel
        try:
            source = raw_path.relative_to(self.profile_dir).as_posix()
            session_id = self.db.add_session(self.user.id, date, source, parsed.samples)
            ref = reference_fcmax(self.user.age, self.user.fcmax)
            result = compute_edwards(parsed.samples, ref)
            self.db.save_metrics(session_id, result)
        except Exception as exc:
            raw_path.unlink(missing_ok=True)
            self.view.show_error("Erreur d'enregistrement", str(exc))
            return

        self.view.set_sessions(self.db.list_sessions(self.user.id), selected_id=session_id)
        self.view.show_session(date, result, parsed.samples)

    def session_selected(self, session_id):
        session = self.db.get_session(session_id)
        if session is None:
            return
        samples = self.db.get_samples(session_id)
        # On réutilise la FCmax de la séance pour retrouver exactement le TRIMP enregistré
        ref = session["fcmax_used"] or reference_fcmax(self.user.age, self.user.fcmax)
        self.view.show_session(session["date"], compute_edwards(samples, ref), samples)

    def _unique_raw_path(self, date, suffix) -> Path:
        folder = self.profile_dir / self.user.pseudo
        base = date.strftime("%Y-%m-%d")
        candidate, n = folder / f"{base}{suffix}", 2
        while candidate.exists():                   # deux séances le même jour
            candidate = folder / f"{base}_{n}{suffix}"
            n += 1
        return candidate
