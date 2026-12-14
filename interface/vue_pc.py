"""Mode « Mes agents » : les sessions Claude Code du PC (vue type VS Code, voir vue_sessions)."""
from html import escape

import streamlit as st

import vue_sessions
from vue_commun import evenements, historique, secret


def connexion():
    st.markdown(
        '<div class="ag-carte"><div style="font-weight:600;margin-bottom:.5rem">Protéger les agents de votre PC</div>'
        '<ol style="margin:0 0 0 1.1rem;font-size:.92rem;line-height:1.8">'
        '<li>Récupérer AgentGuard : <span class="ag-mono">git clone https://github.com/AxelRemillat/Agent_Guard_Projet_A3</span></li>'
        '<li>L\'installer une fois : <span class="ag-mono">python installer.py</span> (affiche le code de l\'appareil)</li>'
        '<li>Travailler normalement : chaque agent Claude Code ouvert dans VS Code est protégé et apparaît ici</li>'
        '</ol></div>', unsafe_allow_html=True)


def afficher():
    code = None
    if secret("SUPABASE_URL"):
        code = st.text_input("Code de l'appareil", value=secret("AGENTGUARD_CODE") or "", placeholder="AG-1A2B3C4D")
    evts, source = evenements("pc", code or None)
    st.markdown(f'<div class="ag-muted" style="margin:-.3rem 0 .8rem">Source : {escape(source)}</div>',
                unsafe_allow_html=True)
    if not evts and not code:
        connexion()
        return
    vue_sessions.afficher(evts, code or None)
    historique(evts, "pc")
