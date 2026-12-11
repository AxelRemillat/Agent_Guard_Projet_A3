"""Orchestration : validation -> familles de règles -> agrégation -> politique."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from . import behavior, history, integrity, policy, reputation, vulnerabilities
from .recommendations import build_recommendations, missing_data_messages
from .validator import validate_package

_WEIGHTS_FILE = Path(__file__).parent / "weights.json"
FAMILIES = (vulnerabilities, integrity, behavior, reputation, history)


def load_weights(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or _WEIGHTS_FILE).read_text(encoding="utf-8"))


def analyze(raw: dict, weights: Optional[dict] = None) -> dict:
    """Prend le JSON du scanner, retourne le JSON de sortie (score + décision + raisons)."""
    w = weights or load_weights()
    pkg = validate_package(raw)

    results = [family.evaluate(pkg, w) for family in FAMILIES]
    score = round(min(sum(r.points for r in results), 100), 1)
    pol = policy.decide(score, pkg, w)

    # Raisons : règle prioritaire d'abord, puis familles triées par points décroissants
    reasons: list[str] = []
    if pol["override_rule"]:
        reasons.append(f"RÈGLE PRIORITAIRE : {pol['override_rule']}")
    if pol.get("safety_rule"):
        reasons.append(f"SÉCURITÉ : {pol['safety_rule']}")
    for r in sorted(results, key=lambda r: r.points, reverse=True):
        reasons.extend(r.reasons)

    return {
        "package": pkg.package,
        "ecosystem": pkg.ecosystem,
        "version": pkg.version,
        "score": score,
        "level": pol["level"],
        "decision": pol["decision"],
        "incomplete": pol["incomplete"],
        "coverage": pol["coverage"],
        "override_rule": pol["override_rule"],
        "safety_rule": pol.get("safety_rule"),
        "reasons": reasons,
        "missing_data": missing_data_messages(pol),
        "recommendations": build_recommendations(pol["decision"], pol, pkg.package),
        "breakdown": {r.family: {"points": r.points, "max": r.max_points} for r in results},
    }
