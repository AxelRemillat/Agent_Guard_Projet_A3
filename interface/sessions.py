"""
Sessions Claude Code du PC  —  une fiche par session (= un agent)
=================================================================
- Le hook met à jour la fiche à chaque événement (prompt, action, fin de tour...).
- Local : ~/.agentguard/sessions.json.  En ligne : table agentguard.sessions,
  via agentguard_session_maj (qui renvoie aussi l'état « pause »).
- Le site lit les fiches et peut mettre une session en pause : le hook bloque
  alors les actions et les messages de cette session.
"""
import json
import os
import time
import urllib.request
from pathlib import Path

from journal import DOSSIER, config

FICHIER = DOSSIER / "sessions.json"
SYNCHRO_SECONDES = 8  # pour les petites actions (Read, Grep...), synchro en ligne au plus toutes les 8 s
# lignes de titre dans la transcription : type -> clé (priorité : renommage > titre automatique > résumé)
TITRES = {"custom-title": "customTitle", "ai-title": "aiTitle", "summary": "summary"}


def titre_de_ligne(d: dict) -> tuple[int, str] | None:
    """(priorité, titre) si la ligne porte un titre de session."""
    cle = TITRES.get(d.get("type"))
    if cle and isinstance(d.get(cle), str) and d[cle].strip():
        return list(TITRES).index(d["type"]), d[cle].strip()[:80]
    return None


# ---------- local ----------
def lire_local() -> dict:
    try:
        return json.loads(FICHIER.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def ecrire_local(tout: dict):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    tmp = FICHIER.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(tout, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, FICHIER)


def pause_locale(session: str, pause: bool):
    tout = lire_local()
    if session in tout:
        tout[session]["pause"] = pause
        ecrire_local(tout)


# ---------- en ligne ----------
def _rpc(url: str, cle: str, fonction: str, corps: dict, timeout: float = 2.5):
    req = urllib.request.Request(
        url.rstrip("/") + f"/rest/v1/rpc/{fonction}", method="POST", data=json.dumps(corps).encode("utf-8"),
        headers={"apikey": cle, "Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as rep:
        brut = rep.read().decode("utf-8")
        return json.loads(brut) if brut else None


def lire_en_ligne(url: str, cle: str, code: str) -> dict:
    lignes = _rpc(url, cle, "agentguard_sessions", {"p_code": code}, timeout=6) or []
    return {l["session"]: {**l["donnees"], "pause": l["pause"], "maj": l["maj_le"]} for l in lignes}


def pause_en_ligne(url: str, cle: str, code: str, session: str, pause: bool):
    _rpc(url, cle, "agentguard_pause", {"p_code": code, "p_session": session, "p_pause": pause}, timeout=6)


# ---------- titre de la session (lu dans la transcription) ----------
def titre(transcription: str) -> str | None:
    """Nom donné à la session (renommage VS Code / /rename), sinon le premier message."""
    try:
        trouve, premier = None, None
        with open(transcription, encoding="utf-8", errors="replace") as f:
            for ligne in f:
                if "-title" in ligne[:40] or '"summary"' in ligne[:40]:
                    try:
                        t = titre_de_ligne(json.loads(ligne))
                    except json.JSONDecodeError:
                        t = None
                    if t and (trouve is None or t[0] <= trouve[0]):
                        trouve = t
                elif premier is None and '"type":"user"' in ligne.replace(" ", ""):
                    premier = texte_message(ligne)
        trouve = trouve[1] if trouve else None
        return trouve or premier
    except OSError:
        return None


def texte_message(ligne: str) -> str | None:
    try:
        contenu = json.loads(ligne).get("message", {}).get("content")
    except (json.JSONDecodeError, AttributeError):
        return None
    if isinstance(contenu, list):
        contenu = " ".join(c.get("text", "") for c in contenu if isinstance(c, dict) and c.get("type") == "text")
    if not isinstance(contenu, str) or not contenu.strip() or contenu.lstrip().startswith("<"):
        return None
    return " ".join(contenu.split())[:80]


def derniere_reponse(transcription: str) -> str | None:
    """Dernier texte écrit par Claude (lu à la fin du fichier)."""
    try:
        with open(transcription, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 200_000))
            lignes = f.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for ligne in reversed(lignes):
        if '"assistant"' not in ligne:
            continue
        try:
            contenu = json.loads(ligne).get("message", {}).get("content")
        except json.JSONDecodeError:
            continue
        if isinstance(contenu, list):
            txt = " ".join(c.get("text", "") for c in contenu if isinstance(c, dict) and c.get("type") == "text")
            if txt.strip():
                return " ".join(txt.split())[:400]
    return None


# ---------- mise à jour par le hook ----------
def mettre_a_jour(session: str, champs: dict, transcription: str = "", forcer: bool = False) -> bool:
    """Met à jour la fiche (local + en ligne). Renvoie True si la session est en pause."""
    tout = lire_local()
    fiche = tout.setdefault(session, {})
    maintenant = time.time()
    if transcription and maintenant - fiche.get("titre_lu", 0) > 60:
        fiche["titre"] = titre(transcription) or fiche.get("titre")
        fiche["titre_lu"] = maintenant
        champs["titre"] = fiche["titre"]
    fiche.update(champs)
    cfg = config()
    if cfg.get("supabase_url") and cfg.get("code") and (forcer or maintenant - fiche.get("synchro", 0) > SYNCHRO_SECONDES):
        envoi = {k: v for k, v in fiche.items() if k not in ("pause", "synchro", "titre_lu")}
        try:
            fiche["pause"] = bool(_rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_session_maj",
                                       {"p_code": cfg["code"], "p_session": session, "p_donnees": envoi}))
            fiche["synchro"] = maintenant
        except Exception:
            pass  # hors ligne : on garde l'état local
    ecrire_local(tout)
    return bool(fiche.get("pause"))
