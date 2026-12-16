"""
AgentGuard - Hook PreToolUse pour Claude Code
=============================================
Installé une fois pour toutes (installer.py) dans la configuration globale de
Claude Code : il protège TOUS les agents du PC, dans tous les projets.

Il reçoit tous les événements des sessions (ouverture, message, action, fin de tour,
attente, fermeture) pour tenir à jour la fiche de chaque session sur le site, et
bloque une session mise en pause depuis le site.

Avant chaque action d'un agent (commande Bash, création ou modification de fichier) :
  1. lit l'action envoyée par Claude Code (JSON sur l'entrée standard) ;
  2. identifie l'agent : sa session et le dossier du projet ;
  3. pour une installation ou un téléchargement : garde.py (paquets Python/JS -> Scanner ->
     Entonnoir -> Scoring ; autres langages -> registres + OSV.dev ; téléchargements -> règles) ;
  4. écrit l'action dans le journal (~/.agentguard) et l'envoie au site si le PC est relié ;
  5. répond à Claude Code : deny (bloqué), ask (confirmation) ou rien pour allow.

Si l'analyse plante (réseau coupé...), on ne bloque jamais l'agent par erreur.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RACINE, "interface"))

import garde  # noqa: E402
from journal import DOSSIER, ecrire  # noqa: E402
import sessions  # noqa: E402

PAUSE = "AgentGuard : cette session est en pause (mise en pause depuis le tableau de bord AgentGuard)."
MODE = {"demo": False}  # mode démo du PC, lu en ligne à chaque événement (interrupteur du site)
ATTENTE_MAX = 55 * 60  # en mode piloté, le hook Stop attend un message du site au plus 55 min


def analyser(commande, cwd):
    try:
        return garde.analyser(commande, cwd, demo=MODE["demo"])
    except Exception as err:
        erreur(f"analyse indisponible : {err!r}")
        return None


def erreur(msg):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with open(DOSSIER / "erreurs.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def resume_outil(outil, entree):
    for k in ("command", "file_path", "pattern", "url", "query", "description", "prompt"):
        if entree.get(k):
            return f"{outil} · {str(entree[k])[:120]}"
    return outil


def suivre_session(evt, maintenant):
    """Met à jour la fiche de la session. Renvoie (pause, réponse éventuelle pour Claude Code)."""
    nom = evt.get("hook_event_name", "PreToolUse")
    cwd = (evt.get("cwd") or os.getcwd()).replace("\\", "/")
    champs = {"projet": os.path.basename(os.path.normpath(cwd)), "cwd": cwd, "ts": maintenant.isoformat(timespec="seconds")}
    forcer = nom != "PreToolUse" or evt.get("tool_name") in ("Bash", "PowerShell", "Write", "Edit", "MultiEdit")
    if nom == "SessionStart":
        champs.update(statut="prête", debut=champs["ts"])
    elif nom == "UserPromptSubmit":
        champs.update(statut="travaille", dernier_message=" ".join(str(evt.get("prompt", "")).split())[:200])
    elif nom == "PreToolUse":
        champs.update(statut="travaille", derniere_action=resume_outil(evt.get("tool_name", ""), evt.get("tool_input") or {}))
    elif nom == "Notification":
        champs.pop("ts")  # l'attente vaut jusqu'à la prochaine activité (vue par le compagnon)
        champs.update(attend_ts=maintenant.isoformat(timespec="seconds"), notification=str(evt.get("message", ""))[:200])
    elif nom == "Stop":
        champs.update(statut="prête", derniere_reponse=sessions.derniere_reponse(evt.get("transcript_path", "")))
    elif nom == "SessionEnd":
        champs.update(statut="fermée")
    sid = evt.get("session_id") or "inconnue"
    if nom in ("SessionStart", "UserPromptSubmit", "Stop") and not os.environ.get("AGENTGUARD_HEADLESS"):
        try:
            assurer_compagnon()
        except Exception as err:
            erreur(f"compagnon : {err!r}")
    etat = sessions.mettre_a_jour(sid, champs, evt.get("transcript_path", ""), forcer)
    MODE["demo"] = etat.get("demo", False)
    pause = etat["pause"]
    if nom == "Stop" and not pause:
        # session lancée par le compagnon (claude -p) : on livre, mais on n'attend jamais
        return message_du_site(sid, etat["pilote"] and not os.environ.get("AGENTGUARD_HEADLESS"),
                               evt.get("transcript_path", ""))
    if pause and nom == "PreToolUse":
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": PAUSE}}
    if pause and nom == "UserPromptSubmit":
        return {"decision": "block", "reason": PAUSE}
    return None


def assurer_compagnon():
    """Relance le compagnon s'il ne tourne pas ou si son code a changé (mise à jour sans rien faire)."""
    import socket
    import subprocess
    script = os.path.join(RACINE, "compagnon.py")
    if not os.path.exists(script):
        return
    try:
        version = (DOSSIER / "compagnon.version").read_text(encoding="utf-8")
    except OSError:
        version = ""
    a_jour = version == str(os.stat(script).st_mtime)
    try:
        socket.create_connection(("127.0.0.1", 47615), timeout=0.5).close()
        tourne = True
    except OSError:
        tourne = False
    if tourne and a_jour:
        return
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    exe = pythonw if os.path.exists(pythonw) else sys.executable
    subprocess.Popen([exe, script, "--remplacer"], cwd=RACINE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True,
                     creationflags=(0x00000008 | 0x00000200) if os.name == "nt" else 0)


