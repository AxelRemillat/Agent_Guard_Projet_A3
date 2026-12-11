"""
Journal des actions des agents  —  local + liaison en ligne
===========================================================
- Local : ~/.agentguard/journal.jsonl (une ligne JSON par action), partagé par
  tous les agents Claude Code du PC (hook installé globalement).
- En ligne (optionnel) : si ~/.agentguard/config.json contient une adresse
  Supabase, chaque action est aussi envoyée à la base, rangée sous le code de
  l'appareil. Le site lit ensuite les actions de ce code.
Rien ne doit jamais bloquer l'agent : toutes les erreurs réseau sont ignorées.
"""
import json
import os
import urllib.request
from pathlib import Path

DOSSIER = Path(os.environ.get("AGENTGUARD_HOME") or Path.home() / ".agentguard")
JOURNAL = DOSSIER / "journal.jsonl"
CONFIG = DOSSIER / "config.json"


def config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def ecrire(evenement: dict):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(evenement, ensure_ascii=False) + "\n")
    cfg = config()
    if cfg.get("supabase_url") and cfg.get("supabase_cle") and cfg.get("code"):
        envoyer(cfg, evenement)


def envoyer(cfg: dict, evenement: dict, timeout: float = 2.5):
    """Envoie une action à la base en ligne (insertion seule)."""
    try:
        req = urllib.request.Request(
            cfg["supabase_url"].rstrip("/") + "/rest/v1/evenements", method="POST",
            data=json.dumps({"code": cfg["code"], "donnees": evenement}).encode("utf-8"),
            headers={"apikey": cfg["supabase_cle"], "Authorization": f"Bearer {cfg['supabase_cle']}",
                     "Content-Type": "application/json", "Prefer": "return=minimal"})
        urllib.request.urlopen(req, timeout=timeout).close()
    except Exception:
        pass  # hors ligne : l'action reste dans le journal local


def lire_local(chemin: Path = JOURNAL) -> list[dict]:
    if not chemin.exists():
        return []
    out = []
    for brut in chemin.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(brut))
        except json.JSONDecodeError:
            pass
    return out


def lire_en_ligne(url: str, cle: str, code: str, timeout: float = 6) -> list[dict]:
    """Actions d'un appareil, lues via la fonction SQL lire_evenements(code)."""
    req = urllib.request.Request(
        url.rstrip("/") + "/rest/v1/rpc/lire_evenements", method="POST",
        data=json.dumps({"p_code": code}).encode("utf-8"),
        headers={"apikey": cle, "Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as rep:
        return [ligne["donnees"] for ligne in json.loads(rep.read().decode("utf-8"))]
