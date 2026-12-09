"""Démo : exécute tous les scénarios simulés et affiche les résultats.
Usage :  python demo.py            (tous les scénarios)
         python demo.py cve_critique_seule   (un seul, JSON complet)
"""
import json
import sys
from pathlib import Path

from scoring import analyze

MOCKS = json.loads((Path(__file__).parent / "tests" / "mock_packages.json").read_text(encoding="utf-8"))
ICON = {"allow": "🟢", "ask": "🟠", "deny": "🔴"}


def main() -> None:
    if len(sys.argv) > 1:
        for sc in MOCKS:
            if sc["scenario"] == sys.argv[1]:
                print(json.dumps(analyze(sc["input"]), indent=2, ensure_ascii=False))
                return
        print("Scénario inconnu. Disponibles :", ", ".join(s["scenario"] for s in MOCKS))
        return

    print(f"{'scénario':<48}{'score':>7}  {'niveau':<10}décision")
    print("-" * 80)
    for sc in MOCKS:
        out = analyze(sc["input"])
        print(f"{sc['scenario']:<48}{out['score']:>7}  {out['level']:<10}{ICON[out['decision']]} {out['decision']}")


if __name__ == "__main__":
    main()
