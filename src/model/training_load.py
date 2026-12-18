"""Calcul du training load — méthode TRIMP d'Edwards.

TRIMP = somme sur les 5 zones de (minutes passées dans la zone x coefficient de la zone)
  Z1 50-60 % FCmax x1 | Z2 60-70 % x2 | Z3 70-80 % x3 | Z4 80-90 % x4 | Z5 90-100 % x5
En dessous de 50 % de la FCmax : coefficient 0.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

EDWARDS_LIMITS = [0.5, 0.6, 0.7, 0.8, 0.9]   # bornes basses des zones 1 à 5 (en fraction de la FCmax)
EDWARDS_COEFFS = [1, 2, 3, 4, 5]
MAX_GAP_S = 60   # un trou d'enregistrement (pause, perte du capteur) compte au plus 60 s


@dataclass
class LoadResult:
    trimp: float
    minutes_per_zone: list   # [Z1, Z2, Z3, Z4, Z5] en minutes
    zone_bounds: list        # [(bpm_min, bpm_max), ...] pour le graphique
    fcmax_used: float
    duration_min: float
    avg_hr: float
    max_hr: int


def theoretical_fcmax(age: int) -> float:
    """FCmax théorique (Tanaka) : 208 - 0,7 x âge."""
    return 208 - 0.7 * age


def reference_fcmax(age: int, fcmax_profile=None) -> float:
    """FCmax de référence : celle du profil si elle est renseignée, sinon la théorique."""
    return float(fcmax_profile) if fcmax_profile else theoretical_fcmax(age)


def sample_durations_min(time_s) -> np.ndarray:
    """Durée (min) représentée par chaque mesure = temps jusqu'à la mesure suivante.
    La dernière mesure reçoit l'écart médian ; les gros trous sont plafonnés à MAX_GAP_S."""
    dt = np.diff(np.asarray(time_s, dtype=float))
    dt = np.append(dt, np.median(dt))
    return np.clip(dt, 0, MAX_GAP_S) / 60


def compute_edwards(samples: pd.DataFrame, fcmax_ref: float) -> LoadResult:
    """samples : colonnes time (s) et heart_rate (bpm), triées par temps.
    Si la FC mesurée dépasse la FCmax de référence, c'est elle qui sert de FCmax pour la séance."""
    if len(samples) < 2:
        raise ValueError("Il faut au moins 2 mesures pour calculer le training load.")

    hr = samples["heart_rate"].to_numpy(dtype=float)
    durations = sample_durations_min(samples["time"].to_numpy())
    fcmax_used = max(float(fcmax_ref), hr.max())

    zone_idx = np.digitize(hr / fcmax_used, EDWARDS_LIMITS)   # 0 = sous 50 %, 1..5 = zones
    minutes = np.bincount(zone_idx, weights=durations, minlength=6)[1:]
    trimp = float(np.dot(minutes, EDWARDS_COEFFS))

    edges = EDWARDS_LIMITS + [1.0]
    bounds = [(edges[i] * fcmax_used, edges[i + 1] * fcmax_used) for i in range(5)]
    return LoadResult(trimp, minutes.tolist(), bounds, fcmax_used,
                      float(durations.sum()), float(hr.mean()), int(hr.max()))
