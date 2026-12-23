from .profile import Profile
from .training_load import LoadResult

from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd


class Database:
    def __init__(self, path):
        path = Path(path) # Use the provided path or default to "database.duckdb"
        path.parent.mkdir(parents=True, exist_ok=True) # Create the parent directory if it doesn't exist
        self.conn = duckdb.connect(str(path)) # Connect to the database
        self._create_schema() # Create the schema if it doesn't exist

    def _create_schema(self):
        """Create the database schema if it doesn't exist."""
        c = self.conn
        c.execute("CREATE SEQUENCE IF NOT EXISTS users_id_seq START 1")
        c.execute("CREATE SEQUENCE IF NOT EXISTS sessions_id_seq START 1")
        # Create the tables users
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY DEFAULT nextval('users_id_seq'),
                pseudo TEXT NOT NULL,
                age INTEGER NOT NULL,
                fcmax INTEGER, fcrepos INTEGER, sv1 INTEGER, sv2 INTEGER
            )""")
        # Colonnes ajoutées après coup : toujours APRÈS la création de la table
        c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS photo_path VARCHAR")
        c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS use_count INTEGER DEFAULT 0")
        # Create the tables sessions
        c.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY DEFAULT nextval('sessions_id_seq'),
                user_id INTEGER NOT NULL,
                date TIMESTAMP,
                source_file TEXT,
                duration_min DOUBLE, avg_hr DOUBLE, max_hr SMALLINT,
                fcmax_used DOUBLE,
                trimp_edwards DOUBLE
            )""")
        #Create the tables hr_samples
        c.execute("""
            CREATE TABLE IF NOT EXISTS hr_samples (
                session_id INTEGER NOT NULL,
                time DOUBLE NOT NULL,
                heart_rate SMALLINT
            )""")

    # User methods

    def list_profiles(self) -> list:
        rows = self.conn.execute(
            "SELECT id, pseudo, photo_path, use_count FROM users ORDER BY id").fetchall()
        return [dict(zip(("id", "pseudo", "photo_path", "use_count"), r)) for r in rows]

    def get_user(self, user_id: int) -> Optional[Profile]:
        """Get a user from its ID."""
        row = self.conn.execute(
            "SELECT id, pseudo, age, fcmax, fcrepos, sv1, sv2 FROM users WHERE id = ?",
            [user_id]).fetchone()
        if row is None:
            return None
        return Profile(id=row[0], pseudo=row[1], age=row[2], fcmax=row[3],
                       fcrepos=row[4], sv1=row[5], sv2=row[6])

    def create_user(self, p: Profile) -> int:
        """Insert a new user into the database and return the new user's ID."""
        return self.conn.execute(
            "INSERT INTO users (pseudo, age, fcmax, fcrepos, sv1, sv2) VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            [p.pseudo, p.age, p.fcmax, p.fcrepos, p.sv1, p.sv2]).fetchone()[0]

    def set_photo(self, user_id: int, photo_path: str):
        self.conn.execute("UPDATE users SET photo_path = ? WHERE id = ?", [photo_path, user_id])

    def mark_used(self, user_id: int):
        self.conn.execute(
            "UPDATE users SET use_count = COALESCE(use_count, 0) + 1 WHERE id = ?", [user_id])

    # Session methods

    def add_session(self, user_id: int, date, source_file: str, samples: pd.DataFrame) -> int:
        """Insère la séance et toutes ses mesures dans une seule transaction."""
        self.conn.execute("BEGIN")
        try:
            session_id = self.conn.execute(
                "INSERT INTO sessions (user_id, date, source_file) VALUES (?, ?, ?) RETURNING id",
                [user_id, date, source_file]).fetchone()[0]
            rows = samples[["time", "heart_rate"]].assign(session_id=session_id)
            self.conn.register("samples_df", rows)
            self.conn.execute(
                "INSERT INTO hr_samples (session_id, time, heart_rate) "
                "SELECT session_id, time, heart_rate FROM samples_df")
            self.conn.unregister("samples_df")
            self.conn.execute("COMMIT")
            return session_id
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def save_metrics(self, session_id: int, r: LoadResult):
        self.conn.execute(
            "UPDATE sessions SET duration_min = ?, avg_hr = ?, max_hr = ?, fcmax_used = ?, "
            "trimp_edwards = ? WHERE id = ?",
            [r.duration_min, r.avg_hr, r.max_hr, r.fcmax_used, r.trimp, session_id])

    def list_sessions(self, user_id: int) -> list:
        rows = self.conn.execute(
            "SELECT id, date, trimp_edwards FROM sessions WHERE user_id = ? "
            "ORDER BY date DESC, id DESC", [user_id]).fetchall()
        return [{"id": r[0], "date": r[1], "trimp_edwards": r[2]} for r in rows]

    def get_session(self, session_id: int) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT id, user_id, date, source_file, fcmax_used, trimp_edwards "
            "FROM sessions WHERE id = ?", [session_id]).fetchone()
        if row is None:
            return None
        return dict(zip(["id", "user_id", "date", "source_file", "fcmax_used", "trimp_edwards"], row))

    # Hr_sample methods

    def get_samples(self, session_id: int) -> pd.DataFrame:
        return self.conn.execute(
            "SELECT time, heart_rate FROM hr_samples WHERE session_id = ? ORDER BY time",
            [session_id]).fetchdf()

    def close(self):
        self.conn.close()