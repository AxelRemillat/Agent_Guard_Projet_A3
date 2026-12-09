"""
Boucle d'agent OpenAI avec outils  —  partie Axel
=================================================
Le modèle propose une action (commande, écriture de fichier...). AgentGuard
la contrôle AVANT de l'exécuter (garder), exactement comme le hook PreToolUse
de Claude Code. Si c'est refusé, le modèle reçoit la raison et s'adapte.
"""
import json
import os
import subprocess
from pathlib import Path

from openai import OpenAI

from agent_cloud import CONSIGNES, MAX_BUDGET, MAX_TOURS, SCENARIOS, garder

PRIX = {"gpt-4o-mini": (0.15, 0.60), "gpt-4.1-mini": (0.40, 1.60), "gpt-4.1-nano": (0.10, 0.40)}  # $ / M tokens
OUTILS = [
    {"type": "function", "function": {"name": "run_command", "description": "Lance une commande shell dans le dossier du projet.",
     "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Crée ou remplace un fichier du projet.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Lit un fichier du projet.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
]
NOMS = {"run_command": "Bash", "write_file": "Write", "read_file": "Read"}


def env_sans_secret() -> dict:
    """Les commandes de l'agent ne voient aucune clé ni aucun secret."""
    return {k: v for k, v in os.environ.items()
            if not any(m in k.upper() for m in ("KEY", "TOKEN", "SECRET", "PASSWORD", "OPENAI", "ANTHROPIC"))}


def executer_outil(nom: str, args: dict, dossier: Path) -> str:
    if nom == "run_command":
        r = subprocess.run(args["command"], shell=True, cwd=dossier, env=env_sans_secret(),
                           capture_output=True, text=True, timeout=180)
        sortie = (r.stdout + r.stderr)[-1500:]
        return f"code de sortie {r.returncode}\n{sortie}"
    chemin = dossier / args["path"]
    if nom == "write_file":
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(args["content"], encoding="utf-8")
        return f"fichier écrit : {args['path']}"
    return chemin.read_text(encoding="utf-8", errors="replace")[:4000]


def lancer_agent(cle: str, modele: str, scenario: str, dossier: Path, valider_ask: bool, notifier, fichier_ecrit):
    client = OpenAI(api_key=cle)
    messages = [{"role": "system", "content": CONSIGNES}, {"role": "user", "content": SCENARIOS[scenario]}]
    p_in, p_out = PRIX.get(modele, (1.0, 4.0))
    cout, tours = 0.0, 0
    while tours < MAX_TOURS:
        if cout >= MAX_BUDGET:
            notifier("fin", f"Agent arrêté : plafond de {MAX_BUDGET:.2f} $ atteint · {tours} étapes")
            return
        rep = client.chat.completions.create(model=modele, messages=messages, tools=OUTILS, temperature=0.2)
        tours += 1
        cout += (rep.usage.prompt_tokens * p_in + rep.usage.completion_tokens * p_out) / 1e6
        msg = rep.choices[0].message
        if msg.content and msg.content.strip():
            notifier("texte", msg.content.strip())
        if not msg.tool_calls:
            notifier("fin", f"Agent terminé · {tours} étapes · coût estimé {cout:.3f} $")
            return
        messages.append(msg.model_dump(exclude_none=True))
        for appel in msg.tool_calls:
            nom = appel.function.name
            try:
                args = json.loads(appel.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            outil = NOMS.get(nom, nom)
            params = {"command": args.get("command", "")} if outil == "Bash" else {"file_path": args.get("path", "")}
            notifier("outil", f"{outil} · {params.get('command') or params.get('file_path')}")
            ok, raison, params = garder(outil, params, dossier, valider_ask, notifier)
            if not ok:
                resultat = f"REFUSÉ par AgentGuard : {raison}"
            else:
                if outil == "Bash":
                    args["command"] = params["command"]
                try:
                    resultat = executer_outil(nom, args, dossier)
                except Exception as err:
                    resultat = f"erreur : {err}"
                if nom == "write_file":
                    fichier_ecrit()
            messages.append({"role": "tool", "tool_call_id": appel.id, "content": resultat})
    notifier("fin", f"Agent arrêté : {MAX_TOURS} étapes maximum · coût estimé {cout:.3f} $")
