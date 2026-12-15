"""
AgentGuard - point d'entrée unique de l'analyse d'une commande  —  partie Axel
==============================================================================
Réunit les trois gardes et rend UNE décision pour toute la commande :

  1. paquets Python / JavaScript : Scanner (Magaret) -> Entonnoir -> Scoring (Donia)
  2. autres langages et logiciels système : autres_paquets.py
  3. téléchargements (curl, wget, Invoke-WebRequest, git clone...) : telechargements.py

Utilisé par le hook (avant chaque commande d'un agent) et par le compagnon
(bouton « Vérifier » du site). Même format que pipeline.resume_journal.

MODE DÉMO (interrupteur du site) : seulement la garde 1, c'est-à-dire le périmètre
présenté à l'oral (Python + JavaScript, entonnoir + scoring). Les gardes 2 et 3 sont coupées.
"""
import autres_paquets
import telechargements
from decision import pire
from detection import detecter_installations


def concerne(commande: str, demo: bool = False) -> bool:
    """Vrai si la commande installe (ou, hors mode démo, télécharge) quelque chose."""
    if demo:
        return bool(detecter_installations(commande))
    return bool(detecter_installations(commande) or autres_paquets.detecter(commande) or telechargements.concerne(commande))


def analyser(commande: str, cwd: str | None = None, demo: bool = False) -> dict | None:
    paquets, moteurs, decision = [], [], "allow"
    if detecter_installations(commande):
        from pipeline import analyser_commande, resume_journal  # lent à charger : seulement si besoin
        a = analyser_commande(commande, cwd=cwd)
        if a["is_install"]:
            r = resume_journal(a)
            if demo:  # mode démo : exactement la chaîne présentée à l'oral, rien d'autre
                return {**r, "type": "installation"}
            paquets += r["paquets"]
            decision = pire(decision, r["decision"])
            moteurs.append("scanner + scoring")
    gardes = () if demo else ((autres_paquets, "registres + OSV.dev"), (telechargements, "garde des téléchargements"))
    for module, nom in gardes:
        trouves = module.analyser(commande)
        if trouves:
            paquets += trouves
            moteurs.append(nom)
            for p in trouves:
                decision = pire(decision, p["decision"])
    if not paquets:
        return None
    raisons = [f"{p['package']} : {p['decision'].upper()} – {(p.get('raisons_filtre') or [''])[0]}"
               for p in paquets if p["decision"] != "allow"]
    return {"decision": decision, "raison": "AgentGuard : " + (" | ".join(raisons) or "aucun risque connu"),
            "paquets": paquets, "moteur": " · ".join(moteurs),
            "type": "telechargement" if all(p["ecosystem"] == "Téléchargement" for p in paquets) else "installation"}
