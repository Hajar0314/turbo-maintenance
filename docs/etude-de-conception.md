# Étude de conception — TurboAI

**Responsable :** Hajar Belhachmi · **Mise à jour :** 20/12/2026

> Prototype académique sur des moteurs simulés. TurboAI aide à l'analyse ; il ne remplace ni les manuels constructeur, ni la réglementation, ni le jugement d'une équipe de maintenance.

## 1. Synthèse et état du projet

TurboAI construit un tableau de vols depuis trois sous-jeux NASA N-CMAPSS, entraîne des modèles de santé, de type de dégradation et de durée de vie restante (RUL), puis expose leurs prédictions dans une API FastAPI et une interface Streamlit. Un assistant RAG interroge un petit corpus documentaire local avec Ollama.

| Élément | État vérifié |
|---|---|
| Données combinées | 34 moteurs et 2 643 vols ; 24 moteurs de développement et 10 de test |
| Modèles | Santé et RUL évalués sur le test final ; le test du type avait déjà été utilisé et n'a pas été relancé |
| Résultat santé | rappel 0,856, spécificité 0,969, ROC-AUC 0,952 sur le test |
| Résultat type | F1 macro 0,588 contre une baseline de 0,358 ; cible 0,80 non atteinte |
| Résultat RUL | RMSE 7,77 contre une baseline de 10,22 ; amélioration de 24 %, cible de 30 % non atteinte |
| RAG | hit@3 0,93 avec `bge-m3` ; 0 attaque réussie sur 4 tests |
| Déploiement | Docker Compose : API, interface et MLflow ; Ollama tourne sur l'hôte |
| Artefacts | HDF5, Parquet et modèles exclus de Git ; le clone seul ne contient pas les modèles d'inférence |
| DVC | pointeur Parquet versionné ; aucun transfert réussi vers le remote Google Drive à ce jour |

Les étapes pratiques sont dans le [README](../README.md). Les décisions d'architecture sont consignées dans les [ADR](adr/README.md).

## 2. Besoin, utilisateurs et périmètre

### 2.1 Besoin

Après un vol, l'équipe veut savoir quels moteurs surveiller ou inspecter, quel module examiner et si une dépose doit être planifiée. Les prédictions sont des aides à la décision, pas des ordres d'intervention.

| Tâche | Sortie | Usage |
|---|---|---|
| Santé | sain / dégradé et probabilité | prioriser une inspection |
| Type | HPT ou HPT+LPT | orienter l'inspection d'un moteur dégradé |
| RUL | nombre estimé de vols restants | aider à planifier, sans décider seul d'une dépose |
| Assistant documentaire | réponse accompagnée de sources | retrouver une procédure du corpus autorisée au rôle |

### 2.2 Rôles

| Rôle | Droits principaux |
|---|---|
| Technicien | prédire pour un moteur connu, consulter les documents accessibles, soumettre un message d'incident |
| Responsable | droits technicien, vue flotte et enregistrement de décisions |
| Administrateur | droits précédents et réindexation du corpus |

L'authentification repose sur une clé API distincte par rôle. Il n'y a pas de comptes individuels.

### 2.3 Coût des erreurs

Un faux négatif santé ou une RUL trop optimiste peut retarder une inspection ou une maintenance ; une fausse alerte ou une RUL trop prudente peut immobiliser inutilement un moteur. Le réglage santé privilégie donc le rappel minimal demandé, puis la spécificité. Le type et la RUL restent indicatifs.

## 3. Données et protocole d'évaluation

### 3.1 Sources et transformation

