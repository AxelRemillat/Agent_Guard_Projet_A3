"""Panneau « Agent Claude » : lancer un scénario et voir l'agent coder en direct."""
import asyncio
import json
import tempfile
from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

from agent_cloud import MAX_BUDGET, MAX_TOURS, MODELE, SCENARIOS, CONSIGNES, creer_hook
from style import pill

QUOTA = Path(tempfile.gettempdir()) / "agentguard_quota.json"
MAX_PAR_JOUR = 20
LANGAGES = {".py": "python", ".js": "javascript", ".json": "json", ".md": "markdown", ".txt": "text"}


def secret(nom: str) -> str | None:
    try:
        return st.secrets.get(nom)
    except Exception:  # pas de fichier secrets.toml en local
        return None


def quota_du_jour(ajouter: bool = False) -> int:
    try:
        q = json.loads(QUOTA.read_text())
    except (OSError, json.JSONDecodeError):
        q = {}
    n = q.get(str(date.today()), 0) + (1 if ajouter else 0)
    if ajouter:
        QUOTA.write_text(json.dumps({str(date.today()): n}))
    return n


def panneau_controle() -> tuple[str, bool] | None:
    """Choix du scénario + sécurités. Renvoie (scénario, valider_ask) si on lance."""
    cle, mdp = secret("ANTHROPIC_API_KEY"), secret("MOT_DE_PASSE_DEMO")
    if not cle:
        st.markdown('<div class="ag-carte ag-muted">Agent web non configuré : ajoutez <span class="ag-mono">'
                    'ANTHROPIC_API_KEY</span> et <span class="ag-mono">MOT_DE_PASSE_DEMO</span> dans les Secrets '
                    'de l\'application.</div>', unsafe_allow_html=True)
        return None
    scenario = st.selectbox("Scénario", list(SCENARIOS))
    st.markdown(f'<div class="ag-muted" style="font-size:.85rem;margin:-.4rem 0 .6rem">{escape(SCENARIOS[scenario])}'
                f'</div>', unsafe_allow_html=True)
    g, d = st.columns([1.3, 1])
    saisi = g.text_input("Mot de passe", type="password", label_visibility="collapsed", placeholder="Mot de passe")
    valider = d.toggle("Accepter les « à valider »", value=False,
                       help="Sans humain devant l'écran, les installations « à valider » sont refusées par défaut.")
    restant = MAX_PAR_JOUR - quota_du_jour()
    lancer = st.button("Lancer l'agent", type="primary", use_container_width=True, disabled=restant <= 0)
    st.markdown(f'<div class="ag-muted" style="font-size:.78rem">Modèle {MODELE} · {MAX_TOURS} étapes max · '
                f'{MAX_BUDGET:.2f} $ max par démo · {restant} lancement(s) restant(s) aujourd\'hui</div>',
                unsafe_allow_html=True)
    if lancer and saisi != mdp:
        st.error("Mot de passe incorrect.")
        return None
    return (scenario, valider) if lancer else None


def rendu_fil(evenements: list[dict]) -> str:
    lignes = []
    for e in evenements[-16:]:
        if e["type"] == "texte":
            lignes.append(f'<div style="margin:.45rem 0;color:#1F1E1D">{escape(e["v"][:400])}</div>')
        elif e["type"] == "outil":
            lignes.append(f'<div class="ag-mono" style="margin:.3rem 0;color:#6B6A65">'
                          f'<span style="color:#C96442">●</span> {escape(e["v"][:160])}</div>')
        elif e["type"] == "decision":
            r = e["v"]
            noms = ", ".join(p["package"] for p in r["paquets"])
            lignes.append(f'<div style="margin:.4rem 0">{pill(r["decision"])} '
                          f'<b>AgentGuard</b> · {escape(noms)}</div>')
        elif e["type"] == "garde":
            lignes.append(f'<div style="margin:.3rem 0;color:#B42318;font-size:.85rem">Garde-fou : {escape(e["v"])}</div>')
        elif e["type"] == "fin":
            lignes.append(f'<div class="ag-muted" style="margin-top:.6rem;border-top:1px solid #F0EEE6;'
                          f'padding-top:.5rem">{escape(e["v"])}</div>')
    corps = "".join(lignes) or '<div class="ag-muted">L\'activité de l\'agent apparaîtra ici.</div>'
    return f'<div class="ag-carte" style="max-height:420px;overflow-y:auto;font-size:.9rem">{corps}</div>'


