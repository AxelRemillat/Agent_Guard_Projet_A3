import json
from pathlib import Path

import pytest

from scoring import analyze
from scoring.validator import validate_package

SCENARIOS = json.loads((Path(__file__).parent / "mock_packages.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("sc", SCENARIOS, ids=[s["scenario"] for s in SCENARIOS])
def test_scenarios(sc):
    out = analyze(sc["input"])
    exp = sc["expected"]
    assert out["decision"] == exp["decision"]
    if "level" in exp:
        assert out["level"] == exp["level"]
    if "score" in exp:
        assert out["score"] == pytest.approx(exp["score"], abs=0.05)


def test_unknown_is_not_success():
    out = analyze({"package": "x", "ecosystem": "npm", "version": "1"})
    assert out["incomplete"] is True
    assert out["decision"] != "allow"
    assert out["coverage"] == 0


def test_score_never_above_100():
    assert analyze(SCENARIOS[-1]["input"])["score"] <= 100


def test_family_caps():
    out = analyze(SCENARIOS[-1]["input"])
    for fam in out["breakdown"].values():
        assert fam["points"] <= fam["max"]


def test_ecosystem_normalized():
    pkg = validate_package({"package": "a", "ecosystem": "pypi", "version": "1"})
    assert pkg.ecosystem == "PyPI"


def test_invalid_input_raises():
    with pytest.raises(ValueError):
        analyze({"package": "a", "ecosystem": "cargo", "version": "1"})


def test_output_contract_keys():
    out = analyze(SCENARIOS[0]["input"])
    for key in ("package", "score", "level", "decision", "reasons"):
        assert key in out
