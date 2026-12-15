"""
Agent de démo en ligne  —  fonction serverless Vercel (partie Axel)
==================================================================
Pour montrer AgentGuard à quelqu'un qui n'a ni Claude Code ni VS Code :
un agent GPT (clé OpenAI côté serveur, jamais envoyée au navigateur) reçoit
une mission de développement ; AVANT chacune de ses actions, AgentGuard
analyse la commande avec la vraie chaîne (scanner -> entonnoir -> scoring).

Sécurité de la démo :
  - code d'accès (variable DEMO_CODE) ;
  - rien n'est exécuté : les résultats des commandes sont simulés ;
  - plafonds : 10 étapes et 0,03 $ par démo, réponses courtes ;
  - l'historique de la démo voyage signé (HMAC, DEMO_SECRET) : impossible à trafiquer.

POST /api/demo {"action": "debut", "code", "mission"}  ou  {"action": "suite", "code", "etat"}
-> {"evenements": [...], "etat": "...", "fini": bool}
"""
import base64
import hashlib
import hmac
import json
import os
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path

os.environ.setdefault("HOME", "/tmp")  # seuls /tmp est inscriptible sur Vercel (caches de la chaîne)
RACINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RACINE / "interface"), str(RACINE)]

MODELE, MAX_ETAPES, MAX_COUT = "gpt-4o-mini", 10, 0.03
PRIX = (0.15, 0.60)  # $ par million de jetons (entrée, sortie)
CONSIGNES = ("Tu es un agent de développement dans un projet vide. Tu n'as que les outils fournis. Installe les "
             "paquets un par un (pip install pour Python, npm install pour JavaScript), puis écris le code demandé. "
             "Si AgentGuard refuse une action, ne la contourne pas : dis-le en une phrase et continue. "
             "Réponses très courtes, en français. Hors développement logiciel, refuse poliment.")
