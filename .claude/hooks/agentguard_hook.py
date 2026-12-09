"""
AgentGuard - Hook PreToolUse pour Claude Code (étape 2 : analyse + décision)
============================================================================
Claude Code appelle ce script AVANT chaque action de l'agent (commande Bash,
création ou modification de fichier). Le script :
  1. lit l'action envoyée par Claude Code sur l'entrée standard (JSON) ;
  2. repère les installations de paquets (pip, npm, yarn, pnpm, uv, poetry) ;
  3. NOUVEAU : envoie chaque installation au Scanner (Magaret), puis au
     Scoring (Donia), puis applique la Décision (Axel) ;
  4. écrit une ligne dans agentguard_journal.jsonl (lu par l'interface) ;
  5. NOUVEAU : répond à Claude Code -> deny (bloqué), ask (confirmation),
     ou rien du tout pour allow (l'agent continue normalement).

Sécurité de fonctionnement : si l'analyse plante, on revient au mode
« observation » de l'étape 1 et on ne bloque jamais l'agent par erreur.
"""
import json
import os
import sys
from datetime import datetime

# dossier du projet = 2 niveaux au-dessus de ce fichier (.claude/hooks/ -> projet)
PROJET = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JOURNAL = os.path.join(PROJET, "agentguard_journal.jsonl")
sys.path.insert(0, os.path.join(PROJET, "interface"))

from detection import detecter_installations  # noqa: E402  (étape 1, inchangée)


def analyser(commande, cwd):
    """Étape 2 : Scanner -> Scoring -> Décision. Renvoie None si indisponible."""
    try:
        from pipeline import analyser_commande, resume_journal
        a = analyser_commande(commande, cwd=cwd)
        return resume_journal(a) if a["is_install"] else None
    except Exception as err:  # module manquant, réseau coupé... : on observe seulement
        erreur(f"analyse indisponible : {err!r}")
        return None


def erreur(msg):
    with open(os.path.join(PROJET, "agentguard_erreurs.log"), "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%H:%M:%S} {msg}\n")


def main():
    try:
        evt = json.load(sys.stdin)
    except Exception:
        return  # entrée illisible : on ne gêne jamais l'agent

    outil = evt.get("tool_name", "")
    entree = evt.get("tool_input", {}) or {}
    ligne = {
        "heure": datetime.now().strftime("%H:%M:%S"),
        "session": evt.get("session_id", "")[:8],
        "outil": outil,
    }
    reponse = None

    if outil == "Bash":
        commande = entree.get("command", "")
        installs = detecter_installations(commande)
        ligne["type"] = "installation" if installs else "commande"
        ligne["commande"] = commande
        ligne["installations"] = installs
        if installs:
            analyse = analyser(commande, evt.get("cwd"))
            if analyse:
                ligne["analyse"] = analyse
                if analyse["decision"] != "allow":
                    reponse = {"hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": analyse["decision"],
                        "permissionDecisionReason": analyse["raison"],
                    }}
    elif outil in ("Write", "Edit", "MultiEdit"):
        ligne["type"] = "fichier"
        chemin = entree.get("file_path", "")
        try:
            ligne["fichier"] = os.path.relpath(chemin, PROJET)
        except ValueError:  # autre disque sous Windows
            ligne["fichier"] = chemin
        ligne["action"] = "création" if outil == "Write" else "modification"
    else:
        return

    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    if reponse:
        print(json.dumps(reponse))  # ensure_ascii par défaut : pas de souci d'accents sous Windows


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # une erreur du hook ne doit jamais bloquer l'agent
        erreur(repr(err))
    sys.exit(0)  # la décision passe par le JSON affiché, pas par le code de sortie
