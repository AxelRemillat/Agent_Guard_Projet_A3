"""Onglet « Analyser une commande » : la chaîne complète, étape par étape."""
from html import escape

import streamlit as st

from composants import chaine, fiche_paquet
from pipeline import analyser_commande, resume_journal
from style import DECISIONS, pill

EXEMPLES = {
    "Paquet sain": "pip install flask",
    "Failles connues": "pip install jinja2==2.10",
    "Nom halluciné": "pip install reqeusts",
    "Malware npm": "npm install axios@1.14.1",
    "Malware PyPI": "pip install ctx",
}
VIDE = [("terminal", "Agent IA", "Claude Code", "commande", None),
        ("plug", "Hook", "PreToolUse", "interception", None),
        ("search", "Scanner", "OSV · registres", "contrôles", None),
        ("filter", "Filtres", "rouge · vert · gris", "tri rapide", None),
        ("gauge", "Scoring", "zone grise", "note / 100", None),
        ("scale", "Décision", "allow · ask · deny", "verdict", None)]


def afficher():
    st.markdown("### Analyser une commande")
    st.markdown('<div class="ag-muted" style="margin:-.6rem 0 .8rem">Tapez ce qu\'un agent IA voudrait lancer, '
                'ou choisissez un exemple.</div>', unsafe_allow_html=True)
    for col, (nom, cmd) in zip(st.columns(len(EXEMPLES)), EXEMPLES.items()):
        if col.button(nom, use_container_width=True):
            st.session_state["cmd"] = cmd
    cmd = st.text_input("Commande", key="cmd", placeholder="pip install reqeusts", label_visibility="collapsed")
    if not cmd:
        st.markdown(chaine(VIDE), unsafe_allow_html=True)
        return

    with st.spinner("Analyse en cours…"):
        a = analyser_commande(cmd)
    if not a["is_install"]:
        st.markdown(chaine(VIDE[:2] + [("search", "Scanner", "OSV · registres", "rien à analyser", None)] + VIDE[3:]),
                    unsafe_allow_html=True)
        st.info("Ce n'est pas une installation de paquet : AgentGuard laisse passer sans analyse.")
        return

    r = resume_journal(a)
    paquets, couleur = r["paquets"], DECISIONS[r["decision"]][0]
    scores = [p["score"] for p in paquets if p["score"] is not None]
    nb_alertes = sum(p["nb_alertes"] for p in paquets)
    etages = ", ".join(f'{sum(p.get("etage") == e for p in paquets)} {e}' for e in ("rouge", "vert", "gris")
                       if any(p.get("etage") == e for p in paquets))
    st.markdown(chaine([
        ("terminal", "Agent IA", "Claude Code", escape(cmd[:28]), "#C96442"),
        ("plug", "Hook", "PreToolUse", f"{len(paquets)} paquet(s) détecté(s)", "#C96442"),
        ("search", "Scanner", "OSV · registres", f"{nb_alertes} alerte(s)", "#C96442"),
        ("filter", "Filtres", "rouge · vert · gris", etages, "#C96442"),
        ("gauge", "Scoring", "zone grise", f"max {max(scores):g} / 100" if scores else "non nécessaire",
         "#C96442" if scores else None),
        ("scale", "Décision", "allow · ask · deny", DECISIONS[r["decision"]][2], couleur),
    ]), unsafe_allow_html=True)

    _, fond, _ = DECISIONS[r["decision"]]
    st.markdown(
        f'<div class="ag-carte" style="background:{fond};border-color:{couleur}33">'
        f'<div style="display:flex;justify-content:space-between;align-items:center">'
        f'<span class="ag-serif" style="font-size:1.4rem">Verdict renvoyé à Claude Code</span>'
        f'{pill(r["decision"], grand=True)}</div>'
        f'<div class="ag-mono" style="margin-top:.6rem;color:#3D3C38">{escape(r["raison"])}</div>'
        f'<div class="ag-muted" style="margin-top:.4rem">Analyse en {r["temps_ms"]} ms</div></div>',
        unsafe_allow_html=True)

    st.markdown("#### Détail par paquet")
    for p in paquets:
        fiche_paquet(p)

    with st.expander("Voir les données échangées (JSON)"):
        st.markdown("**Réponse du hook à Claude Code**")
        st.json({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": a["decision"],
                                        "permissionDecisionReason": a["raison"]}})
        for p in a["paquets"]:
            st.markdown(f"**{p['scan']['package']}** : sortie du scanner, entrée et sortie du scoring")
            st.json(p["scan"], expanded=False)
            st.json(p["entree_scoring"], expanded=False)
            st.json(p["scoring"] or {}, expanded=False)
