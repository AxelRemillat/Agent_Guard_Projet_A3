"""
AgentGuard - Hook PreToolUse pour Claude Code
=============================================
Installé une fois pour toutes (installer.py) dans la configuration globale de
Claude Code : il protège TOUS les agents du PC, dans tous les projets.

Avant chaque action d'un agent (commande Bash, création ou modification de fichier) :
  1. lit l'action envoyée par Claude Code (JSON sur l'entrée standard) ;
  2. identifie l'agent : sa session et le dossier du projet ;
  3. pour une installation de paquets : Scanner -> Entonnoir -> Scoring -> Décision ;
  4. écrit l'action dans le journal (~/.agentguard) et l'envoie au site si le PC est relié ;
  5. répond à Claude Code : deny (bloqué), ask (confirmation) ou rien pour allow.

Si l'analyse plante (réseau coupé...), on ne bloque jamais l'agent par erreur.
"""
import json
import os
import sys
from datetime import datetime, timezone

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RACINE, "interface"))

from detection import detecter_installations  # noqa: E402
from journal import DOSSIER, ecrire  # noqa: E402


def analyser(commande, cwd):
    try:
        from pipeline import analyser_commande, resume_journal
        a = analyser_commande(commande, cwd=cwd)
        return resume_journal(a) if a["is_install"] else None
    except Exception as err:
        erreur(f"analyse indisponible : {err!r}")
        return None


def erreur(msg):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with open(DOSSIER / "erreurs.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def main():
    try:
        evt = json.load(sys.stdin)
    except Exception:
        return
    outil = evt.get("tool_name", "")
    entree = evt.get("tool_input", {}) or {}
    cwd = evt.get("cwd") or os.getcwd()
    maintenant = datetime.now(timezone.utc).astimezone()
    ligne = {
        "ts": maintenant.isoformat(timespec="seconds"),
        "heure": maintenant.strftime("%H:%M:%S"),
        "session": evt.get("session_id", ""),
        "projet": os.path.basename(os.path.normpath(cwd)),
        "cwd": cwd.replace("\\", "/"),
        "outil": outil,
    }
    reponse = None

    if outil == "Bash":
        commande = entree.get("command", "")
        installs = detecter_installations(commande)
        ligne.update(type="installation" if installs else "commande", commande=commande[:500],
                     installations=installs)
        if installs:
            analyse = analyser(commande, cwd)
            if analyse:
                ligne["analyse"] = analyse
                if analyse["decision"] != "allow":
                    reponse = {"hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": analyse["decision"],
                        "permissionDecisionReason": analyse["raison"],
                    }}
    elif outil in ("Write", "Edit", "MultiEdit"):
        chemin = entree.get("file_path", "").replace("\\", "/")
        ligne.update(type="fichier", action="création" if outil == "Write" else "modification",
                     fichier=chemin.removeprefix(ligne["cwd"]).lstrip("/"))
    else:
        return

    ecrire(ligne)
    if reponse:
        print(json.dumps(reponse))


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        erreur(repr(err))
    sys.exit(0)
