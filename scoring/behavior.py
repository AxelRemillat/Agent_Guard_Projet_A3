"""Famille Comportement (20 pts) : scripts d'installation suspects."""
from .validator import FamilyResult, PackageInput


def evaluate(pkg: PackageInput, w: dict) -> FamilyResult:
    cfg = w["behavior"]
    res = FamilyResult("behavior", w["families"]["behavior"])
    if pkg.suspicious_command:
        res.points += cfg["suspicious_command"]
        res.reasons.append("Commande suspecte dans les scripts d'installation")
    if pkg.secret_access:
        res.points += cfg["secret_access"]
        res.reasons.append("Accès injustifié à des secrets (variables, clés, tokens)")
    return res.finalize()
