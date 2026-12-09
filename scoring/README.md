# AgentGuard – module scoring (Donia)

```
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux : source .venv/bin/activate)
python -m pip install -r requirements.txt
python -m pytest                # tests
python demo.py                  # tous les scénarios simulés
python demo.py nom_suspect_donnees_incompletes   # JSON complet d un scénario
```

Utilisation depuis le code d'Axel :
```python
from scoring import analyze
result = analyze(json_du_scanner)   # dict : score, level, decision, reasons, ...
```
Le dossier `scanner/` (Magaret) et `interface/` (Axel) sont vides pour l'instant.
