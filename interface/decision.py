"""
Décision finale allow / ask / deny  —  partie Axel
==================================================
Point de départ : la décision du scoring de Donia.
Deux règles complètent ce que le scoring ne voit pas encore :

  Règle A  (plus strict)  : le scanner de Magaret a trouvé un malware, ou un nom
                            qui imite un paquet connu ET n'existe pas -> deny.
                            Paquet introuvable ou nom suspect seul -> au moins ask.
  Règle B  (plus souple)  : le seul contrôle manquant est le hash, le risque est
                            faible -> allow (pip et npm vérifient le hash au
                            téléchargement). L'interface l'affiche clairement.
"""

ORDRE = {"allow": 0, "ask": 1, "deny": 2}


def pire(a: str, b: str) -> str:
    return a if ORDRE[a] >= ORDRE[b] else b


def decider_paquet(scan: dict, entree: dict, score: dict | None, erreur: str | None) -> dict:
    """Combine scanner + scoring pour un paquet. Renvoie decision + règle appliquée."""
    types = {v.get("type") for v in scan.get("vulns") or []}
    suggestion = next((v.get("suggestion") for v in scan.get("vulns") or [] if v.get("suggestion")), None)

    if score is None:  # le scoring a refusé l'entrée : on demande à l'humain
        return {"decision": "ask", "source": "Axel", "regle": f"Scoring impossible : {erreur}"}

    decision, source, regle = score["decision"], "Donia", None

    # Règle A
    if "malware" in types:
        decision, regle = "deny", "Règle A : malware connu dans OSV.dev"
        source = "Magaret + Donia" if score["override_rule"] else "Magaret"
    elif "typosquat" in types and "unknown_package" in types:
        decision, source = "deny", "Magaret"
        regle = f"Règle A : nom qui imite « {suggestion} » et absent du registre (paquet halluciné)"
    elif types & {"unknown_package", "typosquat", "dependency_confusion"} and decision == "allow":
        decision, source, regle = "ask", "Magaret", "Règle A : nom suspect ou introuvable, validation humaine"

    # Règle B
    seul_hash_manque = entree["vulns"] is not None and entree["malicious"] is not None
    if (decision == "ask" and source == "Donia" and score["level"] == "low"
            and not score["override_rule"] and seul_hash_manque):
        decision, source = "allow", "Axel"
        regle = "Règle B : risque faible, seul le hash manque (vérifié par pip/npm au téléchargement)"

    return {"decision": decision, "source": source, "regle": regle, "suggestion": suggestion}


def decider_commande(paquets: list[dict], findings_commande: list[dict]) -> tuple[str, str]:
    """Décision pour toute la commande = la plus sévère des paquets.
    Renvoie (decision, raison envoyée à Claude Code)."""
    decision, raisons = "allow", []
    for p in paquets:
        decision = pire(decision, p["decision"])
        if p["decision"] != "allow":
            s = p.get("scoring") or {}
            txt = f"{p['scan']['package']} : {p['decision'].upper()}"
            if s:
                txt += f" (risque {s['score']}/100)"
            if p.get("regle"):
                txt += f" – {p['regle']}"
            elif s.get("reasons"):
                txt += f" – {s['reasons'][0]}"
            if p.get("suggestion"):
                txt += f" → vouliez-vous « {p['suggestion']} » ?"
            raisons.append(txt)
    if findings_commande:
        decision = pire(decision, "ask")
        raisons.append("Commande : " + findings_commande[0]["summary"])
    return decision, "AgentGuard : " + (" | ".join(raisons) or "aucun risque connu")
