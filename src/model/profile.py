import re
from dataclasses import dataclass
from typing import Optional

PSEUDO_RE = re.compile(r"^[A-Za-z0-9_-]+$")


@dataclass
class Profile:
    pseudo: str
    age: int
    fcmax: Optional[int] = None
    fcrepos: Optional[int] = None
    sv1: Optional[int] = None
    sv2: Optional[int] = None
    id: Optional[int] = None

    @classmethod
    def from_form(cls, raw: dict) -> "Profile":
        """Construit un profil depuis les chaînes du formulaire. Lève ValueError si invalide."""
        pseudo = (raw.get("pseudo") or "").strip()
        if not PSEUDO_RE.match(pseudo):
            raise ValueError("Pseudo obligatoire, sans accent ni espace (lettres, chiffres, - et _).")

        age = _to_int(raw.get("age"), "Âge", 10, 100, required=True)
        fcmax = _to_int(raw.get("fcmax"), "FCmax", 120, 230)
        fcrepos = _to_int(raw.get("fcrepos"), "FCrepos", 25, 120)
        sv1 = _to_int(raw.get("sv1"), "SV1", 60, 230)
        sv2 = _to_int(raw.get("sv2"), "SV2", 60, 230)

        if fcmax and fcrepos and fcrepos >= fcmax:
            raise ValueError("La FCrepos doit être inférieure à la FCmax.")
        if sv1 and sv2 and sv1 >= sv2:
            raise ValueError("SV1 doit être inférieur à SV2.")
        if fcmax and sv2 and sv2 > fcmax:
            raise ValueError("SV2 ne peut pas dépasser la FCmax.")
        return cls(pseudo, age, fcmax, fcrepos, sv1, sv2)


def _to_int(value, label, low, high, required=False):
    text = (value or "").strip() if isinstance(value, str) or value is None else str(value)
    if not text:
        if required:
            raise ValueError(f"{label} est obligatoire.")
        return None
    try:
        number = int(text)
    except ValueError:
        raise ValueError(f"{label} doit être un nombre entier.") from None
    if not low <= number <= high:
        raise ValueError(f"{label} doit être compris entre {low} et {high}.")
    return number
