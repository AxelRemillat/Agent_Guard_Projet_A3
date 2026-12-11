"""Politique de sécurité : seuils, règles prioritaires, couverture des données."""
from __future__ import annotations

from typing import Optional

from .validator import PackageInput

DECISION_BY_LEVEL = {"low": "allow", "moderate": "ask", "high": "deny", "critical": "deny"}


def level_from_score(score: float, thresholds: dict) -> str:
    if score >= thresholds["critical"]:
        return "critical"
    if score >= thresholds["high"]:
        return "high"
    if score >= thresholds["moderate"]:
        return "moderate"
    return "low"


def priority_rule(pkg: PackageInput, w: dict) -> Optional[str]:
    """Règles de blocage prioritaires : DENY indépendamment du score."""
    if pkg.malicious is True:
        return "Paquet confirmé malveillant"
    if pkg.hash_status == "invalid":
        return "Hash non conforme au hash de référence"
    if w.get("block_on_kev") and pkg.vulns and any(v.kev for v in pkg.vulns):
        return "Vulnérabilité activement exploitée (CISA KEV)"
    seuil = w.get("safety", {}).get("epss_block")
    if seuil and pkg.vulns and any((v.epss or 0) >= seuil for v in pkg.vulns):
        return f"Exploitation très probable (EPSS ≥ {seuil:.0%})"
    return None


def safety_rule(pkg: PackageInput, w: dict) -> Optional[str]:
    """Règles anti faux négatif : jamais d'autorisation automatique dans ces cas."""
    cfg = w.get("safety", {})
    if pkg.vulns:
        return "Faille connue sur cette version : validation humaine obligatoire"
    if pkg.age_days is not None and pkg.age_days < cfg.get("new_package_days", 0):
        return f"Paquet publié il y a {pkg.age_days} jour(s) : trop récent pour être autorisé seul"
    return None


def known_checks(pkg: PackageInput) -> dict[str, bool]:
    """True = contrôle connu, False = inconnu. Un inconnu ne vaut jamais un succès."""
    return {
        "vulnerabilities": pkg.vulns is not None,
        "hash_status": pkg.hash_status != "unknown",
        "provenance": pkg.provenance_status != "unknown",
        "suspicious_command": pkg.suspicious_command is not None,
        "secret_access": pkg.secret_access is not None,
        "age": pkg.age_days is not None,
        "downloads": pkg.downloads_last_month is not None,
        "maintainer_changed": pkg.maintainer_changed is not None,
        "version_anomaly": pkg.version_anomaly is not None,
        "malicious": pkg.malicious is not None,
    }


def decide(score: float, pkg: PackageInput, w: dict) -> dict:
    checks = known_checks(pkg)
    unknown = [name for name, ok in checks.items() if not ok]
    coverage = round(sum(checks.values()) / len(checks), 2)
    essential_missing = [c for c in w["essential_checks"] if not checks[c]]

    level = level_from_score(score, w["thresholds"])
    decision = DECISION_BY_LEVEL[level]
    override = priority_rule(pkg, w)

    safety = None if override else safety_rule(pkg, w)
    if override:
        level, decision = "critical", "deny"
    elif decision == "allow" and essential_missing:
        decision = "ask"  # données essentielles manquantes -> validation humaine
    elif decision == "allow" and safety:
        decision = "ask"

    return {
        "level": level,
        "decision": decision,
        "override_rule": override,
        "safety_rule": safety,
        "incomplete": bool(essential_missing),
        "essential_missing": essential_missing,
        "unknown_checks": unknown,
        "coverage": coverage,
    }
