"""Onglet « Activité en direct » : les agents du PC, ou la démo en ligne."""
import time

import streamlit as st

import vue_agent
import vue_pc
from journal import JOURNAL
from pathlib import Path
from vue_commun import evenements, historique, rendu_decisions, rendu_kpis, secret

MODES = {"Mes agents (PC)": "pc", "Démo en ligne": "demo"}


@st.fragment(run_every="3s")
def surveiller(mode: str):
    """Recharge la page quand de nouvelles actions arrivent (journal local ou base en ligne)."""
    if mode == "pc" and secret("SUPABASE_URL"):
        if time.time() - st.session_state.setdefault("dernier_rechargement", time.time()) > 5:
            st.session_state["dernier_rechargement"] = time.time()
            st.rerun()
        return
    taille = JOURNAL.stat().st_size if JOURNAL.exists() else 0
    if st.session_state.setdefault("taille_journal", taille) != taille:
        st.session_state["taille_journal"] = taille
        st.rerun()


def afficher():
    g, d = st.columns([3, 2])
    g.markdown("### Activité en direct")
    mode = MODES[d.radio("Mode", list(MODES), horizontal=True, label_visibility="collapsed")]
    if mode == "pc":
        vue_pc.afficher()
    else:
        demo()
    surveiller(mode)


def demo():
    evts, _ = evenements("demo")
    ph_kpis = st.empty()
    ph_kpis.markdown(rendu_kpis(evts), unsafe_allow_html=True)
    gauche, droite = st.columns([1.4, 1], gap="large")
    with droite:
        st.markdown("#### Décisions AgentGuard")
        ph_dec = st.empty()
        ph_dec.markdown(rendu_decisions(evts), unsafe_allow_html=True)
    with gauche:
        st.markdown("#### Agent IA (démo)")
        choix = vue_agent.panneau_controle()
        st.markdown("##### Ce que fait l'agent")
        ph_fil = st.empty()
        st.markdown("##### Fichiers créés")
        ph_fichiers = st.empty()
        fil, dossier = st.session_state.get("derniere_demo", ([], None))
        ph_fil.markdown(vue_agent.rendu_fil(fil), unsafe_allow_html=True)
        vue_agent.rendu_fichiers(ph_fichiers, Path(dossier) if dossier else None)

    def rafraichir():
        nouveaux, _ = evenements("demo")
        ph_kpis.markdown(rendu_kpis(nouveaux), unsafe_allow_html=True)
        ph_dec.markdown(rendu_decisions(nouveaux), unsafe_allow_html=True)

    if choix:
        vue_agent.lancer(*choix, ph_fil, ph_fichiers, rafraichir)
        rafraichir()
    historique(evts, "demo")
