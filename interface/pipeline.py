"""
Chaîne complète AgentGuard  —  partie Axel (intégration)
========================================================
    commande ─► Scanner ─► Entonnoir (rouge / vert / gris) ─► Scoring (zone grise) ─► Décision

Utilisé par le hook Claude Code ET par l'interface Streamlit.
"""
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
for chemin in (RACINE / "scanner", RACINE, RACINE / "interface"):
    if str(chemin) not in sys.path:
        sys.path.insert(0, str(chemin))

from agentguard_scanner import scan_command  # noqa: E402  (scanner)
from filtres import catalogue_kev, classer, scores_epss  # noqa: E402  (entonnoir)
from scoring import analyze                  # noqa: E402  (scoring)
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

    kev = catalogue_kev()
    etages = [classer(p, kev) for p in scan["packages"]]
    gris_cves = [v["cve"] for p, (e, _) in zip(scan["packages"], etages) if e == "gris"
                 for v in p.get("vulns") or [] if v.get("cve")]
    epss = scores_epss(sorted(set(gris_cves)))  # un seul appel, seulement pour la zone grise

    paquets = []
    for p, (etage, raisons) in zip(scan["packages"], etages):
        entree, score, err = vers_scoring(p, epss, kev), None, None
        if etage == "gris":
            try:
                score = analyze(entree)
            except ValueError as e:
                err = str(e)
        paquets.append({"scan": p, "entree_scoring": entree, "scoring": score, "etage": etage,
                        "raisons_filtre": raisons, **decider_paquet(etage, raisons, score, err)})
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
            "etage": p["etage"], "raisons_filtre": p["raisons_filtre"],
            "raisons": (s.get("reasons") or [])[:4],
            "breakdown": s.get("breakdown"), "coverage": s.get("coverage"),
            "existe": reg.get("exists"), "age_days": reg.get("age_days"),
            "nb_alertes": len(vulns),
            "alertes": [{k: v.get(k) for k in ("type", "severity", "id", "summary", "cvss")} for v in vulns[:6]],
        })
    return {"decision": a["decision"], "raison": a["raison"], "paquets": out,
            "moteur": a["scan"].get("engine"), "temps_ms": a["temps"]["total_ms"]}
