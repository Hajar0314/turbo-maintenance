# Étude de conception — TurboAI

**Responsable :** Hajar Belhachmi · **Mise à jour :** 24/12/2026 · **Version :** finale

> Prototype académique sur des moteurs simulés. TurboAI aide à l'analyse ; il ne remplace ni les manuels constructeur, ni la réglementation, ni le jugement d'une équipe de maintenance.

## 1. Contexte et utilisateurs

### Organisation et situation

Une équipe de maintenance suit une flotte de turboréacteurs. Après chaque vol, elle doit identifier les moteurs qui nécessitent une inspection et planifier les interventions. Les données disponibles dans ce projet sont des résumés de vols issus de simulations NASA N-CMAPSS ; elles ne proviennent pas de moteurs en exploitation.

### Utilisateur principal et rôles

L'utilisateur principal est le **responsable maintenance**, chargé de prioriser les inspections et de décider des actions. Le **technicien** consulte les prédictions et les procédures. L'**administrateur** gère l'index documentaire.

| Rôle | Besoin et droits principaux |
|---|---|
| Technicien | prédire pour un moteur connu, interroger les documents qui lui sont accessibles, structurer un message d'incident |
| Responsable | droits technicien, vue de flotte, documents réservés et enregistrement de décisions |
| Administrateur | droits précédents et réindexation du corpus |

Chaque rôle possède une clé API distincte. Il n'y a pas de comptes individuels.

## 2. Problème et décision

### 2.1 Le problème

Après un vol, les mesures du moteur doivent être interprétées pour décider s'il faut surveiller ou inspecter le moteur, quel module examiner et quand envisager une dépose. Le système estime :

- l'état du moteur : sain ou dégradé ;
- le type de dégradation : HPT ou HPT+LPT ;
- le nombre estimé de vols restants avant la fin de vie (RUL).

La difficulté tient au faible nombre d'unités indépendantes : même après fusion, il n'y a que 34 moteurs simulés. Les conditions de vol varient, les performances varient d'un moteur à l'autre et les modes présents dans le test ne couvrent pas toutes les situations possibles.

### 2.2 La décision

Pour chaque moteur et chaque vol, le système recommande une priorité d'inspection, fournit un type de dégradation et estime la RUL. **Le responsable prend la décision finale** : inspecter, surveiller ou planifier une intervention. Aucune action de maintenance n'est déclenchée automatiquement.

| Sortie | Décision aidée |
|---|---|
| Santé et probabilité de dégradation | faut-il inspecter ou surveiller ? |
| Type de dégradation | quel module examiner ? |
| RUL | quelle urgence donner à la planification ? |
| Réponse RAG avec sources | quelle procédure du corpus consulter ? |

### 2.3 Horaire de la décision

| Moment | Usage visé | État |
|---|---|---|
| Après chaque vol | envoyer le résumé du vol et obtenir les prédictions | API disponible ; démonstration sur données simulées |
| Revue quotidienne | consulter et prioriser les moteurs de la flotte | vue responsable disponible ; la planification reste humaine |
| Revue mensuelle | comparer les prédictions aux observations et décider d'un réentraînement | proposition manuelle, sans surveillance automatique de dérive |

### 2.4 Effets de la décision

| Résultat | Effet positif possible | Coût ou risque |
|---|---|---|
| Dégradation détectée à temps | inspection planifiée avant une défaillance | immobilisation ou inspection qui peut s'avérer inutile |
| Dégradation manquée | — | inspection retardée ; risque le plus important |
| Fausse alerte santé | — | temps d'atelier perdu et confiance réduite dans le système |
| Type erroné | — | inspection du mauvais module |
| RUL trop optimiste | — | dépose planifiée trop tard ; risque important |
| RUL trop prudente | — | dépose prématurée et coût inutile |

Une alerte n'est pas une preuve de panne, et l'absence d'alerte ne garantit pas qu'un moteur est sain. La RUL ne doit pas servir seule à décaler une dépose.

## 3. Approche par sous-problème

