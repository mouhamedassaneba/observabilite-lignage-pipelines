"""Détecteur MAD (score z robuste) : k=3, fenêtre de 8 semaines au même jour de semaine,
démarrage à froid en 3 phases (<3 : pas d'alerte ; 3-7 : seuil prudent k*1.5 ; >=8 : seuil normal)."""
from __future__ import annotations
import numpy as np

def robust_z(history, x):
    h = np.asarray(history, dtype=float)
    med = np.median(h)
    mad = np.median(np.abs(h - med))
    if mad == 0:
        return 0.0 if x == med else float("inf")
    return 0.6745 * (x - med) / mad

def detect(series, dates_weekday, k=3.0, window=8):
    """series : valeurs quotidiennes ; dates_weekday : jour de semaine (0-6) de chaque valeur.
    Retourne la liste des indices en alerte."""
    alerts = []
    for i, x in enumerate(series):
        past = [series[j] for j in range(i) if dates_weekday[j] == dates_weekday[i]][-window:]
        n = len(past)
        if n < 3:
            continue
        thr = k * 1.5 if n < 8 else k
        if abs(robust_z(past, x)) > thr:
            alerts.append(i)
    return alerts
