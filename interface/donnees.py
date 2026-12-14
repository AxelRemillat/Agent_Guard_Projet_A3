"""Données de la page : agents (sessions Claude Code), activité et alertes, traduites en langage simple."""
from datetime import datetime, timezone

import sessions
from vue_commun import evenements, secret

# état -> (libellé, couleur du point)
ETATS = {
    "travaille": ("Travaille", "#1E7F4F"), "attend": ("Attend ta réponse", "#C77700"),
    "prete": ("A fini, attend un message", "#2563EB"), "pause": ("En pause", "#B42318"),
    "fermee": ("Fermé", "#9A988F"),
}


def age(ts) -> float:
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds()
    except (TypeError, ValueError):
        return 1e9


def depuis(s: float) -> str:
    if s < 60:
        return "à l'instant"
    return f"il y a {int(s // 60)} min" if s < 3600 else f"il y a {int(s // 3600)} h" if s < 86400 \
        else f"il y a {int(s // 86400)} j"


def etat(f: dict) -> str:
    a, s = age(f.get("ts")), f.get("statut")
    if f.get("pause"):
        return "pause"
    if s == "fermée" or a > 3 * 86400:
        return "fermee"
    if f.get("attend_ts") and age(f["attend_ts"]) < a:  # notification plus récente que la dernière activité
        return "attend"
    return "travaille" if s == "travaille" and a < 300 else "prete"


def charger(code: str | None) -> tuple[list[dict], list[dict], bool, float]:
    """Renvoie (agents, événements, en_ligne, secondes depuis le dernier signe du compagnon)."""
    evts, _ = evenements("pc", code)
    url, cle = secret("SUPABASE_URL"), secret("SUPABASE_CLE")
    en_ligne = bool(url and cle and code)
    try:
        fiches = sessions.lire_en_ligne(url, cle, code) if en_ligne else sessions.lire_local()
    except Exception:
        fiches = {}
    pc = fiches.pop("_pc", {})
    agents = []
    for sid, f in fiches.items():
        evts_agent = [e for e in evts if e.get("session") == sid]
        installs = [e for e in evts_agent if e.get("analyse")]
        agents.append({**f, "id": sid, "etat": etat(f), "evts": evts_agent,
                       "nom": f.get("titre") or f.get("dernier_message") or "Nouvel agent",
                       "verifies": len(installs),
                       "bloques": sum(e["analyse"]["decision"] == "deny" for e in installs)})
    agents.sort(key=lambda a: (a["etat"] == "fermee", age(a.get("ts"))))
    return agents, evts, en_ligne, age(pc.get("ts"))


def action_en_clair(texte: str | None) -> str:
    """« Edit · C:/…/src/App.jsx » -> « Modifie App.jsx »."""
    if not texte:
        return "Aucune action pour l'instant"
    outil, _, cible = texte.partition(" · ")
    nom = cible.replace("\\", "/").rstrip("/").split("/")[-1] if outil in ("Read", "Write", "Edit", "MultiEdit") else cible
    return {"Read": f"Lit {nom}", "Write": f"Crée {nom}", "Edit": f"Modifie {nom}", "MultiEdit": f"Modifie {nom}",
            "Bash": f"Lance la commande « {cible[:60]} »", "Grep": "Cherche dans le code", "Glob": "Parcourt les fichiers",
            "WebSearch": "Cherche sur internet", "WebFetch": "Lit une page web", "Task": "Délègue à un sous-agent",
            "Agent": "Délègue à un sous-agent", "TodoWrite": "Met à jour sa liste de tâches"}.get(outil, f"Utilise {outil}")


def explication(p: dict) -> str:
    """Pourquoi AgentGuard a pris sa décision, pour quelqu'un qui débute."""
    raisons = " ".join(p.get("raisons_filtre") or []).lower()
    if "malware" in raisons:
        return ("C'est un logiciel malveillant connu. Installé, il pourrait voler tes mots de passe, "
                "tes clés d'API ou prendre le contrôle de ton PC.")
    if "inexistant" in raisons or "halluciné" in raisons:
        vrai = " ".join(p.get("raisons_filtre") or []).split("«")[-1].split("»")[0].strip() if "«" in raisons else ""
        conseil = f" Tu voulais sûrement « {vrai} »." if vrai else ""
        return ("Ce paquet n'existe pas : l'IA a mal écrit ou inventé le nom. Des pirates publient exprès de faux "
                f"paquets sous ces noms pour piéger les agents.{conseil}")
    if "introuvable" in raisons or "retirée" in raisons:
        return "Cette version n'existe pas ou a été retirée du registre, souvent parce qu'elle était dangereuse."
    if p["decision"] == "deny":
        return f"Cette version a {p.get('nb_alertes', 0)} faille(s) de sécurité graves. Utilise une version plus récente."
    if p["decision"] == "ask":
        return ("Paquet récent, peu connu ou avec des failles moyennes. AgentGuard te laisse décider : "
                "vérifie avant d'accepter dans VS Code.")
    return "Paquet connu et sans problème de sécurité connu."


def alertes(evts: list[dict]) -> list[dict]:
    """Paquets bloqués ou à valider, du plus récent au plus ancien, sans doublon."""
    vus, out = set(), []
    for e in reversed(evts):
        for p in (e.get("analyse") or {}).get("paquets", []):
            cle = (p["package"], str(p.get("version")), p["decision"])
            if p["decision"] != "allow" and cle not in vus:
                vus.add(cle)
                out.append({**p, "heure": e.get("heure", ""), "ts": e.get("ts"), "commande": e.get("commande", "")})
    return out