def rendu_fichiers(ph, dossier: Path | None):
    fichiers = [] if not dossier else sorted(
        (p for p in dossier.rglob("*") if p.is_file() and not {".venv", "node_modules"} & set(p.parts)
         and p.suffix in LANGAGES), key=lambda p: p.stat().st_mtime, reverse=True)
    with ph.container():
        if not fichiers:
            st.markdown('<div class="ag-carte ag-muted">Aucun fichier créé pour l\'instant.</div>',
                        unsafe_allow_html=True)
            return
        st.markdown(" ".join(f'<span class="ag-tag">{escape(str(p.relative_to(dossier)))}</span>' for p in fichiers),
                    unsafe_allow_html=True)
        dernier = fichiers[0]
        st.caption(f"Dernier fichier modifié : {dernier.relative_to(dossier)}")
        st.code(dernier.read_text(encoding="utf-8", errors="replace")[:4000], language=LANGAGES[dernier.suffix])


async def executer(scenario: str, valider_ask: bool, ph_fil, ph_fichiers, rafraichir):
    from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, HookMatcher,
                                  ResultMessage, TextBlock, ToolUseBlock)
    dossier = Path(tempfile.mkdtemp(prefix="agentguard_demo_"))
    evts: list[dict] = []

    def notifier(type_: str, valeur):
        evts.append({"type": type_, "v": valeur})
        ph_fil.markdown(rendu_fil(evts), unsafe_allow_html=True)
        if type_ == "decision":
            rafraichir()

    async def apres_ecriture(entree, tool_use_id, contexte):
        rendu_fichiers(ph_fichiers, dossier)
        return {}

    outils = ["Bash", "Read", "Write", "Edit", "Glob"]
    options = ClaudeAgentOptions(
        model=MODELE, max_turns=MAX_TOURS, max_budget_usd=MAX_BUDGET, cwd=str(dossier),
        tools=outils, allowed_tools=outils, permission_mode="acceptEdits", setting_sources=[],
        system_prompt="Tu es un agent de développement. " + CONSIGNES,
        env={"ANTHROPIC_API_KEY": secret("ANTHROPIC_API_KEY")},
        hooks={"PreToolUse": [HookMatcher(hooks=[creer_hook(dossier, valider_ask, notifier)])],
               "PostToolUse": [HookMatcher(matcher="Write|Edit", hooks=[apres_ecriture])]},
    )
    quota_du_jour(ajouter=True)
    notifier("outil", f"Dossier de démo : {dossier.name}")
    async with ClaudeSDKClient(options=options) as client:
        await client.query(SCENARIOS[scenario])
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock) and b.text.strip():
                        notifier("texte", b.text.strip())
                    elif isinstance(b, ToolUseBlock):
                        detail = b.input.get("command") or b.input.get("file_path") or b.input.get("pattern", "")
                        notifier("outil", f"{b.name} · {str(detail).replace(str(dossier) + '/', '')}")
            elif isinstance(msg, ResultMessage):
                cout = f"{msg.total_cost_usd:.3f} $" if msg.total_cost_usd is not None else "?"
                fin = "terminé" if msg.subtype == "success" else f"arrêté ({msg.subtype})"
                notifier("fin", f"Agent {fin} · {msg.num_turns} étapes · coût {cout}")
    rendu_fichiers(ph_fichiers, dossier)
    return evts, dossier


def lancer(scenario: str, valider_ask: bool, ph_fil, ph_fichiers, rafraichir):
    try:
        evts, dossier = asyncio.run(executer(scenario, valider_ask, ph_fil, ph_fichiers, rafraichir))
        st.session_state["derniere_demo"] = (evts, str(dossier))
    except Exception as err:
        st.error(f"L'agent s'est arrêté : {err}")
