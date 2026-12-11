"""Blocs communs du tableau de bord : sources d'événements, compteurs, décisions, historique."""
from html import escape

import streamlit as st

from composants import fiche_paquet
from journal import lire_en_ligne, lire_local
from style import DECISIONS, barre, couleur_score, pill

LIBELLES = {"allow": "autorisées", "ask": "à valider", "deny": "bloquées"}


def secret(nom: str):
    try:
        return st.secrets.get(nom)
    except Exception:
        return None


def evenements(mode: str, code: str | None = None) -> tuple[list[dict], str]:
    """Renvoie (événements, description de la source)."""
    if mode == "demo":
        return [e for e in lire_local() if e.get("origine") == "agent web"], "démo en ligne"
    url, cle = secret("SUPABASE_URL"), secret("SUPABASE_CLE")
    if url and cle and code:
        try:
            return lire_en_ligne(url, cle, code), f"appareil {code} (en ligne)"
        except Exception as err:
            st.warning(f"Base en ligne injoignable : {err}")
            return [], f"appareil {code}"
    return [e for e in lire_local() if e.get("origine") != "agent web"], "ce PC (journal local)"


def installations(evts: list[dict]) -> list[dict]:
    return [e for e in evts if e.get("type") == "installation"]


def kpi(valeur, libelle: str, couleur: str = "#1F1E1D") -> str:
    return (f'<div class="ag-carte ag-kpi" style="margin:0;flex:1"><div class="val" style="color:{couleur}">'
            f'{valeur}</div><div class="lib">{libelle}</div></div>')


def rendu_kpis(evts: list[dict], premier: tuple | None = None) -> str:
    analyses = [e["analyse"] for e in installations(evts) if e.get("analyse")]
    nb = {k: sum(a["decision"] == k for a in analyses) for k in DECISIONS}
    total = max(len(analyses), 1)
    debut = kpi(*premier) if premier else kpi(len(analyses), "installations analysées")
    cartes = debut + kpi(sum(len(a["paquets"]) for a in analyses), "paquets contrôlés")
    cartes += "".join(kpi(nb[k], LIBELLES[k], DECISIONS[k][0]) for k in DECISIONS)
    seg = "".join(f'<div style="width:{100 * nb[k] / total}%;background:{DECISIONS[k][0]}"></div>' for k in DECISIONS)
    return (f'<div style="display:flex;gap:12px">{cartes}</div><div style="display:flex;height:8px;'
            f'border-radius:99px;overflow:hidden;background:#F0EEE6;margin:.9rem 0 1.2rem">{seg}</div>')


def rendu_decisions(evts: list[dict], n: int = 8) -> str:
    cartes = []
    for e in reversed(installations(evts)[-n:]):
        a = e.get("analyse")
        if not a:
            continue
        c = DECISIONS[a["decision"]][0]
        tags = "".join(f'<span class="ag-tag">{escape(p["package"])} · {p.get("etage", "")}</span>' for p in a["paquets"])
        cartes.append(f'<div class="ag-carte" style="border-left:4px solid {c};padding:.7rem .9rem">'
                      f'<div style="display:flex;justify-content:space-between;align-items:center">'
                      f'<span class="ag-muted">{e.get("heure", "")} · {escape(e.get("projet") or "")}</span>'
                      f'{pill(a["decision"])}</div><div class="ag-mono" style="margin:.35rem 0">'
                      f'{escape(e["commande"][:60])}</div>{tags}<div class="ag-muted" style="font-size:.8rem;'
                      f'margin-top:.3rem">{escape(a["raison"].removeprefix("AgentGuard : ")[:200])}</div></div>')
    return "".join(cartes) or '<div class="ag-carte ag-muted">Aucune décision pour l\'instant.</div>'


def historique(evts: list[dict], cle: str):
    installs = installations(evts)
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
        scores = [p["score"] for p in paquets if p.get("score") is not None]
        smax = max(scores) if scores else None
        risque = (f'<div style="display:flex;align-items:center;gap:8px">{barre(smax or 0, couleur_score(smax))}'
                  f'<span class="ag-muted" style="min-width:34px">{"—" if smax is None else f"{smax:g}"}</span></div>')
        statut = pill(a["decision"]) if a else '<span class="ag-muted">observé</span>'
        lignes.append(f'<div class="ag-row"><span class="ag-muted">{e.get("heure", "")}</span>'
                      f'<span class="ag-mono">{escape(e["commande"][:70])}</span><span>{tags}</span>'
                      f'<span>{risque}</span><span>{statut}</span></div>')
    st.markdown(f'<div class="ag-carte" style="padding:.9rem 0 .3rem">{"".join(lignes)}</div>',
                unsafe_allow_html=True)
    choix = {f'{e.get("heure", "")} · {e["commande"][:60]}': e for e in reversed(installs) if e.get("analyse")}
    if choix:
        sel = st.selectbox("Détail d'une installation", list(choix), key=f"detail_{cle}")
        for p in choix[sel]["analyse"]["paquets"]:
            fiche_paquet(p)
