"""
AgentGuard - affichage en direct du journal (2e terminal)
=========================================================
Lancer :  python agentguard_live.py
Affiche ce qui est déjà dans agentguard_journal.jsonl, puis le lit en continu
(comme un « tail -f ») et affiche chaque nouvelle action de l'agent Claude Code.
Pour repartir de zéro : supprimer agentguard_journal.jsonl avant de lancer.
Les installations de paquets sont mises en avant.  Ctrl+C pour arrêter.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "interface"))
from journal import JOURNAL  # ~/.agentguard/journal.jsonl, commun à tous les agents du PC  # noqa: E402
JOURNAL = str(JOURNAL)

os.system("")  # active les couleurs dans le terminal Windows
try:
    sys.stdout.reconfigure(encoding="utf-8")  # emojis/accents sous Windows
except Exception:
    pass
GRIS, BLEU, JAUNE, VERT, GRAS, FIN = "\033[90m", "\033[94m", "\033[93m", "\033[92m", "\033[1m", "\033[0m"
ROUGE = "\033[91m"
DECISION = {"allow": (VERT, "🟢 AUTORISÉ"), "ask": (JAUNE, "🟠 À VALIDER"), "deny": (ROUGE, "🔴 BLOQUÉ")}

compteur = {"installation": 0, "paquets": 0, "commande": 0, "fichier": 0}


def afficher(e):
    t = e.get("type")
    compteur[t] = compteur.get(t, 0) + 1
    h = f"{GRIS}[{e.get('heure', '')}]{FIN}"
    if t == "installation":
        for ins in e["installations"]:
            paquets = ins["paquets"] or ["(depuis un fichier de dépendances)"]
            compteur["paquets"] += len(ins["paquets"])
            print(f"{h} {JAUNE}{GRAS}📦 INSTALLATION {ins['gestionnaire'].upper()}{FIN}  →  {GRAS}{', '.join(paquets)}{FIN}")
        print(f"           {GRIS}commande : {e['commande']}{FIN}")
        a = e.get("analyse")  # étape 2 : résultat scanner + scoring + décision
        if a:
            coul, txt = DECISION[a["decision"]]
            print(f"           {coul}{GRAS}{txt}{FIN}  {GRIS}{a['raison']}{FIN}")
    elif t == "fichier":
        print(f"{h} {BLEU}📝 {e['action']:<12}{FIN} {e['fichier']}")
    else:
        cmd = e.get("commande", "").replace("\n", " ")
        print(f"{h} {GRIS}⚙️  commande     {cmd[:90]}{FIN}")


def bilan():
    print(f"\n{VERT}{GRAS}Bilan : {compteur['installation']} installation(s), {compteur['paquets']} paquet(s), "
          f"{compteur['fichier']} fichier(s), {compteur['commande']} autre(s) commande(s){FIN}")


def main():
    print(f"{GRAS}🛡️  AgentGuard — journal des actions de l'agent (en direct){FIN}")
    print(f"{GRIS}Fichier surveillé : {JOURNAL}{FIN}")
    print(f"{GRIS}En attente des actions de Claude Code... (Ctrl+C pour arrêter){FIN}\n")
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    open(JOURNAL, "a").close()  # crée le fichier s'il n'existe pas
    with open(JOURNAL, encoding="utf-8") as f:
        # on affiche d'abord ce qui est deja dans le journal, puis les nouvelles actions
        while True:
            ligne = f.readline()
            if not ligne:
                time.sleep(0.3)
                continue
            try:
                afficher(json.loads(ligne))
            except (json.JSONDecodeError, KeyError):
                pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        bilan()
