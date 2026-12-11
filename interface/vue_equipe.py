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
        ("plug", "Hook", "PreToolUse", "intercepte avant exécution", ACCENT),
        ("search", "Scanner", "OSV · registres", "failles, malware, nom", ACCENT),
        ("filter", "Filtres", "rouge · vert · gris", "tri en quelques ms", ACCENT),
        ("gauge", "Scoring", "zone grise", "CVSS × EPSS / 100", ACCENT),
        ("scale", "Décision", "allow · ask · deny", "renvoyée à l'agent", ACCENT),
    ]), unsafe_allow_html=True)

    fam = POIDS["families"]
    m, d, a = st.columns(3, gap="medium")
    m.markdown(carte("search", "Scanner de dépendances", "Magaret Ngwanya", [
        "Lit la commande : pip, npm, yarn, pnpm, uv, poetry",
        "<b>OSV.dev</b> : CVE et malwares connus",
        "<b>Registres</b> PyPI et npm : existence, âge, versions",
        "<b>Typosquatting</b> sur 5 000 paquets populaires",
        "Dependency confusion, imports non déclarés",
        "Trivy et Syft (SBOM) quand ils sont installés",
    ]), unsafe_allow_html=True)
    d.markdown(carte("filter", "Filtres et scoring", "Donia Gheyouche · V2 Axel Remillat", [
        "<b style='color:#B42318'>Liste rouge</b> : malware, nom halluciné, faille du catalogue KEV → bloqué",
        "<b style='color:#1E7F4F'>Liste verte</b> : paquet très utilisé, ancien, sans faille → autorisé",
        "<b>Zone grise</b> seulement : note sur 100 en 5 familles",
        f"Vulnérabilités ({fam['vulnerabilities']} pts) = gravité <b>CVSS</b> + probabilité <b>EPSS</b>",
        "Jamais autorisé seul : faille connue, paquet de moins de 30 jours, analyse incomplète",
    ]), unsafe_allow_html=True)
    a.markdown(carte("scale", "Hook, décision, interface", "Axel Remillat", [
        "<b>Une installation</b> : protège tous les agents Claude Code du PC",
        "<b>Hook PreToolUse</b> : intercepte Bash, Write, Edit",
        f"Réponse à l'agent : {pill('allow')} {pill('ask')} {pill('deny')}",
        "Une <b>carte par agent</b> : projet, actions, fichiers, blocages",
        "Ne bloque jamais l'agent par erreur en cas de panne",
    ]), unsafe_allow_html=True)

    st.markdown("### Prochaine étape : V2 (mai)")
    st.markdown(feuille_de_route(), unsafe_allow_html=True)
