"""Onglet « Activité en direct » : tableau de bord unique (agent, fichiers, décisions, historique)."""
import json
from html import escape
from pathlib import Path

import streamlit as st

import vue_agent
from composants import fiche_paquet
from pipeline import RACINE
from style import DECISIONS, barre, couleur_score, pill

JOURNAL = RACINE / "agentguard_journal.jsonl"
LIBELLES = {"allow": "autorisées", "ask": "à valider", "deny": "bloquées"}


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


def installations() -> list[dict]:
    return [e for e in lire_journal() if e.get("type") == "installation"]


def kpi(valeur, libelle: str, couleur: str = "#1F1E1D") -> str:
    return (f'<div class="ag-carte ag-kpi" style="margin:0;flex:1"><div class="val" style="color:{couleur}">'
            f'{valeur}</div><div class="lib">{libelle}</div></div>')


def rendu_kpis() -> str:
    analyses = [e["analyse"] for e in installations() if e.get("analyse")]
    nb = {k: sum(a["decision"] == k for a in analyses) for k in DECISIONS}
    total = max(len(analyses), 1)
    cartes = kpi(len(analyses), "installations analysées") + kpi(sum(len(a["paquets"]) for a in analyses),
                                                                  "paquets contrôlés")
    cartes += "".join(kpi(nb[k], LIBELLES[k], DECISIONS[k][0]) for k in DECISIONS)
    seg = "".join(f'<div style="width:{100 * nb[k] / total}%;background:{DECISIONS[k][0]}"></div>' for k in DECISIONS)
    return (f'<div style="display:flex;gap:12px">{cartes}</div><div style="display:flex;height:8px;'
            f'border-radius:99px;overflow:hidden;background:#F0EEE6;margin:.9rem 0 1.2rem">{seg}</div>')


def rendu_decisions() -> str:
    cartes = []
    for e in reversed(installations()[-8:]):
        a = e.get("analyse")
        if not a:
            continue
        c = DECISIONS[a["decision"]][0]
        tags = "".join(f'<span class="ag-tag">{escape(p["package"])} · '
                       f'{"—" if p["score"] is None else f"{p["score"]:g}"}</span>' for p in a["paquets"])
        origine = "agent web" if e.get("origine") else "Claude Code (PC)"
        cartes.append(f'<div class="ag-carte" style="border-left:4px solid {c};padding:.7rem .9rem">'
                      f'<div style="display:flex;justify-content:space-between;align-items:center">'
                      f'<span class="ag-muted">{e["heure"]} · {origine}</span>{pill(a["decision"])}</div>'
                      f'<div class="ag-mono" style="margin:.35rem 0">{escape(e["commande"][:60])}</div>{tags}'
                      f'<div class="ag-muted" style="font-size:.8rem;margin-top:.3rem">'
                      f'{escape(a["raison"].removeprefix("AgentGuard : ")[:180])}</div></div>')
    return "".join(cartes) or '<div class="ag-carte ag-muted">Aucune décision pour l\'instant.</div>'


@st.fragment(run_every="3s")
def surveiller():
    """Hors démo web : recharge la page quand le hook du PC écrit dans le journal."""
    taille = JOURNAL.stat().st_size if JOURNAL.exists() else 0
    if st.session_state.setdefault("taille_journal", taille) != taille:
        st.session_state["taille_journal"] = taille
        st.rerun()


def afficher():
    g, d = st.columns([5, 1])
    g.markdown("### Activité en direct")
    if d.button("Vider le journal", use_container_width=True):
        JOURNAL.write_text("", encoding="utf-8")
    ph_kpis = st.empty()
    ph_kpis.markdown(rendu_kpis(), unsafe_allow_html=True)

    gauche, droite = st.columns([1.4, 1], gap="large")
    with droite:
        st.markdown("#### Décisions AgentGuard")
        ph_dec = st.empty()
        ph_dec.markdown(rendu_decisions(), unsafe_allow_html=True)
    with gauche:
        st.markdown("#### Agent Claude")
        choix = vue_agent.panneau_controle()
        st.markdown("##### Ce que fait l'agent")
        ph_fil = st.empty()
        st.markdown("##### Fichiers créés")
        ph_fichiers = st.empty()
        evts, dossier = st.session_state.get("derniere_demo", ([], None))
        ph_fil.markdown(vue_agent.rendu_fil(evts), unsafe_allow_html=True)
        vue_agent.rendu_fichiers(ph_fichiers, Path(dossier) if dossier else None)

    def rafraichir():
        ph_kpis.markdown(rendu_kpis(), unsafe_allow_html=True)
        ph_dec.markdown(rendu_decisions(), unsafe_allow_html=True)

    if choix:
        vue_agent.lancer(*choix, ph_fil, ph_fichiers, rafraichir)
        rafraichir()

    historique()
    surveiller()


def historique():
    installs = installations()
    if not installs:
        return
    st.markdown("#### Historique")
    lignes = ['<div class="ag-row tete"><span>Heure</span><span>Commande</span><span>Paquets</span>'
              '<span>Risque max</span><span>Décision</span></div>']
    for e in reversed(installs[-25:]):
        a = e.get("analyse")
        paquets = a["paquets"] if a else []
        tags = "".join(f'<span class="ag-tag">{escape(p["package"])}</span>' for p in paquets) or \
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
    choix = {f'{e["heure"]} · {e["commande"][:60]}': e for e in reversed(installs) if e.get("analyse")}
    if choix:
        cle = st.selectbox("Détail d'une installation", list(choix))
        for p in choix[cle]["analyse"]["paquets"]:
            fiche_paquet(p)
