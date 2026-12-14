"""Mode « Mes agents » : les sessions Claude Code du PC, présentées comme dans VS Code."""
from datetime import datetime, timezone
from html import escape
from urllib.parse import quote

import streamlit as st

import sessions
from style import icone, pill
from vue_commun import installations, rendu_decisions, rendu_kpis, secret

STATUTS = {  # libellé, couleur du point, couleur markdown pour la liste
    "travaille": ("travaille", "#1E7F4F", "green"), "attend": ("attend votre réponse", "#A15C07", "orange"),
    "prête": ("prête", "#2563EB", "blue"), "pause": ("en pause", "#B42318", "red"),
    "fermée": ("fermée", "#B4B2A9", "gray"), "inactive": ("inactive", "#B4B2A9", "gray"),
}


def age(ts: str | None) -> float:
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds()
    except (TypeError, ValueError):
        return 1e9


def depuis(s: float) -> str:
    return "maintenant" if s < 60 else f"{int(s // 60)} min" if s < 3600 else f"{int(s // 3600)} h" if s < 86400 \
        else f"{int(s // 86400)} j"


def statut(f: dict) -> str:
    a = age(f.get("ts"))
    if f.get("pause"):
        return "pause"
    if f.get("statut") == "fermée" or a > 86400:
        return "fermée" if f.get("statut") == "fermée" else "inactive"
    if f.get("statut") == "travaille":
        return "travaille" if a < 600 else "inactive"
    return f.get("statut") or "inactive"


def charger(code: str | None, evts: list[dict]) -> tuple[dict, bool]:
    """Fiches des sessions (en ligne si possible) + sessions vues seulement dans le journal."""
    url, cle = secret("SUPABASE_URL"), secret("SUPABASE_CLE")
    en_ligne = bool(url and cle and code)
    try:
        fiches = sessions.lire_en_ligne(url, cle, code) if en_ligne else sessions.lire_local()
    except Exception as err:
        st.warning(f"Sessions en ligne illisibles : {err}")
        fiches = {}
    for e in evts:
        s = e.get("session") or "inconnue"
        f = fiches.setdefault(s, {"projet": e.get("projet"), "cwd": e.get("cwd"), "statut": "inactive"})
        if age(e.get("ts")) < age(f.get("ts")):
            f["ts"] = e.get("ts")
    for s, f in fiches.items():
        f["id"], f["etat"] = s, statut(f)
        f["nom"] = f.get("titre") or f"Session {s[:8]}"
        f["evts"] = [e for e in evts if (e.get("session") or "inconnue") == s]
    return fiches, en_ligne


def liste(fiches: dict) -> str | None:
    actives = [f for f in fiches.values() if f["etat"] not in ("fermée", "inactive")]
    filtre = st.segmented_control("Filtre", [f"Actives · {len(actives)}", f"Toutes · {len(fiches)}"],
                                  default=f"Actives · {len(actives)}", label_visibility="collapsed")
    vues = actives if (filtre or "").startswith("Actives") else list(fiches.values())
    vues.sort(key=lambda f: age(f.get("ts")))
    if not vues:
        st.caption("Aucune session active. Choisissez « Toutes ».")
    groupes: dict[str, list] = {}
    for f in vues:
        groupes.setdefault(f.get("projet") or "Sans dossier", []).append(f)
    for projet, membres in groupes.items():
        st.markdown(f'<div class="ag-muted" style="margin:.6rem 0 .2rem">⌄ {escape(projet)} · {len(membres)}</div>',
                    unsafe_allow_html=True)
        for f in membres:
            couleur = STATUTS[f["etat"]][2]
            choisi = st.session_state.get("session_choisie") == f["id"]
            if st.button(f":{couleur}[●] {f['nom'][:34]} · {depuis(age(f.get('ts')))}", key=f"s_{f['id']}",
                         type="primary" if choisi else "secondary", use_container_width=True):
                st.session_state["session_choisie"] = f["id"]
                st.rerun()
    st.markdown("---")
    prompt = st.text_input("Nouvelle session", placeholder="Premier message (facultatif)")
    st.markdown(f'<a href="vscode://anthropic.claude-code/open?prompt={quote(prompt)}" style="color:#C96442;'
                f'text-decoration:none;font-weight:600">＋ Ouvrir une nouvelle session dans VS Code</a>',
                unsafe_allow_html=True)
    return st.session_state.get("session_choisie")


