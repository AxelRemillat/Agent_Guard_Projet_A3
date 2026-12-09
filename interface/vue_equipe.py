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


V2 = [  # icône, couleur, fond, titre, explication simple
    ("users", "#2563EB", "#EAF1FE", "Tous les agents IA", "Claude Code aujourd'hui, puis Cursor, Copilot, OpenAI… avec un petit connecteur par outil."),
    ("code", "#7C3AED", "#F1EBFE", "Lire le code des paquets", "Repérer le code caché ou dangereux avant l'installation, pas seulement les failles connues."),
    ("check", "#1E7F4F", "#E7F4EC", "Paquet non modifié", "Vérifier l'empreinte et la signature du paquet : personne ne l'a trafiqué en route."),
    ("valide", "#A15C07", "#FCF1DE", "La bonne personne valide", "Les cas douteux partent au bon responsable : développeur, chef de projet ou RSSI."),
    ("layers", "#0F766E", "#E6F4F2", "Plus de langages", "En plus de Python et JavaScript : Java, Rust, Go…"),
    ("branch", "#BE185D", "#FCE7F3", "Contrôle sur GitHub", "Le même contrôle automatique à chaque modification du projet, pas seulement en local."),
]


def feuille_de_route() -> str:
    tuiles = "".join(
        f'<div class="ag-carte" style="margin:0;display:flex;gap:.9rem;align-items:flex-start">'
        f'<div style="flex:none;width:44px;height:44px;border-radius:12px;background:{fond};color:{c};display:flex;'
        f'align-items:center;justify-content:center">{icone(ico, 22)}</div><div><div style="font-weight:600;'
        f'color:{c}">{titre}</div><div class="ag-muted" style="font-size:.86rem;margin-top:.2rem">{txt}</div></div></div>'
        for ico, c, fond, titre, txt in V2)
    return f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:1rem">{tuiles}</div>'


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

    st.markdown("### Prochaine étape : V2 (mai)")
    st.markdown(feuille_de_route(), unsafe_allow_html=True)