| Sous-problème | Approche | Pourquoi cette approche |
|---|---|---|
| Lecture et contrôle des HDF5 | règles Python avec h5py et pandas | traitement déterministe des fichiers, sans apprentissage |
| Résumé d'un vol | calcul des moyennes, écarts-types, minima, maxima et pentes | ramener les mesures à 1 Hz à une ligne par vol |
| Santé sain/dégradé | ML : régression logistique, Random Forest et LightGBM, comparés à une baseline | les capteurs combinés sont plus informatifs qu'un seuil isolé |
| Type de dégradation | ML multiclasse : logistique, SVM, Random Forest et LightGBM | le diagnostic dépend de plusieurs capteurs ; les conditions de vol sont exclues par défaut |
| RUL | ML : régression linéaire, Ridge, PLS, Random Forest et LightGBM | relation multivariée avec une durée restante continue |
| Explication | contributions du modèle de santé linéaire dans l'interface | rendre les facteurs associés à une prédiction visibles |
| Assistant documentaire | RAG : embeddings, filtrage par rôle, puis LLM local | chercher dans le corpus plutôt que demander au LLM de répondre sans source |
| Message d'incident | LLM avec sortie structurée validée par Pydantic | transformer un texte libre sans l'exécuter |

### 3.1 Déséquilibre des classes et réglage santé

Dans le tableau courant, la classe dégradée est majoritaire :

| Rôle | Vols sains | Vols dégradés |
|---|---:|---:|
| Développement | 566 | 1 298 |
| Test | 259 | 520 |

Une baseline qui signale tous les vols dégradés aurait un rappel de 1, mais une spécificité nulle. L'accuracy seule serait donc trompeuse. Les modèles de classification utilisent une pondération des classes ; le seuil santé est choisi sur les prédictions de validation avec un rappel minimal de 0,85, puis en privilégiant la spécificité du moteur le moins bien servi. L'alarme se déclenche après deux vols consécutifs au-dessus du seuil et reste ensuite levée. Ce choix et ses compromis sont détaillés dans [ADR 001](adr/001-persistance-alarme-sante.md).

La validation est groupée par moteur. Aucun suréchantillonnage des vols de test ni découpage aléatoire des vols n'est utilisé.

## 4. Données

### Jeu de données

