"""
Adaptateur Scanner (Magaret) -> Scoring (Donia)  —  partie Axel
================================================================
Le scanner et le scoring n'utilisent pas exactement le même format JSON.
Ce fichier traduit un paquet du scanner vers l'entrée attendue par
scoring.analyze(), SANS modifier le code de Magaret ni celui de Donia.

Règle de Donia respectée : None = donnée inconnue, jamais « contrôle réussi ».
"""


def _controle_fait(paquet: dict) -> bool:
    """Vrai si une base de vulnérabilités a bien répondu (OSV.dev ou Trivy)."""
    checks = paquet.get("checks") or {}
    return bool(checks.get("osv") or checks.get("trivy"))


def vers_scoring(paquet: dict, epss: dict | None = None, kev: set | None = None) -> dict:
    """Paquet du scanner -> dict au format scoring.validator.PackageInput (enrichi EPSS et KEV)."""
    epss, kev = epss or {}, kev or set()
    reg = paquet.get("registry") or {}
    fait = _controle_fait(paquet)
    vulns = paquet.get("vulns") or []

    # Seules les vraies failles (CVE / GHSA) vont dans « vulns » ;
    # malware, typosquat, etc. sont traités par d'autres champs.
    cves = []
    for v in vulns:
        if v.get("type") != "vulnerability":
            continue
        e = epss.get(v.get("cve") or "", {})
        cves.append({"id": v["id"], "cvss": v.get("cvss"), "kev": v.get("cve") in kev,
                     "epss": e.get("epss"), "epss_percentile": e.get("percentile")})

    version_existe = reg.get("version_exists")
    return {
        "package": paquet["package"],
        "ecosystem": paquet["ecosystem"],
        "version": paquet.get("resolved_version") or paquet.get("version") or "inconnue",
        "vulns": cves if fait else None,
        "age_days": reg.get("age_days"),
        "downloads_last_month": None,            # pas encore fourni par le scanner
        "hash_status": "unknown",                # pas encore vérifié par le scanner
        "provenance_status": "unknown",
        "suspicious_command": reg.get("has_install_scripts"),   # scripts postinstall (npm)
        "secret_access": None,
        "maintainer_changed": None,
        "version_anomaly": None if version_existe is None else (not version_existe),
        "malicious": any(v.get("type") == "malware" for v in vulns) if fait else None,
    }
