"""
Décision finale allow / ask / deny  —  V2 (entonnoir)
=====================================================
  Filtre ROUGE -> deny  (malware, nom halluciné, faille KEV, version retirée)
  Filtre VERT  -> allow (paquet très utilisé, ancien, aucune faille)
  Zone GRISE   -> décision du scoring (avec ses règles anti faux négatif)
La commande entière prend la décision la plus sévère de ses paquets.
"""

ORDRE = {"allow": 0, "ask": 1, "deny": 2}
SOURCES = {"rouge": "Filtre rouge", "vert": "Filtre vert", "gris": "Scoring"}


def pire(a: str, b: str) -> str:
    return a if ORDRE[a] >= ORDRE[b] else b


def decider_paquet(etage: str, raisons_filtre: list[str], score: dict | None, erreur: str | None) -> dict:
    if etage == "rouge":
        return {"decision": "deny", "source": SOURCES[etage], "regle": " ; ".join(raisons_filtre)}
    if etage == "vert":
        return {"decision": "allow", "source": SOURCES[etage], "regle": " ; ".join(raisons_filtre)}
    if score is None:  # le scoring n'a pas pu tourner : on demande à l'humain
        return {"decision": "ask", "source": "Sécurité", "regle": f"scoring impossible ({erreur})"}
    regle = score.get("override_rule") or score.get("safety_rule")
    if not regle and score.get("incomplete") and score["decision"] != "allow":
        regle = "analyse incomplète (empreinte du paquet non vérifiée) : validation humaine"
    regle = regle or f"note {score['score']:g}/100, risque {score['level']}"
    return {"decision": score["decision"], "source": SOURCES[etage], "regle": regle}


def decider_commande(paquets: list[dict], findings_commande: list[dict]) -> tuple[str, str]:
    """Décision pour toute la commande + raison envoyée à l'agent."""
    decision, raisons = "allow", []
    for p in paquets:
        decision = pire(decision, p["decision"])
        if p["decision"] != "allow":
            s = p.get("scoring") or {}
            note = f" (risque {s['score']:g}/100)" if s else ""
            raisons.append(f"{p['scan']['package']} : {p['decision'].upper()}{note} – {p['source']} : {p['regle']}")
    if findings_commande:
        decision = pire(decision, "ask")
        raisons.append("Commande : " + findings_commande[0]["summary"])
    return decision, "AgentGuard : " + (" | ".join(raisons) or "aucun risque connu")
