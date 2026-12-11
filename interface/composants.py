"""Composants visuels réutilisés : jauge, chaîne d'analyse, fiche d'un paquet."""
import math
from html import escape

import streamlit as st

from style import DECISIONS, FAMILLES, NIVEAUX, SEVERITE, barre, icone, pill

ZONES = [(0, 25, "#3E9C6B"), (25, 50, "#E0A33B"), (50, 75, "#E0703B"), (75, 100, "#C8412F")]


def _point(v: float, r: float) -> tuple[float, float]:
    a = math.pi * (1 - v / 100)
    return 110 + r * math.cos(a), 110 - r * math.sin(a)


def jauge(score: float | None, niveau: str | None) -> str:
    """Demi-cercle 0-100 en 4 zones, avec une aiguille."""
    arcs = []
    for debut, fin, c in ZONES:
        (x1, y1), (x2, y2) = _point(debut, 88), _point(fin, 88)
        arcs.append(f'<path d="M{x1:.1f} {y1:.1f} A88 88 0 0 1 {x2:.1f} {y2:.1f}" stroke="{c}" '
                    f'stroke-width="16" fill="none" opacity=".9"/>')
    aiguille = ""
    if score is not None:
        x, y = _point(score, 70)
        aiguille = (f'<line x1="110" y1="110" x2="{x:.1f}" y2="{y:.1f}" stroke="#1F1E1D" stroke-width="3" '
                    f'stroke-linecap="round"/><circle cx="110" cy="110" r="6" fill="#1F1E1D"/>')
    txt = "—" if score is None else f"{score:g}"
    return (f'<svg viewBox="0 0 220 150" width="100%" style="max-width:260px">{"".join(arcs)}{aiguille}'
            f'<text x="110" y="142" text-anchor="middle" font-size="26" font-weight="600" fill="#1F1E1D" '
            f'font-family="Inter,sans-serif">{txt}<tspan font-size="13" fill="#6B6A65"> / 100</tspan></text>'
            f'</svg><div class="ag-muted" style="text-align:center;margin-top:-4px">'
            f'risque {NIVEAUX.get(niveau, "inconnu")}</div>')


def chaine(etapes: list[tuple[str, str, str, str, str | None]]) -> str:
    """Chaîne horizontale : (icône, titre, auteur, résultat, couleur ou None si pas encore fait)."""
    blocs = []
    for i, (ico, titre, qui, resultat, c) in enumerate(etapes):
        actif = c is not None
        coul = c or "#B4B2A9"
        trait = ("" if i == len(etapes) - 1 else
                 f'<div style="position:absolute;top:26px;left:calc(50% + 30px);right:calc(-50% + 30px);'
                 f'height:2px;background:{"#C96442" if actif else "#E8E6DC"}"></div>')
        blocs.append(
            f'<div style="flex:1;position:relative;text-align:center">{trait}'
            f'<div style="width:52px;height:52px;margin:auto;border-radius:99px;display:flex;align-items:center;'
            f'justify-content:center;background:{"#fff" if actif else "#F5F4EE"};border:2px solid {coul};'
            f'color:{coul}">{icone(ico, 22)}</div>'
            f'<div style="font-weight:600;margin-top:.5rem">{titre}</div>'
            f'<div class="ag-muted" style="font-size:.78rem">{qui}</div>'
            f'<div style="margin-top:.35rem;font-size:.85rem;color:{coul};font-weight:500">{resultat}</div></div>')
    return f'<div class="ag-carte" style="display:flex;padding:1.3rem .5rem">{"".join(blocs)}</div>'


def familles(breakdown: dict | None) -> str:
    if not breakdown:
        return ""
    out = []
    for cle, nom in FAMILLES.items():
        b = breakdown.get(cle, {"points": 0, "max": 1})
        pct = 100 * b["points"] / b["max"] if b["max"] else 0
        out.append(f'<div class="ag-fam"><span>{nom}</span>{barre(pct, "#C96442")}'
                   f'<span class="ag-muted" style="text-align:right">{b["points"]:g} / {b["max"]:g}</span></div>')
    return "".join(out)


