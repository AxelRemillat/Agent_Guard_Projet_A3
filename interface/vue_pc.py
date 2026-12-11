"""Mode « Mes agents » : les vrais agents Claude Code du PC, une carte par agent."""
from datetime import datetime, timezone
from html import escape
from urllib.parse import quote

import streamlit as st

from style import icone, pill
from vue_commun import evenements, historique, installations, rendu_decisions, rendu_kpis, secret

ACTIF_SECONDES = 300


def agents(evts: list[dict]) -> list[dict]:
    """Regroupe les actions par session Claude Code (= un agent)."""
    par_session: dict[str, dict] = {}
    for e in evts:
        s = e.get("session") or e.get("projet") or "inconnu"
        a = par_session.setdefault(s, {"session": s, "projet": e.get("projet") or "?", "cwd": e.get("cwd", ""),
                                       "evts": [], "fichiers": set()})
        a["evts"].append(e)
        if e.get("type") == "fichier":
            a["fichiers"].add(e.get("fichier"))
    liste = sorted(par_session.values(), key=lambda a: a["evts"][0].get("ts", ""))
    for i, a in enumerate(liste, 1):
        a["nom"] = f"Agent {i}"
        dernier = a["evts"][-1]
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(dernier["ts"])).total_seconds()
        except (KeyError, ValueError):
            age = 1e9
        a["actif"] = age < ACTIF_SECONDES
        a["bloques"] = sum(1 for e in installations(a["evts"]) if (e.get("analyse") or {}).get("decision") == "deny")
    return liste


def carte_agent(a: dict) -> str:
    point = "#1E7F4F" if a["actif"] else "#B4B2A9"
    dernier = a["evts"][-1]
    action = dernier.get("commande") or f'{dernier.get("action", "")} {dernier.get("fichier", "")}'
    lien = f'vscode://file/{quote(a["cwd"])}' if a["cwd"] else "#"
    alerte = f'<span style="color:#B42318;font-weight:600">{a["bloques"]} bloquée(s)</span>' if a["bloques"] else ""
    return (f'<div class="ag-carte" style="margin:0;height:100%"><div style="display:flex;justify-content:space-between">'
            f'<div style="font-weight:600">{icone("terminal", 18, "#C96442")} {a["nom"]}</div>'
            f'<span class="ag-muted"><span class="ag-point" style="background:{point}"></span> '
            f'{"actif" if a["actif"] else "inactif"}</span></div>'
            f'<div class="ag-mono" style="margin:.3rem 0">{escape(a["projet"])}</div>'
            f'<div class="ag-muted" style="font-size:.82rem">{len(a["evts"])} actions · {len(a["fichiers"])} fichier(s) · '
            f'{len(installations(a["evts"]))} installation(s) {alerte}</div>'
            f'<div class="ag-muted ag-mono" style="font-size:.78rem;margin:.4rem 0;white-space:nowrap;overflow:hidden;'
            f'text-overflow:ellipsis">{escape(action[:80])}</div>'
            f'<a href="{lien}" style="font-size:.85rem;color:#C96442;text-decoration:none">Ouvrir dans VS Code →</a></div>')


def fil(evts: list[dict]) -> str:
    lignes = []
    for e in reversed(evts[-30:]):
        h = f'<span class="ag-muted">{e.get("heure", "")}</span>'
        if e.get("type") == "fichier":
            lignes.append(f'<div style="margin:.3rem 0">{h} {icone("code", 15, "#6B6A65")} {e.get("action")} '
                          f'<span class="ag-mono">{escape(e.get("fichier", ""))}</span></div>')
        else:
            a = e.get("analyse")
            badge = pill(a["decision"]) if a else ""
            lignes.append(f'<div style="margin:.3rem 0">{h} <span class="ag-mono">{escape(e.get("commande", "")[:90])}</span> {badge}</div>')
    return f'<div class="ag-carte" style="max-height:420px;overflow-y:auto;font-size:.88rem">{"".join(lignes)}</div>'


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
    if not evts:
        connexion()
        return
    liste = agents(evts)
    st.markdown(rendu_kpis(evts, (sum(a["actif"] for a in liste), "agents actifs", "#1E7F4F")), unsafe_allow_html=True)
    st.markdown("#### Agents de ce PC")
    for i in range(0, len(liste), 3):
        for col, a in zip(st.columns(3), liste[i:i + 3]):
            col.markdown(carte_agent(a), unsafe_allow_html=True)

    st.markdown("")
    noms = {f'{a["nom"]} · {a["projet"]}': a for a in liste}
    choix = st.radio("Agent suivi", ["Tous les agents"] + list(noms), horizontal=True)
    vus = evts if choix == "Tous les agents" else noms[choix]["evts"]
    g, d = st.columns([1.4, 1], gap="large")
    g.markdown("#### Ce que fait l'agent")
    g.markdown(fil(vus), unsafe_allow_html=True)
    d.markdown("#### Décisions AgentGuard")
    d.markdown(rendu_decisions(vus), unsafe_allow_html=True)
    historique(vus, "pc")
