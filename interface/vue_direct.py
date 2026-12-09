"""Onglet « Activité en direct » : ce que fait l'agent Claude Code, actualisé toutes les 2 s."""
import json
from html import escape

import streamlit as st

from composants import fiche_paquet
from pipeline import RACINE
from style import DECISIONS, barre, couleur_score, pill

JOURNAL = RACINE / "agentguard_journal.jsonl"
LIBELLES = {"allow": "installations autorisées", "ask": "installations à valider", "deny": "installations bloquées"}


def lire_journal() -> list[dict]:
    if not JOURNAL.exists():
        return []
    out = []
    for brut in JOURNAL.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(brut))
        except json.JSONDecodeError:
            pass
    return out


def afficher():
    g, d = st.columns([5, 1])
    g.markdown("### Activité de l'agent en direct")
    if d.button("Vider le journal", use_container_width=True):
        JOURNAL.write_text("", encoding="utf-8")
    direct()


def kpi(valeur, libelle: str, couleur: str = "#1F1E1D") -> str:
    return (f'<div class="ag-carte ag-kpi" style="margin:0"><div class="val" style="color:{couleur}">{valeur}</div>'
            f'<div class="lib">{libelle}</div></div>')


@st.fragment(run_every="2s")
def direct():
    evts = lire_journal()
    installs = [e for e in evts if e.get("type") == "installation"]
    analyses = [e["analyse"] for e in installs if e.get("analyse")]
    nb = {k: sum(a["decision"] == k for a in analyses) for k in DECISIONS}

    cols = st.columns(5)
    cols[0].markdown(kpi(len(evts), "actions de l'agent"), unsafe_allow_html=True)
    cols[1].markdown(kpi(sum(len(a["paquets"]) for a in analyses), "paquets analysés"), unsafe_allow_html=True)
    for col, k in zip(cols[2:], DECISIONS):
        col.markdown(kpi(nb[k], LIBELLES[k], DECISIONS[k][0]), unsafe_allow_html=True)

    total = max(len(analyses), 1)
    segments = "".join(f'<div style="width:{100 * nb[k] / total}%;background:{DECISIONS[k][0]}"></div>'
                       for k in DECISIONS)
    st.markdown(f'<div style="display:flex;height:10px;border-radius:99px;overflow:hidden;background:#F0EEE6;'
                f'margin:1rem 0 1.4rem">{segments}</div>', unsafe_allow_html=True)

    if not installs:
        st.markdown('<div class="ag-carte ag-muted" style="text-align:center;padding:2.4rem">En attente de l\'agent. '
                    'Ouvrez ce dossier dans VS Code, lancez <span class="ag-mono">claude</span> et collez le prompt '
                    'de <span class="ag-mono">PROMPT_DEMO.md</span>.</div>', unsafe_allow_html=True)
        return

    lignes = ['<div class="ag-row tete"><span>Heure</span><span>Commande</span><span>Paquets</span>'
              '<span>Risque max</span><span>Décision</span></div>']
    for e in reversed(installs[-25:]):
        a = e.get("analyse")
        paquets = a["paquets"] if a else []
        tags = "".join(f'<span class="ag-tag" style="border-color:{DECISIONS[p["decision"]][0]}66">'
                       f'{escape(p["package"])}</span>' for p in paquets) or \
            '<span class="ag-muted">analyse indisponible</span>'
        scores = [p["score"] for p in paquets if p["score"] is not None]
        smax = max(scores) if scores else None
        risque = (f'<div style="display:flex;align-items:center;gap:8px">{barre(smax or 0, couleur_score(smax))}'
                  f'<span class="ag-muted" style="min-width:34px">{"—" if smax is None else f"{smax:g}"}</span></div>')
        statut = pill(a["decision"]) if a else '<span class="ag-muted">observé</span>'
        lignes.append(f'<div class="ag-row"><span class="ag-muted">{e["heure"]}</span>'
                      f'<span class="ag-mono">{escape(e["commande"][:70])}</span><span>{tags}</span>'
                      f'<span>{risque}</span><span>{statut}</span></div>')
    st.markdown(f'<div class="ag-carte" style="padding:.9rem 0 .3rem">{"".join(lignes)}</div>',
                unsafe_allow_html=True)

    # Détail d'une installation choisie (la plus récente par défaut)
    choix = {f'{e["heure"]} · {e["commande"][:60]}': e for e in reversed(installs) if e.get("analyse")}
    if choix:
        st.markdown("#### Détail d'une installation")
        cle = st.selectbox("Installation", list(choix), label_visibility="collapsed")
        a = choix[cle]["analyse"]
        st.markdown(f'<div class="ag-muted" style="margin-bottom:.6rem">Message renvoyé à Claude Code : '
                    f'<span class="ag-mono">{escape(a["raison"])}</span></div>', unsafe_allow_html=True)
        for p in a["paquets"]:
            fiche_paquet(p)
