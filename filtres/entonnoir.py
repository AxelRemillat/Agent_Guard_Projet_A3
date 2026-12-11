"""
Entonnoir AgentGuard : 3 filtres avant le scoring
=================================================
  1. Liste ROUGE  -> bloqué tout de suite (cas graves, aucun calcul)
  2. Liste VERTE  -> autorisé tout de suite (paquets connus et sains)
  3. Zone GRISE   -> scoring détaillé (le seul cas où l'on calcule une note)

Principe : un faux négatif (laisser passer un paquet dangereux) est la pire
erreur. Tout ce qui n'est pas clairement sain va donc en zone grise.
"""
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "scanner" / "agentguard_scanner" / "data"
TOP_POPULAIRES = 2000      # rang max dans la liste des paquets les plus téléchargés
AGE_MIN_VERT = 365         # jours d'existence minimum pour la liste verte
FICHIERS = {"PyPI": "popular_pypi.txt", "npm": "popular_npm.txt"}


@lru_cache(maxsize=2)
def populaires(ecosysteme: str) -> frozenset[str]:
    f = DATA / FICHIERS.get(ecosysteme, "")
    if not f.is_file():
        return frozenset()
    noms = [l.strip().lower() for l in f.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    return frozenset(noms[:TOP_POPULAIRES])


def classer(paquet: dict, kev: set[str] | None) -> tuple[str, list[str]]:
    """Renvoie ("rouge" | "vert" | "gris", raisons) pour un paquet du scanner."""
    vulns = paquet.get("vulns") or []
    types = {v.get("type") for v in vulns}
    reg = paquet.get("registry") or {}
    nom = paquet["package"]

    # 1. Liste rouge
    rouge = []
    if "malware" in types:
        rouge.append("malware connu (OSV.dev)")
    if "unknown_package" in types or reg.get("exists") is False:
        sugg = next((v.get("suggestion") for v in vulns if v.get("suggestion")), None)
        rouge.append(f"paquet inexistant sur le registre{f', imite « {sugg} »' if sugg else ''} (nom halluciné)")
    elif "typosquat" in types and nom.lower() not in populaires(paquet["ecosystem"]):
        rouge.append("nom qui imite un paquet populaire (typosquatting)")
    cves_kev = sorted({v.get("cve") for v in vulns if v.get("cve")} & (kev or set()))
    if cves_kev:
        rouge.append(f"faille déjà exploitée par des attaquants (catalogue KEV : {', '.join(cves_kev)})")
    if reg.get("version_exists") is False:
        rouge.append("version demandée introuvable ou retirée du registre")
    if rouge:
        return "rouge", rouge

    # 2. Liste verte : tous les critères doivent être connus ET bons
    checks = paquet.get("checks") or {}
    controle_fait = bool(checks.get("osv") or checks.get("trivy"))
    age = reg.get("age_days")
    if (controle_fait and not vulns and reg.get("exists") and nom.lower() in populaires(paquet["ecosystem"])
            and age is not None and age >= AGE_MIN_VERT):
        return "vert", [f"paquet très utilisé (top {TOP_POPULAIRES}), {age // 365} ans d'existence, aucune faille connue"]

    # 3. Zone grise
    raisons = []
    if not controle_fait:
        raisons.append("base de failles injoignable : analyse incomplète")
    if vulns:
        raisons.append(f"{len(vulns)} alerte(s) à évaluer")
    if nom.lower() not in populaires(paquet["ecosystem"]):
        raisons.append("paquet peu répandu")
    if age is not None and age < AGE_MIN_VERT:
        raisons.append(f"paquet récent ({age} jours)")
    return "gris", raisons or ["à évaluer en détail"]
