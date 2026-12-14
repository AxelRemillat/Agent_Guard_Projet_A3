"""
Installation d'AgentGuard sur un PC (une seule fois)
====================================================
    python installer.py                 installe le hook pour tous les agents Claude Code
    python installer.py --desinstaller  le retire

Ce que fait le script :
  1. ajoute le hook AgentGuard dans la configuration GLOBALE de Claude Code
     (~/.claude/settings.json), avec une sauvegarde du fichier d'origine ;
  2. crée ~/.agentguard/config.json avec le code de l'appareil, qui sert à
     retrouver ses agents sur le site ;
  3. relie le PC au site si une adresse de base en ligne est fournie
     (--url et --cle, ou variables AGENTGUARD_URL / AGENTGUARD_CLE).
"""
import argparse
import json
import secrets
import shutil
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent
HOOK = RACINE / ".claude" / "hooks" / "agentguard_hook.py"
SETTINGS = Path.home() / ".claude" / "settings.json"
sys.path.insert(0, str(RACINE / "interface"))
from journal import CONFIG, DOSSIER, config  # noqa: E402

MARQUE = "agentguard_hook.py"


def lire_settings() -> dict:
    if SETTINGS.exists():
        shutil.copy2(SETTINGS, SETTINGS.with_name(f"settings.avant-agentguard-{datetime.now():%Y%m%d-%H%M%S}.json"))
        return json.loads(SETTINGS.read_text(encoding="utf-8") or "{}")
    return {}


# PreToolUse : contrôle des actions ; les autres : suivi des sessions sur le site
EVENEMENTS = ["PreToolUse", "UserPromptSubmit", "Notification", "Stop", "SessionStart", "SessionEnd"]


def retirer(settings: dict) -> dict:
    hooks = settings.setdefault("hooks", {})
    for nom in EVENEMENTS:
        groupes = hooks.get(nom, [])
        garder = [g for g in groupes if not any(MARQUE in h.get("command", "") for h in g.get("hooks", []))]
        if garder:
            hooks[nom] = garder
        else:
            hooks.pop(nom, None)
    return settings


def installer(url: str | None, cle: str | None):
    settings = retirer(lire_settings())
    commande = f'"{Path(sys.executable).as_posix()}" "{HOOK.as_posix()}"'
    for nom in EVENEMENTS:
        groupe = {"hooks": [{"type": "command", "command": commande, "timeout": 20 if nom == "PreToolUse" else 10}]}
        if nom == "PreToolUse":
            groupe["matcher"] = "*"
        settings["hooks"].setdefault(nom, []).append(groupe)
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")

    cfg = config()
    cfg.setdefault("code", "AG-" + secrets.token_hex(4).upper())
    if url and cle:
        cfg.update(supabase_url=url, supabase_cle=cle)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    print("\nAgentGuard est installé pour tous vos agents Claude Code.")
    print(f"  Hook     : {commande}")
    print(f"  Journal  : {DOSSIER / 'journal.jsonl'}")
    print(f"  Code de cet appareil : {cfg['code']}")
    print("  Liaison avec le site : " + ("activée" if cfg.get("supabase_url") else "non configurée (mode local)"))
    print("\nRedémarrez vos sessions Claude Code (ou tapez /hooks) pour que le hook soit pris en compte.")


def desinstaller():
    settings = retirer(lire_settings())
    SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Hook AgentGuard retiré de la configuration de Claude Code (journal conservé).")


if __name__ == "__main__":
    import os
    p = argparse.ArgumentParser(description="Installe AgentGuard pour tous les agents Claude Code du PC")
    p.add_argument("--desinstaller", action="store_true")
    p.add_argument("--url", default=os.environ.get("AGENTGUARD_URL"))
    p.add_argument("--cle", default=os.environ.get("AGENTGUARD_CLE"))
    a = p.parse_args()
    desinstaller() if a.desinstaller else installer(a.url, a.cle)
