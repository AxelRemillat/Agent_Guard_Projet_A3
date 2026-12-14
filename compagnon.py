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
import socket
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "interface"))
import sessions  # noqa: E402
from detection import detecter_installations  # noqa: E402
from journal import DOSSIER, ecrire  # noqa: E402

PROJETS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
JOURS_HISTOIRE = 7  # sessions plus anciennes : ignorées
PORT_VERROU = 47615  # une seule instance par PC
FICHIERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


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
            elif o.get("name") == "Bash" and not detecter_installations(entree.get("command", "")):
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


def verifications():
    """Le site demande de vérifier un paquet : on lance la chaîne AgentGuard ici et on renvoie le verdict."""
    for _ in range(3):
        m = sessions.prendre("verifier")
        if not m:
            return
        try:
            from pipeline import analyser_commande, resume_journal
            a = analyser_commande(m[1])
            sessions.resultat(m[0], resume_journal(a) if a["is_install"] else {"pas_installation": True})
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
        if time.time() - dernier_signe > 30:  # signe de vie pour le site
            sessions.mettre_a_jour("_pc", {"ts": heure(None)[0], "compagnon": True}, forcer=True)
            dernier_signe = time.time()
        try:
            verifications()
        except Exception as err:
            log(f"vérifications : {err!r}")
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
