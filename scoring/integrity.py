"""Famille Intégrité (25 pts) : hash et provenance.
Une signature/provenance absente reste INCONNUE (0 point, signalée comme donnée manquante)."""
from .validator import FamilyResult, PackageInput


def evaluate(pkg: PackageInput, w: dict) -> FamilyResult:
    cfg = w["integrity"]
    res = FamilyResult("integrity", w["families"]["integrity"])
    if pkg.provenance_status == "inconsistent":
        res.points += cfg["inconsistent_origin"]
        res.reasons.append("Origine incohérente (provenance)")
    if pkg.hash_status == "invalid":
        res.points += cfg["invalid_hash"]
        res.reasons.append("Hash non conforme au hash de référence")
    return res.finalize()
