"""Lecture, détection des colonnes et nettoyage d'un fichier de fréquence cardiaque.

Formats lus aujourd'hui : .csv. Pour ajouter .gpx / .tcx / .json : écrire une fonction
`_parse_xxx(path) -> ParsedFile` et l'enregistrer dans READERS.
"""
import re
import unicodedata
import warnings
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

# Noms de colonnes reconnus (comparés sans accent ni casse)
HR_ALIASES = ["frequence cardiaque", "heart_rate_bpm", "heart_rate", "heart rate", "heart-rate",
              "heartrate", "hr_bpm", "heart", "pulse", "pouls", "bpm", "hr", "fc"]
TIME_ALIASES = ["time", "temps", "secs", "seconds", "secondes", "elapsed", "heure",
                "timestamp", "datetime", "t"]
DATE_ALIASES = ["date", "datetime", "timestamp", "jour", "day", "date-heure", "jour-heure"]

HR_MIN, HR_MAX = 30, 250   # valeurs hors de cette plage = capteur défaillant


class ImportErrorHR(ValueError):
    """Erreur d'import avec un message lisible par l'utilisateur."""


class UnsupportedFormatError(ImportErrorHR):
    pass


class MissingColumnError(ImportErrorHR):
    pass


@dataclass
class ParsedFile:
    samples: pd.DataFrame            # colonnes : time (s, depuis le début), heart_rate (bpm)
    session_date: Optional[datetime]  # None si le fichier ne contient aucune date


def parse_file(path) -> ParsedFile:
    suffix = Path(path).suffix.lower()
    reader = READERS.get(suffix)
    if reader is None:
        supported = ", ".join(sorted(READERS))
        raise UnsupportedFormatError(
            f"Le format « {suffix or 'inconnu'} » n'est pas encore supporté (formats lus : {supported}).")
    return reader(path)


# ---------------------------------------------------------------- CSV
def _normalize(name) -> str:
    text = unicodedata.normalize("NFKD", str(name))
    return "".join(c for c in text if not unicodedata.combining(c)).strip().lower()


def _find_column(columns, aliases, exclude=()):
    """Cherche d'abord une correspondance exacte, puis (alias >= 4 lettres) une inclusion.
    L'exact évite les faux positifs : l'alias « t » ne doit pas matcher « heart_rate »."""
    names = {c: _normalize(c) for c in columns if c not in exclude}
    for alias in aliases:
        for col, norm in names.items():
            if norm == alias:
                return col
    for alias in aliases:
        if len(alias) >= 4:
            for col, norm in names.items():
                if alias in norm:
                    return col
    return None


def _series_to_seconds(s: pd.Series):
    """Convertit une colonne en secondes depuis le début.
    Renvoie (secondes, datetime de début ou None), ou None si la colonne n'est pas un temps."""
    num = pd.to_numeric(s, errors="coerce")
    if num.notna().mean() >= 0.9:                       # 0, 1, 2... (secondes)
        return num - num.min(), None

    txt = s.astype(str).str.strip()
    if txt.str.fullmatch(r"\d{1,3}:\d{2}(:\d{2}(\.\d+)?)?").mean() >= 0.9:   # 00:12:30 ou 12:30
        full = txt.where(txt.str.count(":") == 2, "00:" + txt)
        secs = pd.to_timedelta(full, errors="coerce").dt.total_seconds()
        return secs - secs.min(), None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dt = pd.to_datetime(s, errors="coerce", utc=True).dt.tz_localize(None)
    if dt.notna().mean() >= 0.9:                        # 2017-01-31 18:36:44
        return (dt - dt.min()).dt.total_seconds(), dt.min().to_pydatetime()
    return None


def _parse_csv(path) -> ParsedFile:
    try:
        df = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    except Exception as exc:
        raise ImportErrorHR(f"Impossible de lire le CSV : {exc}") from exc

    hr_col = _find_column(df.columns, HR_ALIASES)
    if hr_col is None:
        raise MissingColumnError(
            f"Aucune colonne de fréquence cardiaque trouvée. Colonnes du fichier : {list(df.columns)}")

    time_col = _find_column(df.columns, TIME_ALIASES, exclude=[hr_col])
    date_col = _find_column(df.columns, DATE_ALIASES, exclude=[hr_col])

    seconds, start = None, None
    for col in dict.fromkeys(c for c in (time_col, date_col) if c is not None):
        converted = _series_to_seconds(df[col])
        if converted is not None and converted[0].nunique() > 1:
            seconds, start = converted
            break
    if seconds is None:
        raise MissingColumnError("Aucune colonne de temps exploitable (secondes, hh:mm:ss ou date-heure).")

    session_date = start
    if session_date is None and date_col is not None and not pd.api.types.is_numeric_dtype(df[date_col]):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = pd.to_datetime(df[date_col], errors="coerce", utc=True).dropna()
        if not parsed.empty:
            session_date = parsed.iloc[0].tz_localize(None).to_pydatetime()

    out = pd.DataFrame({"time": seconds, "heart_rate": pd.to_numeric(df[hr_col], errors="coerce")}).dropna()
    out = out[(out["heart_rate"] >= HR_MIN) & (out["heart_rate"] <= HR_MAX)]
    out = out.sort_values("time").drop_duplicates("time")
    if len(out) < 2:
        raise ImportErrorHR("Pas assez de mesures valides dans le fichier (il en faut au moins 2).")

    out["time"] = (out["time"] - out["time"].iloc[0]).astype(float)
    out["heart_rate"] = out["heart_rate"].round().astype("int16")
    return ParsedFile(out.reset_index(drop=True), session_date)


READERS = {".csv": _parse_csv}
