"""
AgentGuard — interface de démonstration (partie Axel)
Lancer depuis le dossier du projet :  python -m streamlit run interface/app.py
"""
import shutil
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
st.set_page_config(page_title="AgentGuard", layout="wide", initial_sidebar_state="collapsed")

from pipeline import RACINE  # noqa: E402  (charge le scanner de Magaret et le scoring de Donia)
from style import CSS, icone  # noqa: E402
import vue_direct  # noqa: E402
import vue_equipe  # noqa: E402
import vue_test  # noqa: E402

st.markdown(CSS, unsafe_allow_html=True)


def etat(ok: bool, texte: str) -> str:
    c = "#1E7F4F" if ok else "#A15C07"
    return f'<span class="ag-etat"><span class="ag-point" style="background:{c}"></span>{texte}</span>'


hook = (RACINE / ".claude" / "hooks" / "agentguard_hook.py").exists()
trivy = shutil.which("trivy") is not None
st.markdown(
    f'<div class="ag-top"><div class="ag-logo"><div class="carre">{icone("shield", 22, "#fff")}</div><div>'
    f'<div class="nom">AgentGuard</div><div class="ag-muted">Contrôle des dépendances installées par les '
    f'agents IA · PFE ESME groupe 4 · V1</div></div></div><div>'
    f'{etat(hook, "Hook Claude Code actif" if hook else "Hook absent")}'
    f'{etat(True, "Scanner chargé")}{etat(True, "Scoring chargé")}'
    f'{etat(trivy, "Trivy" if trivy else "Source : OSV.dev")}</div></div>',
    unsafe_allow_html=True)

t1, t2, t3 = st.tabs(["Activité en direct", "Analyser une commande", "Architecture"])
with t1:
    vue_direct.afficher()
with t2:
    vue_test.afficher()
with t3:
    vue_equipe.afficher()

st.markdown('<div class="ag-muted" style="text-align:center;margin-top:2rem">Donia Gheyouche · Magaret Ngwanya · '
            'Axel Remillat — encadrant : Antony Alves</div>', unsafe_allow_html=True)
