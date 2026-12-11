"""
Sources externes du filtre : catalogue KEV (CISA) et score EPSS (FIRST)
=======================================================================
- KEV  : liste officielle des failles DÉJÀ exploitées par des attaquants.
- EPSS : probabilité qu'une faille soit exploitée dans les 30 prochains jours.
Les deux sont gratuites et sans clé. On garde une copie locale 24 h pour aller
vite et économiser les appels réseau. En cas de panne : donnée inconnue (None).
"""
import json
import time
import urllib.request
from pathlib import Path

CACHE = Path.home() / ".agentguard" / "cache"
URL_KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
URL_EPSS = "https://api.first.org/data/v1/epss?cve="
DUREE = 24 * 3600


def _lire(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "AgentGuard/1.1"})
    with urllib.request.urlopen(req, timeout=timeout) as rep:
        return json.loads(rep.read().decode("utf-8"))


def _cache(nom: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    return CACHE / nom


def catalogue_kev(timeout: float = 6) -> set[str] | None:
    """Ensemble des CVE du catalogue KEV, ou None si indisponible."""
    f = _cache("kev.json")
    if f.exists() and time.time() - f.stat().st_mtime < DUREE:
        return set(json.loads(f.read_text()))
    try:
        cves = sorted(v["cveID"] for v in _lire(URL_KEV, timeout)["vulnerabilities"])
        f.write_text(json.dumps(cves))
        return set(cves)
    except Exception:
        return set(json.loads(f.read_text())) if f.exists() else None


def scores_epss(cves: list[str], timeout: float = 4) -> dict[str, dict]:
    """{cve: {"epss": proba, "percentile": rang}} ; les CVE introuvables sont absentes."""
    if not cves:
        return {}
    f = _cache("epss.json")
    memo = json.loads(f.read_text()) if f.exists() else {}
    maintenant = time.time()
    manquants = [c for c in cves if c not in memo or maintenant - memo[c]["t"] > DUREE]
    if manquants:
        try:
            for d in _lire(URL_EPSS + ",".join(manquants[:100]), timeout).get("data", []):
                memo[d["cve"]] = {"epss": float(d["epss"]), "percentile": float(d["percentile"]), "t": maintenant}
            f.write_text(json.dumps(memo))
        except Exception:
            pass  # EPSS indisponible : on continue sans
    return {c: memo[c] for c in cves if c in memo}