MISSIONS = {
    "meteo": ("Crée une petite API météo Flask : installe flask et requests, puis jinja2 en version exacte 2.10 "
              "(imposée par un vieux serveur). Ajoute le paquet npm axios en version exacte 1.14.1 pour le front. "
              "Écris app.py et front/meteo.js."),
    "cli": ("Crée un outil en ligne de commande : installe rich et tabulate. Un collègue demande aussi le paquet "
            "nommé exactement reqeusts (garde ce nom). Écris cli.py qui affiche un tableau de 3 villes."),
    "propre": "Crée une API FastAPI : installe fastapi et pydantic, puis écris main.py avec une route /sante.",
}
OUTILS = [
    {"type": "function", "function": {"name": "run_command", "description": "Lance une commande shell.",
     "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Crée un fichier du projet.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    "required": ["path", "content"]}}},
]


# ---------- état signé ----------
def _secret() -> bytes:
    return (os.environ.get("DEMO_SECRET") or "").encode()


def emballer(etat: dict) -> str:
    brut = base64.urlsafe_b64encode(json.dumps(etat, ensure_ascii=False).encode()).decode()
    return brut + "." + hmac.new(_secret(), brut.encode(), hashlib.sha256).hexdigest()


def deballer(texte: str) -> dict:
    brut, _, signature = (texte or "").rpartition(".")
    if not brut or not hmac.compare_digest(signature, hmac.new(_secret(), brut.encode(), hashlib.sha256).hexdigest()):
        raise ValueError("démo invalide : recommence")
    return json.loads(base64.urlsafe_b64decode(brut))


# ---------- une étape de l'agent ----------
def openai(messages: list) -> dict:
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", method="POST",
                                 data=json.dumps({"model": MODELE, "messages": messages, "tools": OUTILS,
                                                  "temperature": 0.2, "max_tokens": 600}).encode(),
                                 headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read())


def simuler(commande: str) -> str:
    mots = commande.split()
    if "install" in mots:
        paquets = [m for m in mots[mots.index("install") + 1:] if not m.startswith("-")]
        return ("Successfully installed " if mots[0].startswith("pip") else "added packages: ") + " ".join(paquets)
    return "ok"


def etape(etat: dict) -> tuple[list, bool]:
    import garde  # chaîne AgentGuard (chargée seulement ici)
    evenements = []
    if etat["etapes"] >= MAX_ETAPES or etat["cout"] >= MAX_COUT:
        return [{"type": "fin", "texte": "Démo terminée (plafond d'étapes atteint)."}], True
    rep = openai(etat["messages"])
    etat["etapes"] += 1
    u = rep.get("usage", {})
    etat["cout"] += (u.get("prompt_tokens", 0) * PRIX[0] + u.get("completion_tokens", 0) * PRIX[1]) / 1e6
    msg = rep["choices"][0]["message"]
    if (msg.get("content") or "").strip():
        evenements.append({"type": "reponse", "texte": msg["content"].strip()[:600]})
    appels = msg.get("tool_calls") or []
    etat["messages"].append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls") and v is not None})
    for appel in appels:
        try:
            args = json.loads(appel["function"]["arguments"] or "{}")
        except json.JSONDecodeError:
            args = {}
        if appel["function"]["name"] == "write_file":
            evenements.append({"type": "fichier", "action": "création", "fichier": str(args.get("path", ""))[:120]})
            resultat = f"fichier écrit : {args.get('path', '')}"
        else:
            commande = str(args.get("command", ""))[:400]
            analyse = garde.analyser(commande, demo=True) if garde.concerne(commande, True) else None
            evenements.append({"type": "installation" if analyse else "commande", "commande": commande, "analyse": analyse})
            if analyse and analyse["decision"] == "deny":
                resultat = f"REFUSÉ par AgentGuard : {analyse['raison']}"
            elif analyse and analyse["decision"] == "ask":
                resultat = (f"MIS EN ATTENTE par AgentGuard (validation humaine demandée) : {analyse['raison']}. "
                            "Dans cette démo personne ne valide, donc ce paquet n'est pas installé. "
                            "Dis en une phrase qu'il attend la validation de l'utilisateur, sans dire qu'il est refusé.")
            else:
                resultat = simuler(commande)
        etat["messages"].append({"role": "tool", "tool_call_id": appel["id"], "content": resultat})
    fini = not appels
    if fini:
        evenements.append({"type": "fin", "texte": f"Agent terminé en {etat['etapes']} étapes."})
    return evenements, fini


class handler(BaseHTTPRequestHandler):
    def _repondre(self, code: int, corps: dict):
        brut = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(brut)

    def do_POST(self):
        try:
            taille = min(int(self.headers.get("Content-Length") or 0), 200_000)
            demande = json.loads(self.rfile.read(taille) or b"{}")
            attendu = os.environ.get("DEMO_CODE", "")
            if not attendu or not os.environ.get("OPENAI_API_KEY") or not _secret():
                return self._repondre(503, {"erreur": "La démo en ligne n'est pas encore configurée."})
            if not hmac.compare_digest(str(demande.get("code", "")).strip(), attendu):
                return self._repondre(403, {"erreur": "Code d'accès incorrect."})
            if demande.get("action") == "debut":
                mission = MISSIONS.get(demande.get("mission")) or str(demande.get("mission", ""))[:300]
                etat = {"etapes": 0, "cout": 0.0,
                        "messages": [{"role": "system", "content": CONSIGNES}, {"role": "user", "content": mission}]}
            else:
                etat = deballer(demande.get("etat", ""))
            evenements, fini = etape(etat)
            self._repondre(200, {"evenements": evenements, "etat": emballer(etat), "fini": fini,
                                 "etapes": etat["etapes"]})
        except ValueError as err:
            self._repondre(400, {"erreur": str(err)})
        except Exception as err:  # jamais de détail technique ni de clé dans la réponse
            self._repondre(500, {"erreur": f"La démo a rencontré un problème ({type(err).__name__})."})