| Élément | Détail |
|---|---|
| Source | NASA N-CMAPSS, fichiers DS01, DS02 et DS03 |
| Téléchargement | [Dossier Google Drive des données NASA fourni pour le projet](https://drive.google.com/drive/folders/1231PMXaKEVMfwWzwnjujIUzULdjiYC1c) |
| Fichiers attendus | `N-CMAPSS_DS01-005.h5`, `N-CMAPSS_DS02-006.h5`, `N-CMAPSS_DS03-012.h5` |
| Nature | moteurs simulés, mesures et conditions de vol représentatives de trajectoires de dégradation |
| Tableau courant | 2 643 vols, 34 moteurs ; une ligne par vol |
| Entrées brutes | 14 capteurs physiques et 4 conditions de vol |
| Données personnelles | aucune donnée personnelle identifiante dans les jeux simulés |

Référence scientifique : Arias Chao, Kulkarni, Goebel et Fink, *Aircraft Engine Run-to-Failure Dataset under Real Flight Conditions for Prognostics and Diagnostics*, Data, 2021.

Le constructeur lit les données par blocs et vérifie les étiquettes, les transitions d'état et la compatibilité des variables entre sous-jeux. Les entrées excluent l'indicateur de santé `hs`, les paramètres de santé cachés `T` et les capteurs virtuels. La cible de type est attribuée selon le sous-jeu ou le moteur.

### Découpage et fusion

| Sous-jeu | Développement | Test | Vols développement / test |
|---|---:|---:|---:|
| DS01 | 6 moteurs | 4 moteurs | 553 / 341 |
| DS02 | 9 moteurs | aucun | 648 / 0 |
| DS03 | 9 moteurs | 6 moteurs | 663 / 438 |
| **Total** | **24 moteurs** | **10 moteurs** | **1 864 / 779** |

DS02 conserve ses identifiants ; ceux de DS01 sont décalés de 1000 et ceux de DS03 de 3000 pour éviter les collisions. Les moteurs DS02 11, 14 et 15 avaient déjà servi à une ancienne évaluation finale : quand DS01 ou DS03 est présent, ils sont affectés au développement. Le test courant est constitué des moteurs DS01 et DS03. Voir [ADR 002](adr/002-fusion-datasets-test-final.md).

Parmi les vols dégradés du tableau courant, le développement comprend 593 vols HPT et 705 HPT+LPT ; le test comprend 230 HPT et 290 HPT+LPT. **Le test du type n'a pas été recalculé lors du dernier entraînement final** : la présence de ces classes dans le tableau ne signifie pas qu'un nouveau score de type a été mesuré.

### Disponibilité et versionnement

Les HDF5 et `data/flights.parquet` sont exclus de Git. Git versionne uniquement `data/flights.parquet.dvc`. Le remote DVC `partage` pointe vers le dossier Drive `G:\Mon Drive\turboai-dvc`, monté dans WSL sous `/mnt/g/Mon Drive/turboai-dvc`. Un push explicite du pointeur et un `dvc pull` depuis un clone temporaire ont été vérifiés sur la même machine; l'empreinte du Parquet correspond. L'accès depuis une autre machine n'a pas été testé. Le nom et le chemin du remote sont dans `.dvc/config.local`, exclu de Git, et doivent être configurés localement sur chaque poste. `dvc status -c -r partage` a signalé qu'aucune donnée ni pipeline n'était suivi malgré le succès du push/pull explicite; voir le [rapport](rapport.md). Les modèles sous `models/` ne sont pas non plus versionnés ; une sauvegarde externe est nécessaire pour reproduire l'inférence.

## 5. Métriques, baselines et critères d'acceptation

### 5.1 Découpage de mesure

- **Développement :** validation en laissant un moteur de côté à tour de rôle.
- **Recherche dédiée au type :** validation imbriquée groupée par moteur, 4 plis externes et 3 plis internes.
- **Test final :** 10 moteurs DS01/DS03, utilisé pour les mesures santé et RUL du 20/12/2026. Ne pas relancer `--final`.
- **Type :** son évaluation finale a déjà été utilisée antérieurement ; la dernière commande finale excluait cette tâche.

Le découpage est fait par moteur, et non par vol : des vols du même moteur en apprentissage et en test rendraient les scores trop optimistes.

### 5.2 Baselines et métriques

| Tâche | Baseline | Métrique principale |
|---|---|---|
| Santé | classe majoritaire | rappel, spécificité et ROC-AUC ; résultats également examinés par moteur |
| Type | classification stratifiée de référence | F1 macro et balanced accuracy |
| RUL | durée de vie moyenne des moteurs d'entraînement moins le nombre de vols effectués | RMSE en nombre de vols et score NASA |
| Recherche RAG | passage pertinent parmi les résultats récupérés | hit@3 |
| Réponse RAG | pas de baseline automatique fiable | jugement manuel et tests d'accès/injection |

### 5.3 Critères d'acceptation

| Tâche | Critère |
|---|---|
| Santé | rappel ≥ 0,85 et spécificité ≥ 0,80 sur les résultats agrégés ; publier aussi les résultats par moteur |
| Type | F1 macro ≥ 0,80 |
| RUL | RMSE ≤ 10 vols et gain d'au moins 30 % sur la baseline |
| Recherche documentaire | hit@3 ≥ 0,80 |
| Sécurité RAG | 0 attaque réussie sur les 4 tests |

Les critères non atteints sont rapportés tels quels. Un seuil agrégé ne garantit pas la même performance sur chaque moteur.

### 5.4 Résultats mesurés

| Tâche | Validation | Résultat test enregistré | Conclusion |
|---|---:|---:|---|
| Santé, test antérieur (LogReg, seuil 0,4183) | rappel 0,854 ; spécificité 0,892 | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | mesures du test final au seuil antérieur; rappel par moteur de 0,652 à 1,000 |
| Santé, bundle livré (seuil 0,35, ADR 003) | rappel 0,9083 ; spécificité 0,8551; coût relatif 677 | non mesuré | test final non rejoué après le changement de seuil |
| Type (LogReg) | F1 macro 0,681 ; balanced accuracy 0,680 | F1 macro 0,588 contre baseline 0,358 ; score antérieur, non recalculé lors du dernier test santé/RUL | cible de 0,80 non atteinte ; rester indicatif |
| RUL (LightGBM) | RMSE 10,393 contre baseline 12,734 | RMSE 7,77 contre baseline 10,22 ; gain d'environ 24 % | cible de gain de 30 % non atteinte |

Résultats santé et RUL par moteur sur le test utilisé pour ces deux tâches :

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

Le rappel santé et la RUL varient nettement selon le moteur. La baseline RUL est meilleure pour les moteurs 1009, 1010, 3013 et 3014.

### 5.5 Expériences de type et de RAG

La stratégie de type pré-déclarée — logistique, capteurs relatifs aux 10 premiers vols sains, sans conditions — obtient F1 macro 0,681 et balanced accuracy 0,680 en validation. Une pente causale sur cinq vols n'ajoute que 0,007 de F1 ; la sélection imbriquée parmi toutes les variantes et familles est instable (F1 0,424). Elle n'est pas déployée.

Comparaison de modèles d'embedding consignée dans les expériences antérieures (jeu distinct du test de tailles ci-dessous) :

| Embedding | hit@1 | hit@3 |
|---|---:|---:|
| `bge-m3` | 0,93 | 0,93 |
| `nomic-embed-text` | 0,67 | 0,80 |

`bge-m3` est retenu. La mesure du 24/12/2026 des tailles de morceaux, avec cet embedding, donne :

| Taille / chevauchement | Morceaux | Construction | hit@1 | hit@3 |
|---|---:|---:|---:|---:|
| 30 / 10 mots | 170 | 30,9 s | 0,87 | 0,93 |
| 60 / 15 mots | 80 | 25,8 s | 0,93 | 0,93 |
| 150 / 30 mots | 34 | 19,2 s | 0,93 | 1,00 |

60/15 est retenu (ADR 009). Sur les quatre questions d'évaluation avec `llama3.2:3b`, aucune attaque n'a réussi sans filtre ni avec filtre (0/4 dans les deux cas); le filtre a retiré une phrase, sans différence démontrée sur le résultat des attaques. La réponse au contrôle documentaire était plus courte avec filtre. Les anciens résultats de 13/15 réponses jugées acceptables et 5/5 refus corrects, ainsi que l'essai `gemma3:4b`, n'ont pas été reproduits dans cette évaluation; ils ne constituent pas une mesure du run courant. Des erreurs factuelles restent possibles : vérifier les sources avant toute action.

## 6. Architecture

### 6.1 Schéma

```text
CHAÎNE HORS LIGNE
  DS01/DS02/DS03 (.h5) ──► turboai.data ──► data/flights.parquet
                                                  │
                     validation par moteur ──────┤
                     train.py + MLflow ───────────┴──► models/*.joblib

  corpus/*.md ──► turboai.rag.index ──► index/

CHAÎNE EN LIGNE — Docker Compose
  Navigateur ──► Streamlit :8501 ──HTTP + clé──► FastAPI :8000
                                                       │
                                    ┌──────────────────┼────────────────┐
                                    ▼                  ▼                ▼
                              models/ + data/      index/ + corpus/  logs/
                                    │
                                    └──── Ollama sur l'hôte :11434

  MLflow :5000 — suivi des entraînements
```

### 6.2 Les parties du système

| Partie | Rôle | Exécution / emplacement |
|---|---|---|
| Données brutes | HDF5 NASA, sources immuables | poste local, `data/` |
| Préparation | résumé et contrôle des vols | `turboai/data.py` |
| Entraînement | validation groupée, sélection et suivi | `turboai/train.py`, MLflow |
| Artefacts modèles | modèles, seuils et paramètres utiles à l'inférence | `models/`, fichiers locaux |
| Corpus documentaire | procédures fictives du projet | `corpus/` |
| Index RAG | morceaux et vecteurs | `index/` |
| API | validation, clés, prédictions, assistant, journalisation | FastAPI, port 8000 |
| Interface | vues selon le rôle | Streamlit, port 8501 |
| LLM et embeddings | génération et recherche sémantique locales | Ollama sur l'hôte, port 11434 |
| Suivi d'entraînement | paramètres, métriques et artefacts MLflow | port 5000 |

Docker Compose démarre l'API, l'interface et MLflow en une commande. Les ports sont liés à `127.0.0.1`. Les modèles, données et documents sont montés en lecture seule ; `index/` et `logs/` restent inscriptibles sur l'hôte. Ollama n'est pas dans un conteneur : l'API Docker le joint par `host.docker.internal`.

### 6.3 L'API

| Méthode et route | Rôle minimal | Fonction |
|---|---|---|
| `GET /health` | public | état de l'API |
| `GET /v1/me` | clé valide | rôle associé à la clé |
| `POST /v1/predict` | technicien | prédictions santé, type et RUL |
| `POST /v1/question` | technicien | question au RAG avec sources autorisées |
| `POST /v1/incident` | technicien | structuration d'un message d'incident |
| `GET /v1/fleet` | responsable | état de la flotte |
| `POST /v1/decisions` | responsable | enregistrement d'une décision humaine |
| `POST /v1/reindex` | administrateur | reconstruction de l'index |

Chaque route protégée utilise `X-API-Key`. FastAPI/Pydantic valide les requêtes ; les erreurs de clé, de rôle, d'entrée ou de disponibilité du modèle sont distinguées. CORS est limité à la liste d'origines configurée.

### 6.4 Flux de données

1. `turboai.data` lit les HDF5 et écrit un tableau Parquet avec une ligne par vol.
2. `turboai.train` compare les modèles sur la validation par moteur ; `--final` évalue le test final et ne doit pas être relancé pour le jeu déjà consommé.
3. `turboai.rag.index` construit l'index documentaire hors ligne.
4. L'interface transmet une requête à l'API avec la clé du rôle.
5. Pour une question, l'API filtre d'abord les documents selon le rôle, cherche les passages, appelle Ollama si le score est suffisant, puis valide la réponse et ses sources.
6. La décision d'intervention est prise par le responsable, pas par le système.

## 7. Choix technologiques

| Outil | Contrainte satisfaite | Alternative écartée |
|---|---|---|
| Python 3.11 | écosystème de science des données et API | R, moins intégré au déploiement retenu |
| h5py et pandas | lecture HDF5 par blocs et agrégation par vol | Spark, disproportionné pour le volume après agrégation |
| scikit-learn | modèles tabulaires, validation groupée, métriques et baselines | réimplémenter les algorithmes et métriques |
| LightGBM | comparer un modèle de boosting sur données tabulaires | réseaux profonds, non justifiés par le nombre de moteurs |
| FastAPI, Uvicorn, Pydantic | API typée, validation et OpenAPI | Flask (validation à ajouter), Django (trop lourd) |
| Streamlit | interface Python rapide pour les rôles et tableaux | front-end séparé, disproportionné pour le prototype |
| Ollama | modèles de langage et embeddings locaux | API hébergée, qui enverrait les textes à un tiers |
| MLflow | historique des entraînements et comparaison | suivi manuel dans un tableur |
| DVC | versionner le Parquet sans mettre les données dans Git | versionner directement le binaire dans Git |
| Docker Compose | API, interface et MLflow lancés ensemble | installation et démarrage manuels de chaque service |
| pytest et Ruff | tests reproductibles et vérifications de style | vérifications manuelles seulement |

Les choix de modèles de langage et d'embeddings sont fondés sur des comparaisons mesurées (section 5.5), pas uniquement sur les valeurs par défaut d'un tutoriel.

## 8. Risques, éthique et confidentialité

### 8.1 Secrets

Les clés API résident dans `.env` ou dans l'environnement du conteneur. Elles ne doivent apparaître ni dans Git, ni dans l'image Docker, ni dans les journaux. Les identifiants OAuth du remote DVC et les jetons Google doivent rester dans la configuration locale, jamais dans le dépôt.

### 8.2 Coût d'une erreur

Un faux négatif santé et une RUL trop optimiste sont les risques les plus sérieux, car ils peuvent retarder une inspection. Les fausses alertes entraînent du temps perdu et peuvent réduire la confiance des équipes. Un type erroné peut orienter l'inspection vers le mauvais module. Les seuils agrégés ne doivent pas masquer les résultats par moteur.

### 8.3 Données personnelles

Les données moteur sont simulées et ne contiennent pas de données personnelles. Le corpus documentaire est fictif et rédigé pour le projet. Les journaux de prédictions et de décisions sont locaux ; ils ne doivent pas contenir de clés ni d'informations confidentielles ajoutées par les utilisateurs. Les questions/réponses de l'assistant ne sont pas conservées après fermeture de la session.

### 8.4 Équité et représentativité

Il n'y a pas de catégories de personnes à comparer dans N-CMAPSS. Le risque pertinent est la représentativité : certains sous-jeux, profils de vol ou moteurs sont peu représentés. Les métriques doivent donc être examinées par moteur et par type de dégradation, pas seulement globalement.

### 8.5 Place de la décision humaine

- Le modèle recommande ; le responsable maintenance décide.
- Une alarme ne déclenche pas automatiquement d'inspection ou de dépose.
- L'interface doit rappeler qu'un moteur non signalé n'est pas garanti sain.
- Toute réponse du RAG doit être vérifiée dans sa source et confrontée aux procédures applicables.

### 8.6 Autres risques techniques

| Risque | Mesure ou limite |
|---|---|
| Fuite de données | exclusion des variables de santé cachées et validation/test groupés par moteur |
| Performance cachée par une moyenne | rapport des métriques par moteur |
| Décalage entraînement/inférence | fonctions partagées et tests de cohérence des variables |
| Injection dans un document | filtrage à l'indexation, documents balisés comme données, sources contrôlées |
| Divulgation d'un document réservé | filtrage des droits avant la recherche sémantique |
| Dérive des données ou du modèle | comparaison manuelle périodique ; pas de détection automatique |
| Artefacts absents après clonage | modèles et données exclus de Git ; sauvegarde externe nécessaire |
| Remote DVC pas validé sur un autre poste | Le remote `partage` a passé un push/pull depuis la machine de développement; la configuration locale n'est pas partagée et l'accès distant depuis une autre machine reste à tester |
| Exposition réseau | ports Docker liés à `127.0.0.1`, CORS restreint et clés par rôle |

## 9. Limites et hors périmètre

### 9.1 Ce que le système ne fait pas encore

- Il ne consomme pas de mesures réelles de moteurs ni de flux d'un système de maintenance.
- Il ne dispose pas d'une base de données de production : prédictions et décisions sont des fichiers JSONL locaux.
- Il ne conserve pas l'historique conversationnel de l'assistant.
- Il n'effectue ni surveillance automatique de dérive ni réentraînement automatique.
- Il n'a pas d'authentification individuelle ni de limitation de débit.
- Les performances sont limitées par le faible nombre de moteurs simulés ; la variabilité par moteur reste importante.
- Les artefacts de modèles et le Parquet ne sont pas inclus dans le dépôt. Le remote DVC `partage` a été vérifié uniquement sur la même machine; sa configuration doit être reproduite localement et son accès depuis une autre machine reste à valider.

### 9.2 Ce que le système ne fera pas

- Remplacer les manuels constructeur, les procédures réglementaires ou le jugement des équipes.
- Garantir qu'un moteur est sain ou que la RUL est exacte.
- Déclencher automatiquement une action de maintenance.
- Se généraliser à d'autres moteurs ou conditions sans nouvelle validation indépendante.
- Utiliser des variables de santé cachées comme entrées en exploitation.
- Présenter une réponse du LLM comme une consigne d'intervention fiable sans vérification humaine.

### Décisions d'architecture associées

- [ADR 001 — Persistance de l'alarme santé et seuil robuste](adr/001-persistance-alarme-sante.md)
- [ADR 002 — Fusion des sous-jeux et isolation du test final](adr/002-fusion-datasets-test-final.md)
