"""Tests de la V2 : EPSS, règles anti faux négatif et entonnoir de filtres."""
from scoring import analyze
from filtres.entonnoir import classer

BASE = {"package": "outil-interne-x", "ecosystem": "PyPI", "version": "1.0.0", "vulns": [], "age_days": 900,
        "downloads_last_month": 50000, "hash_status": "valid", "provenance_status": "consistent",
        "suspicious_command": False, "secret_access": False, "maintainer_changed": False,
        "version_anomaly": False, "malicious": False}


def test_epss_augmente_le_risque():
    faible = analyze({**BASE, "vulns": [{"id": "CVE-1", "cvss": 7.0, "epss": 0.001, "epss_percentile": 0.1}]})
    forte = analyze({**BASE, "vulns": [{"id": "CVE-1", "cvss": 7.0, "epss": 0.3, "epss_percentile": 0.99}]})
    assert forte["score"] > faible["score"]


def test_epss_tres_probable_bloque():
    out = analyze({**BASE, "vulns": [{"id": "CVE-1", "cvss": 5.0, "epss": 0.8}]})
    assert out["decision"] == "deny" and "EPSS" in out["override_rule"]


def test_faille_connue_jamais_autorisee_seule():
    out = analyze({**BASE, "vulns": [{"id": "CVE-1", "cvss": 2.0, "epss": 0.0001, "epss_percentile": 0.01}]})
    assert out["score"] < 25 and out["decision"] == "ask"


def test_paquet_tres_recent_jamais_autorise_seul():
    out = analyze({**BASE, "age_days": 2})
    assert out["decision"] == "ask" and out["safety_rule"]


def test_paquet_sain_et_ancien_autorise():
    assert analyze(BASE)["decision"] == "allow"


def scan(nom, vulns=(), age=4000, existe=True, version_ok=True, eco="PyPI"):
    return {"package": nom, "ecosystem": eco, "vulns": list(vulns), "checks": {"osv": True},
            "registry": {"exists": existe, "age_days": age, "version_exists": version_ok}}


def test_rouge_malware_inexistant_kev():
    assert classer(scan("x", [{"type": "malware"}]), set())[0] == "rouge"
    assert classer(scan("reqeusts", [{"type": "unknown_package", "suggestion": "requests"}], existe=False), set())[0] == "rouge"
    assert classer(scan("jinja2", [{"type": "vulnerability", "cve": "CVE-9"}]), {"CVE-9"})[0] == "rouge"


def test_vert_populaire_ancien_sans_faille():
    assert classer(scan("requests"), set())[0] == "vert"


def test_gris_si_doute():
    assert classer(scan("requests", [{"type": "vulnerability", "cve": "CVE-1"}]), set())[0] == "gris"
    assert classer(scan("paquet-inconnu-xyz"), set())[0] == "gris"
    assert classer(scan("requests", age=10), set())[0] == "gris"
    sans_controle = scan("requests"); sans_controle["checks"] = {}
    assert classer(sans_controle, set())[0] == "gris"