def tu_as_ecrit(transcription, position):
    """Vrai si un message a été tapé dans VS Code pendant l'attente (Claude Code note
    « queue-operation enqueue » dans la transcription) : on rend la main tout de suite."""
    try:
        with open(transcription, "rb") as f:
            f.seek(position)
            return b'"operation":"enqueue"' in f.read().replace(b" ", b"")
    except OSError:
        return False


def message_du_site(sid, pilote, transcription=""):
    """Fin de tour : un message envoyé depuis le site devient le prompt suivant de l'agent.
    Mode piloté : on attend ce message (comme un relais), sinon on regarde une seule fois.
    L'attente s'arrête dès que tu tapes quelque chose dans VS Code : VS Code reste prioritaire."""
    debut = time.time()
    try:
        position = os.path.getsize(transcription)
    except OSError:
        position = None
    while True:
        try:
            m = sessions.prendre("message", sid)
        except Exception as err:
            erreur(f"messages du site : {err!r}")
            return None
        if m:
            sessions.resultat(m[0], {"livre": True})
            return {"decision": "block", "reason": f"Nouveau message envoyé depuis AgentGuard :\n\n{m[1]}"}
        if not pilote or time.time() - debut > ATTENTE_MAX:
            return None
        for _ in range(3):  # 3 s entre deux questions au site, mais on surveille VS Code chaque seconde
            time.sleep(1)
            if position is not None and tu_as_ecrit(transcription, position):
                return None
        if int(time.time() - debut) % 15 < 3:  # le site a pu couper le pilotage ou mettre en pause
            etat = sessions.mettre_a_jour(sid, {"statut": "prête"}, forcer=True)
            if etat["pause"] or not etat["pilote"]:
                return None


def main():
    try:
        evt = json.load(sys.stdin)
    except Exception:
        return
    try:
        bloque = suivre_session(evt, datetime.now(timezone.utc).astimezone())
    except Exception as err:
        erreur(f"suivi session : {err!r}")
        bloque = None
    if bloque or evt.get("hook_event_name", "PreToolUse") != "PreToolUse":
        if bloque:
            print(json.dumps(bloque))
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

    if outil in ("Bash", "PowerShell"):  # sous Windows, Claude Code peut utiliser l'outil PowerShell
        commande = entree.get("command", "")
        if not garde.concerne(commande, MODE["demo"]):
            return  # commande ordinaire : suivie par le compagnon
        ligne.update(type="installation", commande=commande[:500])
        if True:
            analyse = analyser(commande, cwd)
            if analyse:
                ligne["type"] = analyse["type"]
                ligne["analyse"] = analyse
                if analyse["decision"] != "allow":
                    reponse = {"hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": analyse["decision"],
                        "permissionDecisionReason": analyse["raison"],
                    }}
    else:
        return  # fichiers et autres actions : suivis par le compagnon

    ecrire(ligne)
    if reponse:
        print(json.dumps(reponse))


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        erreur(repr(err))
    sys.exit(0)
