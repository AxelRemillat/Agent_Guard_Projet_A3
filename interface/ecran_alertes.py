"""Blocs « Ce qu'AgentGuard a arrêté » et « Vérifier un paquet »."""
from html import escape

import streamlit as st

from composants import fiche_paquet
from donnees import age, depuis, explication

TITRES = {"deny": ("⛔", "Bloqué", "#B42318", "#FDECEA"), "ask": ("⚠️", "À vérifier", "#A15C07", "#FCF1DE"),
          "allow": ("✅", "Sans danger", "#1E7F4F", "#E7F4EC")}


def carte(p: dict, quand: str = "") -> str:
    icone, mot, c, fond = TITRES[p["decision"]]
    version = f' <span class="ag-muted">version {escape(str(p.get("version")))}</span>' if p.get("version") not in (None, "", "inconnue", "None") else ""
    return (f'<div class="ag-alerte" style="border-color:{c}33;background:{fond}">'
            f'<div class="haut"><span>{icone} <b>{escape(p["package"])}</b>{version}</span>'
            f'<span style="color:{c};font-weight:600">{mot}{" · " + quand if quand else ""}</span></div>'
            f'<div class="texte">{escape(explication(p))}</div></div>')


def afficher_alertes(liste: list[dict]):
    st.markdown("### Ce qu'AgentGuard a arrêté")
    if not liste:
        st.markdown('<div class="ag-vide">Rien de dangereux pour l\'instant. AgentGuard vérifie chaque paquet que '
                    'tes agents essaient d\'installer.</div>', unsafe_allow_html=True)
        return
    for p in liste[:6]:
        st.markdown(carte(p, depuis(age(p.get("ts")))), unsafe_allow_html=True)
        with st.expander("Détails techniques"):
            st.caption(f"Commande lancée par l'agent : {p.get('commande', '')}")
            fiche_paquet(p)


def afficher_verification():
    st.markdown("### Vérifier un paquet")
    st.markdown('<div class="ag-muted" style="margin:-.5rem 0 .6rem">Avant d\'installer quelque chose toi-même, '
                'tape la commande ou juste le nom du paquet.</div>', unsafe_allow_html=True)
    with st.form("verif", border=False):
        g, d = st.columns([4, 1])
        saisie = g.text_input("Paquet", placeholder="ex. requests, npm install axios, pip install flask",
                              label_visibility="collapsed")
        ok = d.form_submit_button("Vérifier", type="primary", use_container_width=True)
    if not (ok and saisie.strip()):
        return
    commande = saisie.strip()
    if not commande.split()[0] in ("pip", "pip3", "npm", "yarn", "pnpm", "uv", "poetry", "python", "python3"):
        commande = f"pip install {commande}"
    with st.spinner("Vérification…"):
        from pipeline import analyser_commande, resume_journal  # chargé seulement ici (lent)
        a = analyser_commande(commande)
    if not a["is_install"]:
        st.info("Ce n'est pas une installation de paquet : rien à vérifier.")
        return
    for p in resume_journal(a)["paquets"]:
        st.markdown(carte(p), unsafe_allow_html=True)
        with st.expander("Détails techniques"):
            fiche_paquet(p)
