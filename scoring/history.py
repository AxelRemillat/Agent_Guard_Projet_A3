"""Famille Historique (10 pts) : changements récents."""
from .validator import FamilyResult, PackageInput


def evaluate(pkg: PackageInput, w: dict) -> FamilyResult:
    cfg = w["history"]
    res = FamilyResult("history", w["families"]["history"])
    if pkg.maintainer_changed:
        res.points += cfg["maintainer_changed"]
        res.reasons.append("Mainteneur récemment changé")
    if pkg.version_anomaly:
        res.points += cfg["version_anomaly"]
        res.reasons.append("Anomalie de version (saut ou numérotation inhabituelle)")
    return res.finalize()
