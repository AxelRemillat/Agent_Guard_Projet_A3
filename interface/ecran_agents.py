"""Bloc « Tes agents » : une carte par session Claude Code, et le détail de ce qu'elle fait."""
from html import escape
from urllib.parse import quote

import streamlit as st

import sessions
from donnees import ETATS, action_en_clair, age, depuis
from vue_commun import secret

VSCODE = "vscode://anthropic.claude-code/open"


def lien(url: str, texte: str, plein: bool = False) -> str:
    style = "background:#C96442;color:#fff;border-color:#C96442" if plein else "background:#fff;color:#1F1E1D"
    return f'<a class="ag-btn" href="{url}" style="{style}">{texte}</a>'


def carte(a: dict) -> str:
    libelle, couleur = ETATS[a["etat"]]
    if a["etat"] == "attend":
        maintenant = escape(a.get("notification") or "Il attend ta validation dans VS Code")
    elif a["etat"] == "travaille":
        maintenant = escape(action_en_clair(a.get("derniere_action")))
    elif a["etat"] == "prete" and a.get("derniere_reponse"):
        maintenant = f"<i>{escape(a['derniere_reponse'][:140])}</i>"
    else:
        maintenant = f"Dernière activité {depuis(age(a.get('ts')))}"
    bouclier = (f'<span style="color:#B42318;font-weight:600">{a["bloques"]} installation(s) bloquée(s)</span>'
                if a["bloques"] else f'{a["verifies"]} installation(s) vérifiée(s), aucun danger' if a["verifies"]
                else "Aucune installation de paquet pour l'instant")
    return (f'<div class="ag-agent"><div class="haut"><span class="nom">{escape(a["nom"][:48])}</span>'
            f'<span class="etat"><span class="ag-point" style="background:{couleur}"></span>{libelle}</span></div>'
            f'<div class="dossier">📁 {escape(a.get("projet") or "?")}</div>'
            f'<div class="maintenant">{maintenant}</div><div class="bouclier">🛡️ {bouclier}</div></div>')


def basculer_pause(a: dict, code: str | None, en_ligne: bool):
    if en_ligne:
        sessions.pause_en_ligne(secret("SUPABASE_URL"), secret("SUPABASE_CLE"), code, a["id"], not a.get("pause"))
    else:
        sessions.pause_locale(a["id"], not a.get("pause"))


def afficher(agents: list[dict], code: str | None, en_ligne: bool):
    ouverts = [a for a in agents if a["etat"] != "fermee"]
    tete, bouton = st.columns([3, 1])
    recents = sum(a["etat"] != "fermee" and age(a.get("ts")) < 86400 for a in agents)
    tete.markdown(f"### Tes agents <span class='ag-compte'>{recents} actif(s) aujourd'hui</span>", unsafe_allow_html=True)
    bouton.markdown(f'<div style="text-align:right;padding-top:.6rem">{lien(VSCODE, "＋ Nouvel agent", True)}</div>',
                    unsafe_allow_html=True)
    voir_tout = st.toggle("Afficher aussi les anciens agents", value=False) if len(ouverts) < len(agents) else True
    liste = agents if voir_tout else ouverts
    if not liste:
        st.markdown('<div class="ag-vide">Aucun agent ouvert pour l\'instant. Ouvre une session Claude Code dans '
                    'VS Code : elle apparaît ici dès ton premier message.</div>', unsafe_allow_html=True)
        return
    choisi = st.session_state.get("agent_choisi")
    for i in range(0, len(liste), 2):
        for col, a in zip(st.columns(2, gap="medium"), liste[i:i + 2]):
            with col:
                st.markdown(carte(a), unsafe_allow_html=True)
                b1, b2, b3 = st.columns(3)
                ouvert = choisi == a["id"]
                if b1.button("Masquer" if ouvert else "Voir l'activité", key=f"voir_{a['id']}", use_container_width=True):
                    st.session_state["agent_choisi"] = None if ouvert else a["id"]
                    st.rerun()
                if a["etat"] != "fermee" and b2.button("Reprendre" if a.get("pause") else "Mettre en pause",
                                                       key=f"pause_{a['id']}", use_container_width=True):
                    basculer_pause(a, code, en_ligne)
                    st.rerun()
                if a["etat"] == "fermee":
                    b3.markdown(lien(f"{VSCODE}?session={quote(a['id'])}", "Rouvrir"), unsafe_allow_html=True)
    actif = next((a for a in liste if a["id"] == choisi), None)
    if actif:
        activite(actif)
    st.markdown('<div class="ag-astuce">Les agents apparaissent tout seuls, en temps réel, grâce au compagnon '
                'AgentGuard qui tourne sur ton PC. La <b>pause</b> et le <b>blocage des paquets</b> marchent pour les '
                'sessions ouvertes après l\'installation (sinon, dans VS Code : Ctrl+Maj+P → Developer: Reload Window).'
                '</div>', unsafe_allow_html=True)


def ligne(e: dict) -> str | None:
    t, h = e.get("type"), f'<span class="h">{e.get("heure", "")[:5]}</span>'
    if t == "message":
        return f'<div class="ag-l moi">{h}<div><b>Toi</b> · {escape(e.get("texte", "")[:240])}</div></div>'
    if t == "reponse":
        return f'<div class="ag-l ia">{h}<div><b>Claude</b> · {escape(e.get("texte", "")[:300])}</div></div>'
    if t == "fichier":
        verbe = "a créé" if e.get("action") == "création" else "a modifié"
        return f'<div class="ag-l">{h}<div>✏️ {verbe} <code>{escape(e.get("fichier", "").split("/")[-1])}</code></div></div>'
    a = e.get("analyse")
    if a:
        icone, mot = {"allow": ("✅", "installé"), "ask": ("⚠️", "à valider"), "deny": ("⛔", "bloqué")}[a["decision"]]
        noms = ", ".join(p["package"] for p in a["paquets"])
        return f'<div class="ag-l">{h}<div>{icone} Installation de <b>{escape(noms)}</b> : {mot}</div></div>'
    return f'<div class="ag-l">{h}<div>▶️ <code>{escape(e.get("commande", "")[:80])}</code></div></div>'


def activite(a: dict):
    lignes = [l for l in map(ligne, reversed(a["evts"][-40:])) if l]
    vide = '<div class="ag-muted">Rien encore : l\'activité s\'affiche dès le prochain message.</div>'
    st.markdown(f'<div class="ag-activite"><div class="titre">Activité de « {escape(a["nom"][:48])} »</div>'
                f'{"".join(lignes) or vide}</div>', unsafe_allow_html=True)
