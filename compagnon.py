"""
Compagnon AgentGuard — suivi en temps réel de TOUTES les sessions Claude Code du PC
==================================================================================
Claude Code écrit chaque conversation, au fil de l'eau, dans
~/.claude/projects/<dossier>/<session>.jsonl. Le compagnon tourne en fond,
lit ces fichiers toutes les 2 secondes et envoie au site :
  - la fiche de chaque session (nom, dossier, état, action en cours...) ;
  - l'activité utile (messages, réponses, fichiers modifiés, commandes).
Il ne fait que LIRE : le blocage des paquets reste le travail du hook.

    pythonw compagnon.py           (lancé automatiquement au démarrage de Windows)
    python compagnon.py --une-fois (un seul passage, pour tester)
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "interface"))
import sessions  # noqa: E402
import garde  # noqa: E402
from journal import DOSSIER, ecrire  # noqa: E402

PROJETS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
JOURS_HISTOIRE = 7  # sessions plus anciennes : ignorées
PORT_VERROU = 47615  # une seule instance par PC
FICHIERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
MODE = {"demo": False}  # mode démo du PC (interrupteur du site), relu toutes les 30 s


def log(msg: str):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with open(DOSSIER / "compagnon.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def heure(ts: str) -> tuple[str, str]:
    try:
        d = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except (AttributeError, ValueError):
        d = datetime.now(timezone.utc).astimezone()
    return d.isoformat(timespec="seconds"), d.strftime("%H:%M:%S")


def resume_outil(nom: str, entree: dict) -> str:
    for k in ("command", "file_path", "notebook_path", "pattern", "url", "query", "description"):
        if entree.get(k):
            return f"{nom} · {str(entree[k])[:120]}"
    return nom


def textes(contenu) -> str:
    if isinstance(contenu, str):
        return contenu
    return " ".join(c.get("text", "") for c in contenu or [] if isinstance(c, dict) and c.get("type") == "text")


class Session:
    """État d'une session, mis à jour ligne par ligne."""

    def __init__(self, chemin: Path):
        self.chemin, self.position, self.fiche = chemin, 0, {"source": "compagnon"}
        self.evenements: list[dict] = []
        self.priorite_titre, self.texte_tour = 99, ""
        self.id = chemin.stem

    def lire(self, en_direct: bool) -> bool:
        taille = self.chemin.stat().st_size
        if taille < self.position:  # fichier réécrit
            self.position = 0
        if taille == self.position:
            return False
        with open(self.chemin, "rb") as f:
            f.seek(self.position)
            brut = f.read()
        fin = brut.rfind(b"\n") + 1  # on ne lit que les lignes complètes
        self.position += fin
        for ligne in brut[:fin].decode("utf-8", errors="replace").splitlines():
            try:
                self.traiter(json.loads(ligne), en_direct)
            except (json.JSONDecodeError, AttributeError, TypeError):
                continue
        return fin > 0

    def traiter(self, d: dict, en_direct: bool):
        f, type_ = self.fiche, d.get("type")
        t = sessions.titre_de_ligne(d)  # renommage (VS Code, /rename) ou titre automatique
        if t and t[0] <= self.priorite_titre:
            self.priorite_titre, f["titre"] = t
        if type_ not in ("user", "assistant") or d.get("isSidechain") or d.get("isMeta"):
            return
        ts, h = heure(d.get("timestamp"))
        cwd = (d.get("cwd") or f.get("cwd") or "").replace("\\", "/")
        f.update(ts=ts, cwd=cwd, projet=os.path.basename(cwd.rstrip("/")) or f.get("projet"))
        f.setdefault("debut", ts)
        base = {"ts": ts, "heure": h, "session": self.id, "projet": f["projet"], "cwd": cwd, "origine": "compagnon"}
        contenu = (d.get("message") or {}).get("content")
        if type_ == "user":
            texte = " ".join(textes(contenu).split())
            if texte and not texte.startswith("<") and "tool_result" not in str(contenu)[:200]:
                if texte.startswith("[Request interrupted"):
                    f["statut"] = "prête"
                    return
                f.update(statut="travaille", dernier_message=texte[:200])
                self.texte_tour = ""
                f.setdefault("premier_message", texte[:80])
                self.evenement(en_direct, {**base, "type": "message", "texte": texte[:300]})
            else:
                f["statut"] = "travaille"
            return
        outils = [c for c in contenu or [] if isinstance(c, dict) and c.get("type") == "tool_use"]
        texte = " ".join(textes(contenu).split())
        if texte:
            self.texte_tour = texte[:400]
        for o in outils:
            entree = o.get("input") or {}
            f["derniere_action"] = resume_outil(o.get("name", ""), entree)
            if o.get("name") in FICHIERS:
                chemin = str(entree.get("file_path") or entree.get("notebook_path") or "").replace("\\", "/")
                self.evenement(en_direct, {**base, "type": "fichier", "action": "création" if o["name"] == "Write"
                                           else "modification", "fichier": chemin.removeprefix(cwd).lstrip("/")})
            elif o.get("name") in ("Bash", "PowerShell") and not garde.concerne(entree.get("command", ""), MODE["demo"]):
                self.evenement(en_direct, {**base, "type": "commande", "commande": entree.get("command", "")[:300]})
        fini = (d.get("message") or {}).get("stop_reason") == "end_turn"
        f["statut"] = "prête" if fini else "travaille"
        if fini and self.texte_tour:
            f["derniere_reponse"] = self.texte_tour
            self.evenement(en_direct, {**base, "type": "reponse", "texte": self.texte_tour})
            self.texte_tour = ""

    def evenement(self, en_direct: bool, e: dict):
        if en_direct:  # au premier passage, on ne renvoie pas tout l'historique
            self.evenements.append(e)


