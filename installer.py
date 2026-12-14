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
import os
import subprocess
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
COMPAGNON = RACINE / "compagnon.py"
DEMARRAGE = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/AgentGuard.vbs"


def python_fenetre_cachee() -> str:
    """pythonw.exe (sans fenêtre) s'il existe à côté de python.exe."""
    w = Path(sys.executable).with_name("pythonw.exe")
    return str(w if w.exists() else sys.executable)


def installer_compagnon():
    """Lance le compagnon maintenant et à chaque démarrage de Windows."""
    if os.name != "nt":
        print("  Compagnon : lancez « python compagnon.py & » (démarrage automatique : Windows seulement)")
        return
    DEMARRAGE.parent.mkdir(parents=True, exist_ok=True)
    DEMARRAGE.write_text(f'CreateObject("WScript.Shell").Run """{python_fenetre_cachee()}"" ""{COMPAGNON}""", 0, False\n',
                         encoding="utf-16")  # VBScript lit l'Unicode avec BOM
    subprocess.Popen([python_fenetre_cachee(), str(COMPAGNON), "--remplacer"], cwd=str(RACINE), stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                     creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    print(f"  Compagnon : lancé, et relancé à chaque démarrage ({DEMARRAGE.name})")


SITE = "https://agentguard-projet.vercel.app"


def lien_site(cfg: dict):
    """Ouvre le tableau de bord déjà relié à ce PC (code + clé dans le # de l'adresse, jamais envoyés au serveur)."""
    if not cfg.get("supabase_url"):
        return
    try:
        from sessions import cle_pilotage
        cle = cle_pilotage()
    except Exception as err:
        print(f"  Clé de pilotage : non enregistrée ({err})")
        return
    lien = f"{SITE}/#code={cfg['code']}&cle={cle}"
    (DOSSIER / "lien_tableau_de_bord.url").write_text(f"[InternetShortcut]\nURL={lien}\n", encoding="utf-8")
    print(f"  Tableau de bord : raccourci créé dans {DOSSIER / 'lien_tableau_de_bord.url'}")
    import webbrowser
    webbrowser.open(lien)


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
        groupe = {"hooks": [{"type": "command", "command": commande, "timeout": {"PreToolUse": 20, "Stop": 3600}.get(nom, 10)}]}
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
    lien_site(cfg)
    installer_compagnon()
    print("  Liaison avec le site : " + ("activée" if cfg.get("supabase_url") else "non configurée (mode local)"))
    print("\nRedémarrez vos sessions Claude Code (ou tapez /hooks) pour que le hook soit pris en compte.")


def desinstaller():
    settings = retirer(lire_settings())
    SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    if DEMARRAGE.exists():
        DEMARRAGE.unlink()
    print("Hook AgentGuard retiré de la configuration de Claude Code (journal conservé).")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Installe AgentGuard pour tous les agents Claude Code du PC")
    p.add_argument("--desinstaller", action="store_true")
    p.add_argument("--url", default=os.environ.get("AGENTGUARD_URL"))
    p.add_argument("--cle", default=os.environ.get("AGENTGUARD_CLE"))
    a = p.parse_args()
    desinstaller() if a.desinstaller else installer(a.url, a.cle)
