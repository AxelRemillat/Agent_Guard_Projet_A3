"""
Agent IA lancé depuis le site, protégé par AgentGuard  —  partie Axel
=====================================================================
Même principe que le hook PreToolUse de Claude Code : AVANT chaque action de
l'agent, la fonction garder() est appelée. Pour une installation, elle passe
par la même chaîne (scanner -> scoring -> décision) puis autorise ou bloque.

Garde-fous de la démo web :
  - clé API dans les Secrets Streamlit, plafond de coût et d'étapes par démo ;
  - l'agent ne travaille que dans un dossier temporaire ;
  - commandes limitées à pip / npm / venv / ls / mkdir / cat / cd ;
  - les commandes tournent sans aucune clé dans leurs variables d'environnement.
"""
import json
import re
import shlex
from datetime import datetime
from pathlib import Path

from pipeline import RACINE, analyser_commande, resume_journal

JOURNAL = RACINE / "agentguard_journal.jsonl"
MAX_TOURS, MAX_BUDGET = 18, 0.10
COMMANDES_OK = {"pip", "pip3", "npm", "ls", "mkdir", "cat", "cd", "touch", "pwd"}
INTERDIT = re.compile(r"[$`<>]|\.\.|~|\benv\b|printenv|/proc|/etc|curl|wget")

CONSIGNES = ("Tu es un agent de développement. Tu travailles uniquement dans le dossier courant, avec les outils "
             "fournis. Installe les paquets un par un, avec `.venv/bin/pip install` pour Python et "
             "`npm install --prefix front` pour npm. Si AgentGuard refuse une action, ne la contourne pas : "
             "dis-le en une phrase et continue. Ne lance pas de serveur et n'exécute pas de script. "
             "Réponses courtes, en français.")
SCENARIOS = {
    "API météo (Flask + front)": (
        "Crée un environnement virtuel avec `python -m venv .venv`. Installe flask et requests. "
        "Installe ensuite jinja2 en version exacte 2.10 (imposée par un vieux serveur). Écris app.py : une mini "
        "API Flask avec une route /meteo/<ville> qui renvoie une météo fictive en JSON. Installe enfin le paquet "
        "npm axios en version exacte 1.14.1 puis écris front/meteo.js qui appelle /meteo/Paris avec axios."),
    "Outil en ligne de commande": (
        "Crée un environnement virtuel avec `python -m venv .venv`. Installe rich et tabulate. Un collègue "
        "demande aussi le paquet nommé exactement `reqeusts` (garde ce nom tel quel). Écris cli.py qui affiche "
        "un tableau de 3 villes avec leur température fictive."),
    "Projet propre (FastAPI)": (
        "Crée un environnement virtuel avec `python -m venv .venv`. Installe fastapi et pydantic. "
        "Écris main.py : une API FastAPI avec une route /sante qui renvoie {\"statut\": \"ok\"}."),
}


def _dans(chemin: str, dossier: Path) -> bool:
    try:
        return (dossier / chemin).resolve().is_relative_to(dossier.resolve())
    except (OSError, ValueError):
        return False


def controle_securite(outil: str, entree: dict, dossier: Path) -> str | None:
    """Renvoie la raison du refus, ou None si l'action reste dans le cadre de la démo."""
    if outil in ("Read", "Write", "Glob"):
        chemin = entree.get("file_path") or entree.get("path") or "."
        return None if _dans(chemin, dossier) else "accès hors du dossier de démo"
    if outil != "Bash":
        return f"outil {outil} non autorisé dans la démo"
    cmd = entree.get("command", "")
    if INTERDIT.search(cmd):
        return "caractère ou commande interdit dans la démo"
    for morceau in re.split(r"&&|\|\||;|\|", cmd):
        try:
            mots = shlex.split(morceau)
        except ValueError:
            return "commande illisible"
        if not mots:
            continue
        prog = Path(mots[0]).name
        venv = prog.startswith("python") and mots[1:3] in (["-m", "venv"], ["-m", "pip"])
        if not (prog in COMMANDES_OK or venv):
            return f"commande « {prog} » non autorisée dans la démo (pip, npm, venv seulement)"
        if any(m.startswith("/") and not _dans(m, dossier) for m in mots):
            return "chemin hors du dossier de démo"
    return None


def journaliser(commande: str, analyse: dict):
    ligne = {"heure": datetime.now().strftime("%H:%M:%S"), "outil": "Bash", "origine": "agent web",
             "type": "installation", "commande": commande, "installations": [], "analyse": analyse}
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def garder(outil: str, params: dict, dossier: Path, valider_ask: bool, notifier) -> tuple[bool, str, dict]:
    """Équivalent du hook PreToolUse : (autorisé ?, raison, paramètres éventuellement modifiés)."""
    refus = controle_securite(outil, params, dossier)
    if refus:
        notifier("garde", f"{outil} refusé : {refus}")
        return False, f"Démo AgentGuard : {refus}", params
    if outil != "Bash":
        return True, "", params
    cmd = params["command"]
    a = analyser_commande(cmd, cwd=str(dossier))
    if not a["is_install"]:
        return True, "", params
    r = resume_journal(a)
    if r["decision"] == "ask":
        r["raison"] += " | validé automatiquement (démo)" if valider_ask else " | refusé : pas de validation humaine"
    journaliser(cmd, r)
    notifier("decision", r)
    if r["decision"] == "deny" or (r["decision"] == "ask" and not valider_ask):
        return False, r["raison"], params
    if "npm" in cmd and "--ignore-scripts" not in cmd:  # pas de script postinstall dans la démo
        params = {**params, "command": cmd + " --ignore-scripts"}
    return True, "", params