# ---------- livraison des messages du site aux agents au repos ----------
# Un agent qui travaille dans VS Code reçoit le message par le hook à la fin de son tour.
# Un agent au repos n'a pas de tour en cours : le compagnon reprend sa session avec
# « claude -p <message> --resume <id> » (même conversation, visible sur le site et dans VS Code).
REPOS_SECONDES = 15
en_cours: dict[str, subprocess.Popen] = {}


def trouver_claude() -> str | None:
    if os.environ.get("AGENTGUARD_CLAUDE"):
        return os.environ["AGENTGUARD_CLAUDE"]
    trouve = shutil.which("claude")
    if trouve:
        return trouve
    return (trouver_claude_vscode() or [None])[0]


def trouver_claude_vscode() -> list[str]:
    """Binaires claude.exe fournis par l'extension VS Code, du plus récent au plus ancien."""
    candidats = []
    for editeur in (".vscode", ".cursor", ".vscode-insiders"):
        candidats += (Path.home() / editeur / "extensions").glob("anthropic.claude-code-*/**/claude.exe")
    return [str(c) for c in sorted(candidats, key=lambda c: c.stat().st_mtime, reverse=True) if os.access(c, os.X_OK)]


def lancer_claude(exe: str, message: str, sid: str, cwd: str) -> subprocess.Popen:
    sortie = open(DOSSIER / "livraisons.log", "a", encoding="utf-8")
    sortie.write(f"\n--- {datetime.now():%Y-%m-%d %H:%M:%S} session {sid[:8]}\n")
    sortie.flush()
    return subprocess.Popen(
        [exe, "-p", message, "--resume", sid, "--permission-mode", "auto"],
        cwd=cwd if cwd and os.path.isdir(cwd) else None, stdin=subprocess.DEVNULL, stdout=sortie,
        stderr=subprocess.STDOUT, env={**os.environ, "AGENTGUARD_HEADLESS": "1"},
        creationflags=0x08000000 if os.name == "nt" else 0)  # CREATE_NO_WINDOW


