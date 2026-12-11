"""Famille Vulnérabilités (30 pts) = gravité (CVSS) + vraisemblance d'exploitation (EPSS).

- Gravité      : 2 x CVSS maximal  -> jusqu'à 20 pts
- Vraisemblance: 10 x rang EPSS     -> jusqu'à 10 pts (rang = percentile, entre 0 et 1)
  Si l'EPSS est inconnu, on compte la moitié (5 pts) : un inconnu n'est jamais rassurant.
"""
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
    gravite = cfg["cvss_multiplier"] * worst

    connus = [v for v in pkg.vulns if v.epss is not None]
    if connus:
        top = max(connus, key=lambda v: v.epss)
        vraisemblance = cfg["epss_points"] * (top.epss_percentile if top.epss_percentile is not None else top.epss)
        epss_txt = f"exploitation probable à {top.epss:.1%} sous 30 jours (EPSS, {top.id})"
    else:
        vraisemblance = cfg["epss_points"] * cfg["epss_if_unknown"]
        epss_txt = "probabilité d'exploitation inconnue (EPSS)"

    res.points = gravite + vraisemblance
    res.reasons.append(f"{len(pkg.vulns)} vulnérabilité(s), CVSS max {worst} ({worst_id})")
    res.reasons.append(epss_txt.capitalize())
    kev = [v.id for v in pkg.vulns if v.kev]
    if kev:
        res.reasons.append(f"Exploitation confirmée (CISA KEV) : {', '.join(kev)}")
    return res.finalize()
