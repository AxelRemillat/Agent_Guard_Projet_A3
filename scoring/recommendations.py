"""Raisons et recommandations lisibles (pour l'agent, l'humain et Streamlit)."""

LABELS = {
    "vulnerabilities": "Vulnérabilités connues",
    "hash_status": "Vérification du hash",
    "malicious": "Base de paquets malveillants",
    "provenance": "Provenance / signature",
    "suspicious_command": "Analyse des scripts",
    "secret_access": "Accès aux secrets",
    "age": "Âge du paquet",
    "downloads": "Popularité",
    "maintainer_changed": "Historique des mainteneurs",
    "version_anomaly": "Historique des versions",
}


def build_recommendations(decision: str, policy: dict, package: str) -> list[str]:
    recs: list[str] = []
    if decision == "deny":
        recs.append(f"Ne pas installer « {package} ».")
        recs.append("Vérifier l'orthographe du nom et chercher une alternative reconnue.")
    elif decision == "ask":
        recs.append(f"Validation humaine requise avant d'installer « {package} ».")
    else:
        recs.append("Installation autorisée.")

    if policy["essential_missing"]:
        names = ", ".join(LABELS[c] for c in policy["essential_missing"])
        recs.append(f"Compléter les contrôles essentiels manquants : {names}.")
    return recs


def missing_data_messages(policy: dict) -> list[str]:
    return [f"{LABELS[c]} : donnée inconnue" for c in policy["unknown_checks"]]