def livrer(suivies: dict):
    for sid, p in list(en_cours.items()):
        if p.poll() is not None:
            del en_cours[sid]
    for att in sessions.en_attente():
        sid = att["session"]
        s = next((x for x in suivies.values() if x.id == sid), None)
        if sid in en_cours or not s:
            continue
        f = s.fiche
        repos = time.time() - datetime.fromisoformat(f.get("ts", "2000-01-01T00:00:00+00:00")).timestamp()
        if repos < REPOS_SECONDES or (f.get("statut") == "travaille" and repos < 600):
            continue  # l'agent travaille : le hook livrera à la fin de son tour, dans VS Code
        if att.get("pilote") and att.get("attente_s", 0) < 45:
            continue  # agent piloté : son hook le reçoit DANS VS Code en quelques secondes ; on ne le lui prend pas
        exes = ([trouver_claude()] if shutil.which("claude") or os.environ.get("AGENTGUARD_CLAUDE") else []) + trouver_claude_vscode()
        if not exes:
            log("livraison impossible : commande claude introuvable (le message reste en attente)")
            continue
        m = sessions.prendre("message", sid)
        if not m:
            continue
        for exe in exes:  # si un binaire est verrouillé (mise à jour de l'extension…), on essaie le suivant
            try:
                en_cours[sid] = lancer_claude(exe, m[1], sid, f.get("cwd", ""))
                sessions.resultat(m[0], {"livre": True, "via": "compagnon"})
                log(f"message livré à la session {sid[:8]} (agent au repos, en arrière-plan)")
                break
            except OSError as err:
                log(f"lancement impossible avec {exe} : {err!r}")
        else:
            sessions.resultat(m[0], {"erreur": "impossible de lancer Claude Code sur ce PC"})


def verifications():
    """Le site demande de vérifier un paquet : on lance la chaîne AgentGuard ici et on renvoie le verdict."""
    for _ in range(3):
        m = sessions.prendre("verifier")
        if not m:
            return
        try:
            r = garde.analyser(m[1], demo=MODE["demo"])
            sessions.resultat(m[0], r or {"pas_installation": True})
        except Exception as err:
            sessions.resultat(m[0], {"erreur": str(err)[:300]})


def verrou():
    """Une seule instance : le port local sert de verrou, et « stop » reçu dessus arrête le compagnon
    (utilisé par l'installation pour remplacer une ancienne version)."""
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", PORT_VERROU))
    except OSError:
        return None
    s.listen(1)

    def ecouter():
        while True:
            conn, _ = s.accept()
            if conn.recv(16) == b"stop":
                log("arrêt demandé (nouvelle version)")
                os._exit(0)
            conn.close()
    threading.Thread(target=ecouter, daemon=True).start()
    return s


def arreter_ancien():
    try:
        with socket.create_connection(("127.0.0.1", PORT_VERROU), timeout=2) as c:
            c.sendall(b"stop")
        time.sleep(1.5)
    except OSError:
        pass  # aucun compagnon en cours


def boucle(une_fois: bool = False):
    suivies: dict[Path, Session] = {}
    premier, dernier_signe = True, 0.0
    log(f"démarrage, dossier surveillé : {PROJETS}")
    (DOSSIER / "compagnon.version").write_text(str(Path(__file__).stat().st_mtime), encoding="utf-8")
    try:
        sessions.cle_pilotage()
    except Exception as err:
        log(f"clé de pilotage : {err!r}")
    while True:
        limite = time.time() - JOURS_HISTOIRE * 86400
        for chemin in PROJETS.glob("*/*.jsonl"):
            try:
                if chemin.stat().st_mtime < limite:
                    continue
                s = suivies.setdefault(chemin, Session(chemin))
                if not s.lire(en_direct=not premier):
                    continue
                if not s.fiche.get("titre") and s.fiche.get("premier_message"):
                    s.fiche["titre"] = s.fiche["premier_message"]
                envoi = {k: v for k, v in s.fiche.items() if k != "premier_message"}
                sessions.mettre_a_jour(s.id, envoi, forcer=True)
                for e in s.evenements[-30:]:
                    ecrire(e)
                s.evenements.clear()
            except Exception as err:  # un fichier illisible ne doit pas arrêter le compagnon
                log(f"{chemin.name} : {err!r}")
        if premier:
            log(f"{len(suivies)} session(s) récentes trouvées")
        premier = False
        if time.time() - dernier_signe > (10 if premier else 30):  # signe de vie pour le site
            MODE["demo"] = sessions.mettre_a_jour("_pc", {"ts": heure(None)[0], "compagnon": True}, forcer=True)["demo"]
            dernier_signe = time.time()
        try:
            verifications()
            livrer(suivies)
        except Exception as err:
            log(f"vérifications / livraisons : {err!r}")
        if une_fois:
            return
        time.sleep(2)


if __name__ == "__main__":
    if "--remplacer" in sys.argv:
        arreter_ancien()
    if "--une-fois" in sys.argv:
        boucle(une_fois=True)
    elif (v := verrou()) is not None:
        try:
            boucle()
        except Exception as err:
            log(f"arrêt : {err!r}")
    else:
        print("Le compagnon AgentGuard tourne déjà.")
