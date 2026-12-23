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
        user_id = self._choose_profile()
        # Aucun profil sélectionné
        if user_id is None:
            self.view.destroy()
            return
        self.view.show()
        self.db.mark_used(user_id)
        self.user = self.db.get_user(user_id)
        self.view.set_user(self.user.pseudo)
        sessions = self.db.list_sessions(self.user.id)
        self.view.set_sessions(sessions)
        if sessions:
            self.session_selected(sessions[0]["id"])

    def _choose_profile(self):
        """Renvoie l'id du profil choisi ou créé, None si la fenêtre est fermée."""
        profiles = self.db.list_profiles()
        for p in profiles:                          # chemins relatifs → complets
            if p["photo_path"]:
                p["photo_path"] = str(self.profile_dir / p["photo_path"])

        error, previous = None, None
        while True:
            answer = self.view.ask_profile(profiles, error, previous)
            if answer is None:
                return None
            action, value = answer
            if action == "select":
                return value
            try:
                return self._create_profile(value, profiles)
            except ValueError as exc:
                error, previous = str(exc), value

    def _create_profile(self, raw, profiles):
        form = dict(raw)
        photo = form.pop("photo_path", "")
        profile = Profile.from_form(form)
        # Chaque pseudo a son dossier (Windows ignore la casse)
        if any(p["pseudo"].casefold() == profile.pseudo.casefold() for p in profiles):
            raise ValueError("Ce pseudo existe déjà.")
        profile.id = self.db.create_user(profile)
        if photo:
            self._save_photo(profile, Path(photo))
        return profile.id

    def _save_photo(self, profile, source):
        """Copie la photo dans le dossier du profil, qui reste créé même si la copie échoue."""
        relative = Path(profile.pseudo) / f"photo{source.suffix.lower()}"
        target = self.profile_dir / relative
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        except OSError as exc:
            self.view.show_error("Photo non enregistrée", str(exc))
            return
        self.db.set_photo(profile.id, relative.as_posix())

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