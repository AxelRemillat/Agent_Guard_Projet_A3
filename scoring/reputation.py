"""Famille Réputation (15 pts) : âge, nom suspect (typosquatting), popularité."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

from rapidfuzz.distance import DamerauLevenshtein

from .validator import FamilyResult, PackageInput

_POPULAR_FILE = Path(__file__).parent / "popular_packages.json"


@lru_cache(maxsize=1)
def _popular() -> dict:
    return json.loads(_POPULAR_FILE.read_text(encoding="utf-8"))


def _norm(name: str) -> str:
    return name.lower().replace("_", "-")


def name_distance(name: str, ecosystem: str) -> Optional[tuple[int, str]]:
    """Distance (Damerau-Levenshtein) au paquet populaire le plus proche.
    Retourne None si le nom est exactement celui d'un paquet populaire (légitime)."""
    n = _norm(name)
    candidates = [_norm(p) for p in _popular().get(ecosystem, [])]
    if n in candidates:
        return None
    return min(
        ((DamerauLevenshtein.distance(n, c), c) for c in candidates),
        default=None,
    )


def evaluate(pkg: PackageInput, w: dict) -> FamilyResult:
    cfg = w["reputation"]
    res = FamilyResult("reputation", w["families"]["reputation"])

    if pkg.age_days is not None and pkg.age_days < cfg["recent_age_days"]:
        res.points += cfg["recent_age"]
        res.reasons.append(f"Paquet récent ({pkg.age_days} jour(s))")

    match = name_distance(pkg.package, pkg.ecosystem)
    if match:
        dist, closest = match
        limit = (
            cfg["name_distance_max_long"]
            if len(pkg.package) >= cfg["long_name_length"]
            else cfg["name_distance_max"]
        )
        if 0 < dist <= limit:
            res.points += cfg["suspicious_name"]
            res.reasons.append(f"Nom suspect : proche de « {closest} » (distance {dist})")

    if (
        pkg.downloads_last_month is not None
        and pkg.downloads_last_month < cfg["low_usage_downloads"]
    ):
        res.points += cfg["low_usage"]
        res.reasons.append(f"Faible usage ({pkg.downloads_last_month} téléchargements/mois)")
    return res.finalize()
