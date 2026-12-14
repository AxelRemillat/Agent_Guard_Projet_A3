# 🛡️ AgentGuard — V1.1 (PFE ESME groupe 4)

Contrôle en temps réel des paquets installés par les agents IA de code (Claude Code).
Une installation sur le PC protège **tous** les agents Claude Code, dans tous les projets.

```
Agent ─► Hook PreToolUse ─► Scanner ─► Filtres ─────────────┬─► Décision ─► agent (allow / ask / deny)
                           (OSV, registres)  rouge → bloqué    │
                                             vert  → autorisé  │
                                             gris  → Scoring ──┘   (CVSS × EPSS, règles anti faux négatif)
                                                                └─► journal ─► tableau de bord (une carte par agent)
```

## Utilisation par un développeur (3 étapes)

1. `git clone https://github.com/AxelRemillat/Agent_Guard_Projet_A3` puis `pip install -r requirements.txt`
2. `python installer.py` : ajoute le hook dans `~/.claude/settings.json` (sauvegarde faite) et affiche le code de l'appareil.
   Pour relier le PC au site en ligne : `python installer.py --url <URL Supabase> --cle <clé publique>`.
3. Travailler normalement dans VS Code avec Claude Code. Chaque agent apparaît dans **Activité en direct → Mes agents**
   (interface locale : `python -m streamlit run interface/app.py`, ou le site en ligne avec le code de l'appareil).

Désinstaller : `python installer.py --desinstaller`. Journal : `~/.agentguard/journal.jsonl`.

## Scoring V2 : l'entonnoir

| Filtre | Règle | Décision |
|---|---|---|
| Liste rouge | malware connu, paquet inexistant (nom halluciné), typosquatting, faille du catalogue **KEV** (CISA), version retirée | bloqué, sans calcul |
| Liste verte | top 2 000 des paquets, plus d'un an, aucune faille connue | autorisé, sans calcul |
| Zone grise | tout le reste | scoring sur 100 |

Dans la zone grise : vulnérabilités = **2 × CVSS** (gravité, 20 pts) + **10 × rang EPSS** (probabilité d'exploitation sous 30 jours, 10 pts).
Bloqué d'office : malware, hash invalide, faille KEV, EPSS ≥ 50 %. Jamais autorisé seul : faille connue, paquet de moins de 30 jours, analyse incomplète.
Sources gratuites et sans clé : OSV.dev, PyPI, npm, CISA KEV, FIRST EPSS (cache local 24 h).

## Liaison PC → site en ligne (optionnelle)

Le PC envoie chaque action dans une table Supabase (`supabase/schema.sql`) : insertion seule, aucune lecture directe.
Le site lit les actions d'un appareil avec la fonction `agentguard_lire(code)` (table isolée dans le schéma `agentguard`). Secrets Streamlit : `SUPABASE_URL`, `SUPABASE_CLE`
(clé publique), et optionnellement `AGENTGUARD_CODE`. Sans liaison, l'interface lancée sur le PC lit le journal local.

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
