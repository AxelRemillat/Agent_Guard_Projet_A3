"""
Sessions Claude Code du PC  —  une fiche par session (= un agent)
=================================================================
- Le hook met à jour la fiche à chaque événement (prompt, action, fin de tour...).
- Local : ~/.agentguard/sessions.json.  En ligne : table agentguard.sessions,
  via agentguard_session_etat (qui renvoie aussi « pause » et « pilote »).
- Le site lit les fiches, met une session en pause ou la pilote (messages
  envoyés depuis le site). Les ordres exigent la clé de pilotage du PC.
"""
import hashlib
import json
import os
import secrets
import time
import urllib.request
from pathlib import Path

from journal import CONFIG, DOSSIER, config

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
    """Écriture atomique ; sous Windows le fichier peut être lu au même moment par un autre
    agent (« Accès refusé ») : on réessaie quelques fois, puis on abandonne sans bloquer."""
    DOSSIER.mkdir(parents=True, exist_ok=True)
    tmp = FICHIER.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(tout, ensure_ascii=False, indent=1), encoding="utf-8")
    for essai in range(8):
        try:
            os.replace(tmp, FICHIER)
            return
        except PermissionError:
            time.sleep(0.05 * (essai + 1))
    try:
        tmp.unlink()
    except OSError:
        pass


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
    return {l["session"]: {**l["donnees"], "pause": l["pause"], "pilote": l.get("pilote"), "maj": l["maj_le"]}
            for l in lignes}


def pause_en_ligne(url: str, cle: str, code: str, session: str, pause: bool, cle_pilotage: str = ""):
    _rpc(url, cle, "agentguard_reglage", {"p_code": code, "p_cle": cle_pilotage, "p_session": session,
                                          "p_pause": pause, "p_pilote": None}, timeout=6)


# ---------- clé de pilotage et commandes envoyées depuis le site ----------
def cle_pilotage() -> str | None:
    """Crée la clé du PC si besoin et l'enregistre en ligne (empreinte seulement). Renvoie la clé."""
    cfg = config()
    if not (cfg.get("supabase_url") and cfg.get("code")):
        return None
    if not cfg.get("cle_pilotage"):
        cfg["cle_pilotage"] = secrets.token_urlsafe(24)
        CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    if not cfg.get("cle_enregistree"):
        empreinte = hashlib.sha256(cfg["cle_pilotage"].encode()).hexdigest()
        if _rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_enregistrer_cle",
                {"p_code": cfg["code"], "p_hash": empreinte}, timeout=6):
            cfg["cle_enregistree"] = True
            CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg["cle_pilotage"]


def prendre(type_: str, session: str | None = None) -> tuple[int, str] | None:
    """Prochaine commande en attente (« message » pour une session, ou « verifier »)."""
    cfg = config()
    if not cfg.get("cle_pilotage"):
        return None
    lignes = _rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_prendre",
                  {"p_code": cfg["code"], "p_cle": cfg["cle_pilotage"], "p_session": session, "p_type": type_})
    return (lignes[0]["id"], lignes[0]["contenu"]) if lignes else None


def en_attente() -> list[dict]:
    """Sessions qui ont un message du site en attente : [{session, pilote, attente_s}]."""
    cfg = config()
    if not cfg.get("cle_pilotage"):
        return []
    return _rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_attente",
                {"p_code": cfg["code"], "p_cle": cfg["cle_pilotage"]}) or []


def resultat(id_: int, donnees: dict):
    cfg = config()
    _rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_resultat",
         {"p_code": cfg["code"], "p_cle": cfg["cle_pilotage"], "p_id": id_, "p_resultat": donnees}, timeout=6)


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
def mettre_a_jour(session: str, champs: dict, transcription: str = "", forcer: bool = False) -> dict:
    """Met à jour la fiche (local + en ligne). Renvoie {"pause", "pilote", "demo"} (demo : mode démo du PC)."""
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
        envoi = {k: v for k, v in fiche.items() if k not in ("pause", "pilote", "demo", "synchro", "titre_lu")}
        try:
            etat = _rpc(cfg["supabase_url"], cfg["supabase_cle"], "agentguard_session_etat",
                        {"p_code": cfg["code"], "p_session": session, "p_donnees": envoi}) or {}
            fiche.update(pause=bool(etat.get("pause")), pilote=bool(etat.get("pilote")), demo=bool(etat.get("demo")),
                         synchro=maintenant)
        except Exception:
            pass  # hors ligne : on garde l'état local
    ecrire_local(tout)
    return {"pause": bool(fiche.get("pause")), "pilote": bool(fiche.get("pilote")), "demo": bool(fiche.get("demo"))}
