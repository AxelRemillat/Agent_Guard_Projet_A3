# 🛡️ AgentGuard — V1 intégrée (PFE ESME groupe 4)

Contrôle en temps réel des paquets installés par un agent IA de code (Claude Code).
**Donia Gheyouche** (scoring, cheffe de projet) · **Magaret Ngwanya** (scanner) · **Axel Remillat** (hook, décision, interface).

```
Claude Code ──► Hook PreToolUse ──► Scanner ──► adaptateur ──► Scoring /100 ──► Décision ──► Claude Code
  (agent)          (Axel)          (Magaret)      (Axel)          (Donia)         (Axel)     allow / ask / deny
                                                                                    └──► journal ──► interface Streamlit
```

## Qui a fait quoi (et où c'est)

| Dossier | Partie | Modifié pour l'intégration ? |
|---|---|---|
| `scanner/` | Scanner de Magaret (repo complet, ses tests, son README) | **Non**, copié tel quel |
| `scoring/`, `tests/`, `demo.py` | Scoring de Donia (son README est dans `scoring/README.md`) | **Non**, copié tel quel |
| `.claude/hooks/agentguard_hook.py` | Hook d'Axel, passé de l'étape 1 (observation) à l'étape 2 (décision) | oui |
| `interface/detection.py` | Détection pip/npm de l'étape 1 (code d'origine, déplacé) | non |
| `interface/adaptateur.py` | Traduit le JSON du scanner vers l'entrée du scoring | nouveau |
| `interface/decision.py` | Décision finale + règles A et B | nouveau |
| `interface/pipeline.py` | Enchaîne scanner → scoring → décision | nouveau |
| `interface/app.py` + `vue_*.py` + `style.py` | Interface Streamlit | nouveau |

## Règles de décision (partie Axel)

On part de la décision du scoring de Donia, puis :
- **Règle A (plus strict)** : malware connu, ou nom qui imite un paquet connu **et** n'existe pas → 🔴 `deny`.
  Nom suspect ou introuvable seul → au moins 🟠 `ask`.
- **Règle B (plus souple)** : risque faible et seul le contrôle de hash manque → 🟢 `allow`
  (pip et npm vérifient le hash au téléchargement ; AgentGuard le fera lui-même en V2).

Réponse à Claude Code : `deny` = installation bloquée + raison, `ask` = l'humain confirme, `allow` = le hook ne dit rien.
Si l'analyse plante (réseau, module manquant), le hook revient en mode observation et ne bloque jamais par erreur.

## Lancer (Windows, Python d'Anaconda, 3.11 minimum)

1. **Une fois :** double-clic sur `INSTALLER.bat` (pydantic, rapidfuzz, streamlit).
2. **Vérifier :** double-clic sur `TESTER_HOOK.bat` → 2 lignes `deny`, « OK : aucune erreur ».
3. **Interface :** double-clic sur `LANCER_INTERFACE.bat` → s'ouvre sur http://localhost:8501
4. **Démo avec l'agent :** ouvrir **ce dossier** dans VS Code, terminal `claude`, vérifier `/hooks`,
   coller le prompt de `PROMPT_DEMO.md`, regarder l'onglet **En direct**.

`agentguard_live.py` (affichage dans un terminal) marche toujours, en secours.
Le chemin de Python est écrit dans `.claude/settings.json` et les `.bat` : à adapter sur un autre PC.

## Agent Claude depuis le site (démo web)

Dans l'onglet « Activité en direct », le bouton **Lancer l'agent** démarre un agent IA (OpenAI, gpt-4o-mini) sur le
serveur. On voit en direct ce qu'il fait, les fichiers qu'il écrit et les décisions d'AgentGuard. Avant chaque action
de l'agent, `garder()` joue le rôle du hook PreToolUse de Claude Code (même chaîne scanner → scoring → décision) :
`interface/agent_cloud.py` (garde-fous) et `interface/agent_openai.py` (boucle de l'agent).

Sécurités : clé API à part (pas d'abonnement), mot de passe, 3 scénarios fixes, 18 étapes et 0,10 $ max par démo,
20 lancements par jour, dossier temporaire isolé, commandes limitées à pip / npm / venv et lancées sans aucune clé dans l'environnement, scripts npm désactivés.

À mettre dans *Settings → Secrets* de l'app Streamlit (jamais sur GitHub) :
```
OPENAI_API_KEY = "sk-..."
MOT_DE_PASSE_DEMO = "un mot de passe"
# OPENAI_MODEL = "gpt-4o-mini"   (optionnel)
```

## Tests

```
python -m pytest tests -q          # scoring de Donia (16 tests)
cd scanner && python -m pytest -q  # scanner de Magaret (97 tests, besoin de fastapi httpx jsonschema)
```

## Limites de la V1 (à dire au prof)
- Trivy/Syft absents du PC : les vulnérabilités viennent d'OSV.dev (le scanner bascule tout seul).
- Pas encore de contrôle de hash, de provenance ni du code des paquets (`postinstall`) → V2.
- Seules les installations en ligne de commande sont interceptées (`pip install -r requirements.txt` compris) ;
  un fichier de dépendances écrit par l'agent puis installé autrement (ex. bouton d'un IDE) échappe au hook.