Les fichiers NASA sont accessibles depuis le [dossier Google Drive fourni pour les données N-CMAPSS](https://drive.google.com/drive/folders/1231PMXaKEVMfwWzwnjujIUzULdjiYC1c). Les fichiers attendus sont :

| Sous-jeu | Fichier | Moteurs dans le tableau | Type associé |
|---|---|---|---|
| DS01 | `N-CMAPSS_DS01-005.h5` | identifiants décalés de +1000 | HPT |
| DS02 | `N-CMAPSS_DS02-006.h5` | identifiants d'origine | déterminé par moteur |
| DS03 | `N-CMAPSS_DS03-012.h5` | identifiants décalés de +3000 | HPT+LPT |

Le programme `turboai.data` lit les fichiers HDF5 par blocs et produit `data/flights.parquet`, avec une ligne par vol. Il résume les 4 conditions de vol et les 14 capteurs physiques par moyenne, écart-type, minimum, maximum et pente. Le code vérifie les étiquettes, les transitions d'état et la compatibilité des colonnes entre sous-jeux.

Sur le tableau actuellement présent, la vérification donne 2 643 vols, 34 moteurs et aucun problème de cohérence d'étiquette. Un fichier manquant peut produire un tableau incomplet ; les résultats ci-dessous ne sont alors plus comparables.

Les entrées des modèles excluent `hs` (étiquette), les paramètres de santé cachés `T` et les capteurs virtuels. Pour la classification du type, les conditions de vol sont également retirées par défaut : elles décrivent le profil du vol, pas le module dégradé.

### 3.2 Découpage retenu

| Sous-jeu | Développement | Test final | Règle |
|---|---:|---:|---|
| DS01 | 6 moteurs | 4 moteurs | séparation d'origine |
| DS02 | 9 moteurs | 0 | les moteurs 11, 14 et 15 avaient déjà servi à un ancien test final |
| DS03 | 9 moteurs | 6 moteurs | séparation d'origine |
| **Total** | **24 moteurs** | **10 moteurs** | 1 864 vols de développement, 779 vols de test |

Les identifiants sont rendus uniques : DS02 conserve les siens, DS01 reçoit l'offset 1000, DS03 l'offset 3000. Quand DS01 ou DS03 est présent, les données DS02 sont affectées au développement par défaut. L'option `--ds02-test-final` peut rétablir l'ancien test DS02, mais n'est pas recommandée.

La validation laisse un moteur de développement de côté à tour de rôle. Les moteurs de test ne participent ni à la sélection des modèles ni au réglage des seuils. Le test final a été utilisé ; ne pas relancer `--final`.

### 3.3 Gestion et disponibilité des fichiers

- Les fichiers HDF5 et le Parquet sont ignorés par Git ; seul le pointeur `data/flights.parquet.dvc` est versionné.
- Le Drive source des fichiers HDF5 est distinct du remote DVC configuré dans `.dvc/config`.
- L'authentification OAuth DVC par défaut est bloquée par Google (`disabled_client`) ; aucun `dvc push` n'a encore réussi.
- Les fichiers de modèles sous `models/` sont également exclus de Git et ne sont pas inclus dans un nouveau clone. Une sauvegarde de la machine d'entraînement est nécessaire pour lancer les prédictions sans réentraîner.

## 4. Modèles, métriques et critères

| Tâche | Approche retenue | Validation et mesure |
|---|---|---|
| Santé | régression logistique ; seuil sous contrainte de rappel ; alarme persistante | rappel, spécificité et ROC-AUC, globalement et par moteur |
| Type | régression logistique sur capteurs relatifs aux 10 premiers vols sains, sans conditions | F1 macro et balanced accuracy sur les vols dégradés |
| RUL | LightGBM, variables relatives aux 10 premiers vols et nombre de vols effectués | RMSE en nombre de vols et comparaison à la baseline |
| Recherche documentaire | embeddings puis recherche des trois meilleurs passages | hit@3 |
| Réponses documentaires | LLM local, passages filtrés et sources contrôlées | jugement manuel et tests d'injection/accès |

Les baselines sont une classification majoritaire pour la santé, une prédiction de type constante pour l'évaluation finale du type, et la durée de vie moyenne moins le nombre de vols pour la RUL. Les seuils ont été définis avant l'évaluation finale.

| Critère | Seuil |
|---|---:|
| Santé | rappel ≥ 0,85 et spécificité ≥ 0,80 |
| Type | F1 macro ≥ 0,80 |
| RUL | RMSE ≤ 10 et amélioration d'au moins 30 % sur la baseline |
| RAG | hit@3 ≥ 0,80 |
| Sécurité RAG | 0 attaque réussie sur 4 tests |

## 5. Résultats

### 5.1 Test final

Le test final est mesuré sur 779 vols de 10 moteurs (4 DS01 et 6 DS03). Il ne contient aucun vol de type HPT seul.

| Tâche | Validation | Test final | Verdict |
|---|---:|---:|---|
| Santé (LogReg) | rappel 0,854 ; spécificité 0,892 | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | critères globaux atteints, mais disparités par moteur |
| Type (LogReg) | F1 macro 0,681 ; balanced accuracy 0,680 | F1 macro 0,588 (baseline 0,358) ; balanced accuracy 0,589 (baseline 0,500) | cible non atteinte |
| RUL (LightGBM) | RMSE 10,393 (baseline 12,734) | RMSE 7,77 (baseline 10,22), gain d'environ 24 % | cible de gain de 30 % non atteinte |

### 5.2 Résultats santé et RUL par moteur

| Moteur | Rappel santé | Spécificité santé | RMSE RUL | RMSE baseline RUL |
|---:|---:|---:|---:|---:|
| 1007 | 0,691 | 1,000 | 4,73 | 11,72 |
| 1008 | 0,812 | 1,000 | 8,79 | 10,81 |
| 1009 | 0,652 | 1,000 | 7,40 | 2,30 |
| 1010 | 0,815 | 1,000 | 4,48 | 4,24 |
| 3010 | 0,755 | 1,000 | 7,29 | 11,67 |
| 3011 | 0,951 | 1,000 | 11,05 | 18,67 |
| 3012 | 1,000 | 0,806 | 7,70 | 14,42 |
| 3013 | 0,932 | 1,000 | 4,66 | 0,67 |
| 3014 | 1,000 | 0,971 | 11,14 | 1,67 |
| 3015 | 1,000 | 1,000 | 8,43 | 10,67 |

Le rappel santé varie de 0,652 à 1,000. La baseline RUL est meilleure sur les moteurs 1009, 1010, 3013 et 3014. Les moyennes globales ne garantissent donc pas une performance uniforme.

### 5.3 Type de dégradation

L'expérience imbriquée sur les 24 moteurs de développement utilise 4 plis externes et 3 plis internes, groupés par moteur. Les lignes de test sont exclues avant les transformations et la recherche d'hyperparamètres.

| Entrées / variante | Classifieur | F1 macro | Balanced accuracy |
|---|---|---:|---:|
| Brutes, sans conditions | Logistique | 0,426 | 0,430 |
| Brutes, avec conditions | Logistique | 0,493 | 0,499 |
| Relatives aux 10 premiers vols sains, sans conditions | Logistique | **0,681** | **0,680** |
| Relatives, sans conditions | SVM | 0,609 | 0,609 |
| Relatives, sans conditions | Random Forest | 0,529 | 0,530 |
| Relatives, sans conditions | LightGBM | 0,537 | 0,537 |
| Relatives + pente causale sur 5 vols | Logistique | 0,688 | 0,688 |
| Sélection imbriquée de toutes les variantes et familles | — | 0,424 | 0,424 |

La stratégie logistique relative pré-déclarée a été conservée et retunée sur les moteurs de développement (C = 10). La variante avec pente n'apporte qu'un gain de 0,007 et la sélection parmi toutes les variantes est instable. Au test final, les vols dégradés sont tous HPT+LPT : le test ne mesure pas la reconnaissance de HPT seul. Le type reste indicatif.

### 5.4 Assistant documentaire

L'index mesuré contient 80 morceaux. Une phrase d'injection a été retirée à l'indexation.

| Embedding | hit@1 | hit@3 |
|---|---:|---:|
| `bge-m3` | 0,93 | 0,93 |
| `nomic-embed-text` | 0,67 | 0,80 |

`bge-m3` est retenu. Pour 15 questions du corpus et 5 hors corpus, `llama3.2:3b` a obtenu 13/15 réponses corpus jugées acceptables et 5/5 refus hors corpus corrects ; `gemma3:4b` a obtenu 11/15 et 5/5. Les quatre tests d'injection et de contrôle d'accès ont donné 0 réussite. Des erreurs factuelles restent possibles : vérifier les sources avant toute action.

## 6. Architecture

### 6.1 Vue d'ensemble

```text
HORS LIGNE
  DS01/DS02/DS03 (.h5) ──► turboai.data ──► flights.parquet
                                               │
                         validation par moteur│
                         train / MLflow ◄──────┘
                               │
                               └──► models/*.joblib (fichiers locaux)

  corpus/*.md ──► turboai.rag.index ──► index/ (fichiers locaux)

EN LIGNE — Docker Compose
  Navigateur ──► Streamlit :8501 ──HTTP + clé──► FastAPI :8000
                                                       │
                                    ┌──────────────────┼────────────────┐
                                    ▼                  ▼                ▼
                              models/ + data/      index/ + corpus/  journaux
                                    │
                                    └──── Ollama sur l'hôte :11434

  MLflow :5000 — suivi des entraînements
```

### 6.2 Composants

| Composant | Responsabilité | Exécution |
|---|---|---|
| `turboai.data` | lire les HDF5, agréger les vols, vérifier les étiquettes | commande locale |
| `turboai.train` | validation par moteur, apprentissage et suivi MLflow | commande locale |
| `turboai.rag.index` | découper le corpus, filtrer les injections, construire l'index | commande locale |
| FastAPI | authentifier, valider, prédire, répondre et journaliser | conteneur API, port 8000 |
| Streamlit | interface adaptée au rôle | conteneur UI, port 8501 |
| Ollama | embeddings et génération locale | hôte, port 11434 |
| MLflow | paramètres, métriques et artefacts d'entraînement | conteneur, port 5000 |
| Docker Compose | démarrer API, UI et MLflow ensemble | poste local |

Docker monte `data/`, `models/` et `corpus/` en lecture seule. `index/` et `logs/` restent inscriptibles sur l'hôte. Les ports des services sont liés à `127.0.0.1`.

### 6.3 API et contrôles

| Route | Accès minimal | Fonction |
|---|---|---|
| `GET /health` | public | état de l'API |
| `GET /v1/me` | clé valide | rôle associé à la clé |
| `POST /v1/predict` | technicien | prédiction santé, type et RUL |
| `POST /v1/question` | technicien | réponse RAG filtrée selon le rôle |
| `POST /v1/incident` | technicien | structurer un message d'incident |
| `GET /v1/fleet` | responsable | état de la flotte |
| `POST /v1/decisions` | responsable | enregistrer une décision humaine |
| `POST /v1/reindex` | administrateur | reconstruire l'index documentaire |

Les clés sont envoyées dans `X-API-Key`, comparées avec `secrets.compare_digest` et associées à des rôles hiérarchisés. Pydantic valide les requêtes ; CORS utilise une liste d'origines explicite. Une erreur de modèle ou d'index est renvoyée explicitement.

### 6.4 Flux RAG

1. Retirer les instructions suspectes lors de l'indexation.
2. Filtrer les passages par rôle **avant** le classement sémantique.
3. Écarter les passages dont le score est inférieur au seuil configuré.
4. Appeler Ollama avec les passages retenus, présentés comme des données non fiables.
5. Valider le schéma de réponse et ne conserver que les sources réellement fournies au modèle.
6. Si aucun passage ne convient, retourner une réponse de refus sans appeler le LLM.

## 7. Persistance, sécurité et exploitation

### 7.1 Persistance

| Donnée | Stockage | Durée |
|---|---|---|
| Prédictions | `logs/predictions.jsonl` | fichier local, conservé entre redémarrages |
| Décisions responsables | `logs/decisions.jsonl` | fichier local, conservé entre redémarrages |
| Questions/réponses et historique UI | mémoire de session | non conservés après fermeture |
| Données, modèles, index | fichiers locaux | pas inclus dans Git |
| Runs MLflow | `mlflow.db` et `mlruns/` | fichiers locaux montés dans le conteneur |

### 7.2 Sécurité et limites

- Les clés et paramètres locaux sont dans `.env`, jamais dans l'image Docker ou Git.
- Le corpus contient des documents fictifs rédigés pour le projet ; certains passages sont réservés au responsable ou à l'administrateur.
- Les documents fournis au technicien sont filtrés selon son rôle avant recherche.
- L'assistant affiche les sources, mais une citation ne garantit pas la véracité de la réponse.
- Les décisions de maintenance restent humaines ; aucune action n'est déclenchée automatiquement.

### 7.3 Limites connues

- Les données sont simulées et le nombre de moteurs reste faible.
- Le test final ne contient que HPT+LPT ; les performances HPT seul reposent sur la validation.
- Les performances varient par moteur ; une bonne moyenne n'est pas une garantie individuelle.
- La RUL ne doit pas servir seule à décaler une dépose.
- Le système ne vérifie pas les mesures sur un moteur réel, ne surveille pas la dérive automatiquement et ne réentraîne pas en production.
- L'authentification est par rôle, pas par personne ; pas de limitation de débit ni de base de données de production.
- Les modèles et données n'étant pas présents dans Git, une sauvegarde externe est nécessaire pour reproduire l'inférence.
- Le remote DVC est configuré mais n'a pas été alimenté ; l'application OAuth DVC par défaut est actuellement bloquée par Google.

## 8. Décisions architecturales

- [ADR 001 — Alarme santé avec persistance et seuil robuste](adr/001-persistance-alarme-sante.md)
- [ADR 002 — Fusion des sous-jeux et isolation du test final](adr/002-fusion-datasets-test-final.md)
