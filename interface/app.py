"""
AgentGuard — tableau de bord (une seule page)
Lancer depuis le dossier du projet :  python -m streamlit run interface/app.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
st.set_page_config(page_title="AgentGuard", page_icon="🛡️", layout="wide", initial_sidebar_state="collapsed")

import donnees  # noqa: E402
import ecran_agents  # noqa: E402
import ecran_alertes  # noqa: E402
from style import CSS, icone  # noqa: E402
from vue_commun import secret  # noqa: E402

st.markdown(CSS, unsafe_allow_html=True)

# ---------- en-tête ----------
g, d = st.columns([5, 1])
g.markdown(f'<div class="ag-logo"><div class="carre">{icone("shield", 22, "#fff")}</div><div>'
           f'<div class="nom">AgentGuard</div><div class="ag-muted">Le garde du corps de tes agents Claude Code'
           f'</div></div></div>', unsafe_allow_html=True)
with d.popover("⚙️ Réglages", use_container_width=True):
    st.text_input("Code de ton PC", key="code", value=secret("AGENTGUARD_CODE") or "",
                  help="Affiché à l'installation d'AgentGuard sur ton PC (python installer.py).")
    st.caption("Installer sur un autre PC : `git clone https://github.com/AxelRemillat/Agent_Guard_Projet_A3` "
               "puis `python installer.py`.")
code = (st.session_state.get("code") or secret("AGENTGUARD_CODE") or "").strip() or None


def bandeau(agents: list[dict], alertes: list[dict], signe: float):
    bloques = [p for p in alertes if p["decision"] == "deny" and donnees.age(p.get("ts")) < 86400]
    au_travail = sum(a["etat"] in ("travaille", "attend") for a in agents)
    attente = [a for a in agents if a["etat"] == "attend"]
    if attente:
        n = len(attente)
        titre, c = ("1 agent attend" if n == 1 else f"{n} agents attendent") + " ta réponse dans VS Code", "#C77700"
    elif bloques:
        n = len(bloques)
        titre, c = ("1 installation dangereuse bloquée" if n == 1 else f"{n} installations dangereuses bloquées") \
            + " aujourd'hui", "#B42318"
    else:
        titre, c = "Tout va bien", "#1E7F4F"
    pc = ('<span style="color:#1E7F4F">● PC connecté</span>' if signe < 120 else
          '<span style="color:#B42318">● PC hors ligne</span> (le compagnon AgentGuard ne tourne pas)')
    st.markdown(f'<div class="ag-bandeau" style="border-color:{c}"><div class="titre" style="color:{c}">{titre}</div>'
                f'<div class="ag-muted">{pc} · {au_travail} agent(s) au travail · AgentGuard vérifie chaque paquet '
                f'qu\'ils installent et bloque les dangereux avant qu\'ils arrivent sur ton PC.</div></div>',
                unsafe_allow_html=True)


@st.fragment(run_every="5s")
def en_direct():
    agents, evts, en_ligne, signe = donnees.charger(code)
    alertes = donnees.alertes(evts)
    bandeau(agents, alertes, signe)
    ecran_agents.afficher(agents, code, en_ligne)
    st.markdown("")
    ecran_alertes.afficher_alertes(alertes)


en_direct()
st.markdown("")
ecran_alertes.afficher_verification()
st.markdown('<div class="ag-muted" style="text-align:center;margin-top:3rem">AgentGuard · PFE ESME groupe 4 — '
            'Donia Gheyouche · Magaret Ngwanya · Axel Remillat</div>', unsafe_allow_html=True)
