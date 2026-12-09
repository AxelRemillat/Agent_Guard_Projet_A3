"""Onglet « Architecture » : support pour que chacune et chacun présente sa partie."""
import json

import streamlit as st

from composants import chaine
from pipeline import RACINE
from style import icone, pill

POIDS = json.loads((RACINE / "scoring" / "weights.json").read_text(encoding="utf-8"))
ACCENT = "#C96442"


def carte(ico: str, titre: str, qui: str, points: list[str]) -> str:
    items = "".join(f"<li style='margin:.35rem 0'>{p}</li>" for p in points)
    return (f'<div class="ag-carte" style="height:100%"><div style="display:flex;align-items:center;gap:.6rem">'
            f'<div style="width:38px;height:38px;border-radius:10px;background:#F5E6DD;color:{ACCENT};display:flex;'
            f'align-items:center;justify-content:center">{icone(ico, 20)}</div><div><div style="font-weight:600">'
            f'{titre}</div><div class="ag-muted">{qui}</div></div></div>'
            f'<ul style="margin:.8rem 0 0 1rem;font-size:.9rem">{items}</ul></div>')


def afficher():
    st.markdown("### Le problème")
    st.markdown(
        "Les agents IA de code (Claude Code, Copilot, Cursor) **installent des paquets tout seuls**. Ils peuvent "
        "se tromper de nom, inventer un paquet qui n'existe pas (*slopsquatting*) ou installer une version piégée. "
        "**AgentGuard contrôle chaque installation avant qu'elle s'exécute**, en moins de 2 secondes.")
    st.markdown(chaine([
        ("terminal", "Agent IA", "Claude Code", "veut installer", ACCENT),
        ("plug", "Hook PreToolUse", "Axel", "intercepte avant exécution", ACCENT),
        ("search", "Scanner", "Magaret", "failles, malware, nom", ACCENT),
        ("gauge", "Scoring", "Donia", "note de risque / 100", ACCENT),
        ("scale", "Décision", "Axel", "autorise, demande, bloque", ACCENT),
    ]), unsafe_allow_html=True)

    fam = POIDS["families"]
    t = POIDS["thresholds"]
    m, d, a = st.columns(3, gap="medium")
    m.markdown(carte("search", "Scanner de dépendances", "Magaret Ngwanya", [
        "Lit la commande : pip, npm, yarn, pnpm, uv, poetry",
        "<b>OSV.dev</b> : CVE et malwares connus",
        "<b>Registres</b> PyPI et npm : existence, âge, versions",
        "<b>Typosquatting</b> sur 5 000 paquets populaires",
        "Dependency confusion, imports non déclarés",
        "Trivy et Syft (SBOM) quand ils sont installés",
    ]), unsafe_allow_html=True)
    d.markdown(carte("gauge", "Moteur de scoring", "Donia Gheyouche", [
        f"Vulnérabilités : <b>{fam['vulnerabilities']} pts</b> (3 × CVSS max)",
        f"Intégrité : <b>{fam['integrity']} pts</b> (hash, provenance)",
        f"Comportement : <b>{fam['behavior']} pts</b> (scripts, secrets)",
        f"Réputation : <b>{fam['reputation']} pts</b> · Historique : <b>{fam['history']} pts</b>",
        f"Seuils : modéré {t['moderate']} · élevé {t['high']} · critique {t['critical']}",
        "Malware, hash invalide, faille exploitée : bloqué d'office",
    ]), unsafe_allow_html=True)
    a.markdown(carte("scale", "Hook, décision, interface", "Axel Remillat", [
        "<b>Hook PreToolUse</b> : intercepte Bash, Write, Edit",
        "<b>Adaptateur</b> : relie le scanner au scoring",
        f"Réponse à Claude Code : {pill('allow')} {pill('ask')} {pill('deny')}",
        "<b>Règle A</b> : malware ou nom halluciné → bloqué",
        "<b>Règle B</b> : risque faible, seul le hash manque → autorisé",
        "Journal et interface en temps réel",
    ]), unsafe_allow_html=True)

    g, d2 = st.columns(2, gap="medium")
    g.markdown('<div class="ag-carte"><div style="font-weight:600;margin-bottom:.4rem">Démo en direct</div>'
               '<ol style="margin:0 0 0 1rem;font-size:.9rem"><li>Ouvrir ce dossier dans VS Code</li>'
               '<li>Terminal : <span class="ag-mono">claude</span></li><li>Coller le prompt de '
               '<span class="ag-mono">PROMPT_DEMO.md</span></li><li>Suivre l\'onglet <b>Activité en direct</b></li>'
               '</ol></div>', unsafe_allow_html=True)
    d2.markdown('<div class="ag-carte"><div style="font-weight:600;margin-bottom:.4rem">Prochaine étape (V2, mai)</div>'
                '<ul style="margin:0 0 0 1rem;font-size:.9rem"><li>Vérification du hash et de la provenance</li>'
                '<li>Analyse du code des paquets (scripts postinstall)</li><li>Validation par rôle via l\'API de '
                'gouvernance (développeur, lead, RSSI)</li><li>Autres agents (Copilot, Cursor) et CI GitHub</li>'
                '</ul></div>', unsafe_allow_html=True)