def alertes(liste: list[dict], total: int) -> str:
    if not liste:
        return '<div class="ag-muted" style="padding:.6rem 0">Aucune faille, aucun malware, nom normal.</div>'
    lignes = []
    for v in liste:
        c, fond = SEVERITE.get(v["severity"], SEVERITE["UNKNOWN"])
        cvss = f' · CVSS {v["cvss"]}' if v.get("cvss") else ""
        lignes.append(f'<tr><td style="width:88px"><span class="ag-pill" style="color:{c};background:{fond};'
                      f'font-size:.72rem">{v["severity"].title()}</span></td><td><b>{escape(v["type"])}</b> '
                      f'<span class="ag-muted">{escape(v["id"])}{cvss}</span><br>{escape((v["summary"] or "")[:120])}'
                      f'</td></tr>')
    reste = f'<div class="ag-muted">et {total - len(liste)} autre(s)</div>' if total > len(liste) else ""
    return f'<table class="ag-table">{"".join(lignes)}</table>{reste}'


def fiche_paquet(p: dict):
    """Fiche d'un paquet (format compact du journal) : scanner | scoring | décision."""
    c = DECISIONS[p["decision"]][0]
    age = f'{p["age_days"] // 365} ans' if p.get("age_days") else "—"
    existe = {True: "oui", False: "non"}.get(p.get("existe"), "inconnu")
    st.markdown(
        f'<div class="ag-carte" style="border-left:4px solid {c};display:flex;justify-content:space-between;'
        f'align-items:center"><div>{icone("box", 20, "#6B6A65")} <span style="font-size:1.25rem;font-weight:600">'
        f'{escape(p["package"])}</span> <span class="ag-muted">{p["ecosystem"]} · version {escape(str(p["version"]))}'
        f'</span></div>{pill(p["decision"])}</div>', unsafe_allow_html=True)
    g, d = st.columns([1.25, 1], gap="large")
    with g:
        st.markdown(f'<div class="ag-carte"><div style="font-weight:600;margin-bottom:.5rem">{icone("search")} '
                    f'Scanner <span class="ag-muted">· OSV.dev, PyPI, npm</span></div>'
                    f'<div style="display:flex;gap:2rem;margin-bottom:.6rem">'
                    f'<div class="ag-kpi"><div class="val" style="font-size:1.3rem">{existe}</div>'
                    f'<div class="lib">sur le registre</div></div>'
                    f'<div class="ag-kpi"><div class="val" style="font-size:1.3rem">{age}</div><div class="lib">âge</div></div>'
                    f'<div class="ag-kpi"><div class="val" style="font-size:1.3rem">{p["nb_alertes"]}</div>'
                    f'<div class="lib">alertes</div></div></div>{alertes(p["alertes"], p["nb_alertes"])}</div>',
                    unsafe_allow_html=True)
    with d:
        etage = p.get("etage", "gris")
        if etage != "gris":
            c, fond = ("#B42318", "#FDECEA") if etage == "rouge" else ("#1E7F4F", "#E7F4EC")
            titre = "Liste rouge : bloqué sans calcul" if etage == "rouge" else "Liste verte : autorisé sans calcul"
            items = "".join(f"<li>{escape(r)}</li>" for r in p.get("raisons_filtre") or [])
            st.markdown(f'<div class="ag-carte"><div style="font-weight:600">{icone("filter")} Filtres</div>'
                        f'<div style="margin:.7rem 0;padding:.7rem .9rem;border-radius:10px;background:{fond};color:{c};'
                        f'font-weight:600">{titre}</div><ul style="margin:0 0 0 1rem;font-size:.88rem">{items}</ul>'
                        f'<div class="ag-muted" style="font-size:.82rem;margin-top:.6rem">Le scoring détaillé ne sert '
                        f'qu\'aux cas douteux (zone grise) : plus rapide, et aucun cas grave ne peut passer.</div></div>',
                        unsafe_allow_html=True)
        else:
            raisons = "".join(f"<li>{escape(r)}</li>" for r in p.get("raisons") or [])
            st.markdown(f'<div class="ag-carte"><div style="font-weight:600">{icone("gauge")} Scoring '
                        f'<span class="ag-muted">· zone grise</span></div><div style="text-align:center">'
                        f'{jauge(p.get("score"), p.get("level"))}</div>{familles(p.get("breakdown"))}'
                        f'<ul style="margin:.6rem 0 0 1rem;font-size:.85rem">{raisons}</ul></div>',
                        unsafe_allow_html=True)
    regle = p.get("regle") or "décision du scoring appliquée telle quelle"
    st.markdown(f'<div class="ag-muted" style="margin:-.2rem 0 1.4rem">{icone("scale", 16)} Décision '
                f'— origine : {p["source"]} · '
                f'{escape(regle)}</div>', unsafe_allow_html=True)
