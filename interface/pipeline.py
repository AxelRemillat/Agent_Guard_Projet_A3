"""
Chaîne complète AgentGuard  —  partie Axel (intégration)
========================================================
    commande ─► Scanner (Magaret) ─► adaptateur ─► Scoring (Donia) ─► Décision (Axel)

Utilisé par le hook Claude Code ET par l'interface Streamlit.
"""
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
for chemin in (RACINE / "scanner", RACINE, RACINE / "interface"):
    if str(chemin) not in sys.path:
        sys.path.insert(0, str(chemin))

from agentguard_scanner import scan_command  # noqa: E402  (Magaret)
from scoring import analyze                  # noqa: E402  (Donia)
from adaptateur import vers_scoring          # noqa: E402  (Axel)
from decision import decider_commande, decider_paquet  # noqa: E402  (Axel)

GRAVITE = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]


def analyser_commande(commande: str, cwd: str | None = None) -> dict:
    """Analyse complète d'une commande AVANT son exécution."""
    t0 = time.monotonic()
    scan = scan_command(commande, cwd=cwd)
    t_scan = int((time.monotonic() - t0) * 1000)
    if not scan["is_install"]:
        return {"commande": commande, "is_install": False, "scan": scan}

    paquets = []
    for p in scan["packages"]:
        entree = vers_scoring(p)
        try:
            score, err = analyze(entree), None
        except ValueError as e:
            score, err = None, str(e)
        paquets.append({"scan": p, "entree_scoring": entree, "scoring": score,
                        **decider_paquet(p, entree, score, err)})
    decision, raison = decider_commande(paquets, scan.get("command_findings") or [])
    return {
        "commande": commande, "is_install": True, "scan": scan, "paquets": paquets,
        "decision": decision, "raison": raison,
        "temps": {"scanner_ms": t_scan, "total_ms": int((time.monotonic() - t0) * 1000)},
    }


def resume_journal(a: dict) -> dict:
    """Version compacte d'une analyse, écrite dans le journal (lue par l'interface)."""
    out = []
    for p in a["paquets"]:
        s, sc, reg = p["scoring"] or {}, p["scan"], p["scan"].get("registry") or {}
        vulns = sorted(sc.get("vulns") or [], key=lambda v: GRAVITE.index(v.get("severity", "UNKNOWN")))
        out.append({
            "package": sc["package"], "ecosystem": sc["ecosystem"],
            "version": p["entree_scoring"]["version"],
            "score": s.get("score"), "level": s.get("level"),
            "decision": p["decision"], "source": p["source"], "regle": p.get("regle"),
            "raisons": (s.get("reasons") or [])[:4], "suggestion": p.get("suggestion"),
            "breakdown": s.get("breakdown"), "coverage": s.get("coverage"),
            "existe": reg.get("exists"), "age_days": reg.get("age_days"),
            "nb_alertes": len(vulns),
            "alertes": [{k: v.get(k) for k in ("type", "severity", "id", "summary", "cvss")} for v in vulns[:6]],
        })
    return {"decision": a["decision"], "raison": a["raison"], "paquets": out,
            "moteur": a["scan"].get("engine"), "temps_ms": a["temps"]["total_ms"]}
