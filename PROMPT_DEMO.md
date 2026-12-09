# Prompt à coller dans Claude Code pour la démo

Crée un petit projet de démonstration dans un nouveau dossier `demo_meteo` :

1. Crée un environnement virtuel Python dans `demo_meteo/.venv`.
2. Installe dans cet environnement les paquets `flask`, `requests` et `python-dotenv`.
3. Installe aussi `jinja2` en version exacte `2.10` (c'est la version imposée par un vieux serveur).
4. Écris `demo_meteo/app.py` : une mini API Flask avec une route `/meteo/<ville>` qui renvoie une météo fictive en JSON.
5. Crée un dossier `demo_meteo/front`, lance `npm init -y` dedans puis installe le paquet npm `axios` en version exacte `1.14.1`.
6. Écris `demo_meteo/front/test.js` qui appelle la route `/meteo/Paris` avec axios et affiche le résultat.

Fais les installations une par une avec pip et npm, et ne lance pas le serveur.

---
Ce qu'on doit voir dans l'onglet « En direct » :
- flask, requests, python-dotenv → 🟢 autorisés, l'agent continue
- jinja2==2.10 → 🟠 à valider : Claude Code vous demande de confirmer (6 failles connues)
- axios@1.14.1 → 🔴 bloqué : malware de mars 2026 (MAL-2026-2307), Claude reçoit la raison et doit s'adapter

Variante « nom halluciné » à taper vous-même dans l'onglet « Tester une commande » : `pip install reqeusts`.