def onglets(fiches: dict, choisie: str):
    """Barre d'onglets des sessions ouvertes, comme en haut de VS Code."""
    ouvertes = sorted((f for f in fiches.values() if f["etat"] not in ("fermée", "inactive") or f["id"] == choisie),
                      key=lambda f: f.get("debut") or f.get("ts") or "")[:6]
    for col, f in zip(st.columns(len(ouvertes)), ouvertes):
        if col.button(f":{STATUTS[f['etat']][2]}[✱] {f['nom']}", key=f"t_{f['id']}",
                      type="primary" if f["id"] == choisie else "secondary", use_container_width=True):
            st.session_state["session_choisie"] = f["id"]
            st.rerun()


def fil(evts: list[dict]) -> str:
    lignes = []
    for e in reversed(evts[-40:]):
        h = f'<span class="ag-muted">{e.get("heure", "")}</span>'
        t = e.get("type")
        if t in ("message", "reponse"):
            qui, fond = ("Vous", "#F5F4EE") if t == "message" else ("Claude", "#FBF3EF")
            lignes.append(f'<div style="margin:.4rem 0;padding:.5rem .7rem;border-radius:10px;background:{fond}">'
                          f'{h} <b>{qui}</b> · {escape(e.get("texte", "")[:300])}</div>')
        elif t == "fichier":
            lignes.append(f'<div style="margin:.3rem 0">{h} {icone("code", 15, "#6B6A65")} {e.get("action")} '
                          f'<span class="ag-mono">{escape(e.get("fichier", ""))}</span></div>')
        else:
            badge = pill(e["analyse"]["decision"]) if e.get("analyse") else ""
            lignes.append(f'<div style="margin:.3rem 0">{h} <span class="ag-mono">{escape(e.get("commande", "")[:90])}'
                          f'</span> {badge}</div>')
    vide = '<span class="ag-muted">Rien pour l\'instant.</span>'
    return f'<div class="ag-carte" style="max-height:460px;overflow-y:auto;font-size:.88rem">{"".join(lignes) or vide}</div>'


def detail(f: dict, code: str | None, en_ligne: bool):
    libelle, couleur, _ = STATUTS[f["etat"]]
    st.markdown(
        f'<div class="ag-carte"><div style="display:flex;justify-content:space-between;align-items:center">'
        f'<div style="font-size:1.25rem;font-weight:600">{icone("terminal", 20, "#C96442")} {escape(f["nom"])}</div>'
        f'<span class="ag-etat"><span class="ag-point" style="background:{couleur}"></span>{libelle} · '
        f'{depuis(age(f.get("ts")))}</span></div><div class="ag-mono ag-muted" style="margin-top:.3rem">'
        f'{escape(f.get("cwd") or "")}</div>'
        f'<div style="margin-top:.6rem;font-size:.9rem">{escape(f.get("notification") or f.get("derniere_action") or "")}'
        f'</div></div>', unsafe_allow_html=True)
    b1, b2, b3 = st.columns([1.2, 1, 1.6])
    b1.markdown(f'<a href="vscode://anthropic.claude-code/open?session={quote(f["id"])}" style="display:inline-block;'
                f'padding:.45rem 1rem;border-radius:99px;background:#C96442;color:#fff;text-decoration:none;'
                f'font-weight:600">Ouvrir dans VS Code</a>', unsafe_allow_html=True)
    if b2.button("Reprendre" if f.get("pause") else "Mettre en pause", key=f"p_{f['id']}"):
        if en_ligne:
            sessions.pause_en_ligne(secret("SUPABASE_URL"), secret("SUPABASE_CLE"), code, f["id"], not f.get("pause"))
        else:
            sessions.pause_locale(f["id"], not f.get("pause"))
        st.rerun()
    b3.code(f"claude --resume {f['id']}", language=None)
    g, d = st.columns([1.4, 1], gap="large")
    g.markdown("##### Fil de la session")
    g.markdown(fil(f["evts"]), unsafe_allow_html=True)
    d.markdown("##### Décisions AgentGuard")
    d.markdown(rendu_decisions(f["evts"]), unsafe_allow_html=True)


def afficher(evts: list[dict], code: str | None):
    fiches, en_ligne = charger(code, evts)
    actives = sum(f["etat"] in ("travaille", "attend") for f in fiches.values())
    st.markdown(rendu_kpis(evts, (actives, "sessions au travail", "#1E7F4F")), unsafe_allow_html=True)
    gauche, droite = st.columns([1, 2.7], gap="large")
    with gauche:
        st.markdown("#### Sessions")
        choisie = liste(fiches)
    with droite:
        if choisie not in fiches:
            choisie = min(fiches, key=lambda s: age(fiches[s].get("ts")))
        onglets(fiches, choisie)
        detail(fiches[choisie], code, en_ligne)
    st.caption(f"{len(installations(evts))} installation(s) contrôlée(s) sur l'ensemble des sessions.")
