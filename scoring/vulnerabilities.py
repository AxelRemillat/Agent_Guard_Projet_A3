"""Famille Vulnérabilités (30 pts) : 3 x CVSS maximal applicable."""
from .validator import FamilyResult, PackageInput


def evaluate(pkg: PackageInput, w: dict) -> FamilyResult:
    cfg = w["vulnerabilities"]
    res = FamilyResult("vulnerabilities", w["families"]["vulnerabilities"])
    if not pkg.vulns:
        return res.finalize()

    worst_id, worst = None, -1.0
    for v in pkg.vulns:
        score = v.cvss if v.cvss is not None else cfg["default_cvss_if_unknown"]
        if score > worst:
            worst_id, worst = v.id, score

    res.points = cfg["cvss_multiplier"] * worst
    res.reasons.append(
        f"{len(pkg.vulns)} vulnérabilité(s), CVSS max {worst} ({worst_id})"
    )
    kev = [v.id for v in pkg.vulns if v.kev]
    if kev:
        res.reasons.append(f"Exploitation confirmée (CISA KEV) : {', '.join(kev)}")
    return res.finalize()
