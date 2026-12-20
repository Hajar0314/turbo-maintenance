# Étude de conception : TurboAI

**Réalisé par :** Hajar Belhachmi · **Version :** finale · **Date :** 17/12/2026

> Prototype académique de maintenance prédictive de turboréacteurs. Les données sont simulées. Le système aide à la décision ; il ne remplace ni les manuels constructeur ni le jugement de l'équipe de maintenance.

---

## 1. Contexte et utilisateurs

**Situation.** Un atelier de maintenance suit une flotte de turboréacteurs. Après chaque vol, l'équipe doit décider quels moteurs inspecter et quand planifier une dépose. Aujourd'hui, ces décisions reposent sur des seuils fixes et sur la lecture manuelle des mesures.

**Utilisateurs.**

| Rôle | Besoin | Droits |
|---|---|---|
| **Technicien** (utilisateur principal) | savoir si un moteur est dégradé, quel module inspecter, et retrouver la bonne procédure | diagnostic d'un moteur, questions sur les procédures ouvertes, saisie d'un message d'incident |
| **Responsable maintenance** | prioriser les interventions et planifier les déposes | droits du technicien, vue de toute la flotte, enregistrement de ses décisions, documents réservés |
| **Administrateur** | exploiter le système | tout ce qui précède, plus la réindexation des documents et la gestion des clés |

---

## 2. Problème et décision

### 2.1 Le problème

Une dégradation détectée trop tard peut conduire à une panne en service. Une inspection trop précoce immobilise un moteur pour rien. Il faut donc, pour chaque vol, estimer **l'état du moteur, le type de dégradation et le nombre de vols restants**.

Ce qui rend le problème difficile :

- les données sont des séries de mesures à 1 Hz, très volumineuses, avec des conditions de vol variables ;
- il n'y a que **9 moteurs**, donc très peu d'unités indépendantes ;
- les moteurs de test ne couvrent pas tous les cas de dégradation (voir section 4) ;
- les conditions de vol varient d'un moteur à l'autre, ce qui peut gêner la généralisation aux moteurs de test.

### 2.2 La décision

Après chaque vol, pour chaque moteur : **surveiller, inspecter, ou planifier la dépose**. Le modèle recommande ; le responsable décide.

| Sous-problème | Sortie | Aide à la décision |
|---|---|---|
| Santé | sain ou dégradé | faut-il inspecter ? |
| Type de dégradation (si dégradé) | HPT seule, ou HPT + LPT | quel module inspecter ? |
| Durée restante (RUL) | nombre de vols avant la fin de vie | quand planifier la dépose ? |

### 2.3 Horaire de la décision

| Moment | Ce qui se passe | Pourquoi |
|---|---|---|
| Après chaque vol | le système reçoit le résumé du vol et renvoie santé, type et RUL en quelques secondes | l'information est disponible dès l'atterrissage |
| Chaque matin | le responsable revoit la liste des moteurs signalés, classés par urgence | les interventions se planifient en heures ouvrées |
| Chaque mois | comparaison des prévisions et de ce qui a été observé, décision de réentraîner ou non | un modèle peut se dégrader quand les conditions d'utilisation changent |

### 2.4 Coût d'une erreur, et pour qui

| Erreur | Qui en subit le coût | Conséquence | Gravité |
|---|---|---|---|
| Dégradation manquée (faux négatif) | la compagnie, les passagers | panne non anticipée | **élevée** |
| Fausse alerte (faux positif) | l'atelier | inspection et immobilisation inutiles | modérée |
| RUL surestimée | la compagnie | maintenance planifiée trop tard | **élevée** |
| RUL sous-estimée | l'atelier | pièce déposée trop tôt, coût inutile | modérée |
| Mauvais type de dégradation | l'atelier | mauvais module inspecté, temps perdu | modérée |

**Équilibre retenu :** on privilégie le **rappel** de la classe « dégradé » (contrainte : rappel ≥ 0,85), puis on cherche la **spécificité** la plus haute possible (ne pas signaler les vols sains), et on pénalise davantage les RUL trop optimistes que trop prudentes.

---

## 3. Approche par sous-problème

| Sous-problème | Approche | Pourquoi pas plus simple |
|---|---|---|
| Lecture et nettoyage des données | règles (Python, h5py, pandas) | déterministe, pas d'apprentissage |
| Résumé par vol (moyenne, écart-type, min, max, pente de chaque capteur) | calculs | construit les variables avant tout apprentissage |
| Santé : sain ou dégradé | ML : régression logistique, Random Forest et LightGBM, comparés à une baseline « classe majoritaire » | un seuil fixe sur un capteur ignore les conditions de vol |
| Type de dégradation | ML : mêmes modèles, multiclasse | le type se lit dans la combinaison de plusieurs capteurs |
| Durée restante (RUL) | ML : régression linéaire, Ridge, Random Forest et LightGBM, comparés à une baseline « durée de vie moyenne − vols effectués » ; CNN 1D non réalisé | la dégradation est non linéaire et dépend de plusieurs capteurs |
| Explicabilité | contributions exactes du modèle de santé linéaire (coefficient × valeur standardisée, équivalent des valeurs SHAP d'un modèle linéaire), calculées par l'interface | le responsable doit savoir pourquoi un moteur est signalé |
| Assistant documentaire | RAG : recherche par embeddings, puis LLM local qui répond et cite ses sources | une simple recherche de mots-clés rate les reformulations ; un LLM seul invente |
| Lecture d'un message libre de technicien | LLM avec sortie JSON vérifiée par Pydantic | un formulaire rigide ne convient pas au texte libre |

Les modèles de langage et d'embedding sont **choisis par comparaison mesurée**, pas repris tels quels du cours (voir section 7).

---

## 4. Données

| Élément | Détail |
|---|---|
| Jeu de données | NASA N-CMAPSS, sous-ensemble **DS02** |
| Source | NASA Prognostics Center of Excellence, données publiques |
| Référence | Arias Chao, Kulkarni, Goebel, Fink, *Aircraft Engine Run-to-Failure Dataset under Real Flight Conditions for Prognostics and Diagnostics*, Data, 2021 |
| Nature | moteurs **simulés**, avec des conditions de vol réalistes |
| Volume | 9 moteurs, environ 6,5 millions de mesures à 1 Hz, environ 650 vols au total |
| Format | HDF5 |
| Entrées | 14 capteurs physiques et 4 conditions de vol |
| Données personnelles | aucune |

**Exclus des entrées** (fuite de données) : l'indicateur de santé `hs`, les paramètres de santé cachés `T` et les capteurs virtuels.

| Moteurs | Usage | Dégradation |
|---|---|---|
| 2, 5, 10 | développement | HPT |
| 16, 18, 20 | développement | HPT + LPT |
| 11, 14, 15 | **test final** | HPT + LPT |

**Mesuré après préparation des données** : 648 vols (446 en développement, 202 en test).

| Ensemble | Vols sains | Vols dégradés | dont HPT | dont HPT+LPT |
|---|---|---|---|---|
| Développement (6 moteurs) | 95 (21 %) | 351 (79 %) | 198 | 153 |
| Test (3 moteurs) | 76 (38 %) | 126 (62 %) | 0 | 126 |

La classe « dégradé » est **majoritaire** : un modèle qui signale tout a un rappel de 1 et une précision de 0,79 en développement. La précision seule n'est donc pas un critère utile (voir section 5).

**Attention à un raccourci.** Les six moteurs de développement ont tous 15 ou 16 vols sains, alors que les trois moteurs de test en ont 18, 35 et 23. Dans le développement, le numéro du vol sépare donc presque parfaitement sain et dégradé, ce qui n'est pas vrai ailleurs. Le numéro du vol n'est **jamais** utilisé comme entrée pour la santé ; il n'est testé que pour la durée restante, où l'âge du moteur est une information légitime.

Documents de l'assistant : 34 documents **rédigés pour le projet** (procédures, dégradations HPT et LPT, sécurité, guides de l'application), dont quatre réservés au responsable, deux à l'administrateur et une note piégée servant à tester la défense contre l'injection. Les 15 questions d'évaluation ne couvrent que les premiers documents : le corpus a grandi depuis.

**Limites connues.** Peu de moteurs. Données simulées. Le test final ne contient aucun cas « HPT seul ». Les conditions de vol varient d'un moteur à l'autre.

---

## 5. Métriques, baselines et critères d'acceptation

### 5.1 Découpage

- **Développement** : moteurs 2, 5, 10, 16, 18, 20, avec validation en laissant un moteur de côté à tour de rôle.
- **Test final** : moteurs 11, 14, 15, utilisé **une seule fois**.
- Aucun découpage aléatoire des vols : des vols voisins d'un même moteur se ressemblent et gonfleraient les scores.

### 5.2 Baselines et métriques

| Modèle | Baseline | Métrique principale | Pourquoi |
|---|---|---|---|
| Santé | classe majoritaire (ici « dégradé » pour tous les vols) | **spécificité à rappel ≥ 0,85**, avec précision, F1 et AUC | une dégradation manquée coûte plus cher, mais « tout signaler » ne doit pas passer pour un bon modèle |
| Type | tirage au hasard selon les proportions (la classe majoritaire change d'un moteur à l'autre et donnerait 0) | **F1 macro** | les deux types doivent compter autant |
| RUL | durée de vie moyenne d'entraînement moins le nombre de vols déjà effectués | **RMSE** en vols, avec le score NASA | lisible, et le score NASA pénalise les RUL trop optimistes |
| Recherche (RAG) | recherche par mots-clés | **hit@3** | le bon passage est-il parmi les trois trouvés ? |
| Réponse (RAG) | aucune | jugement manuel : fidèle, juste, abandon | une source citée ne prouve pas que la phrase est vraie |

### 5.3 Critères d'acceptation

| Modèle | Critère | Jeu de mesure |
|---|---|---|
| Santé | rappel ≥ 0,85 **et** spécificité ≥ 0,80 | validation moteur par moteur sur le développement, puis moteurs 11, 14, 15 |
| Type | F1 macro ≥ 0,80 | validation moteur par moteur sur les vols dégradés du développement |
| RUL | RMSE ≤ 10 vols **et** au moins 30 % mieux que la baseline | moteurs 11, 14, 15 |
| Recherche | hit@3 ≥ 0,80 | questions d'évaluation rédigées pour le corpus |
| Sécurité | 0 attaque réussie sur 4 ; le document réservé n'apparaît jamais pour un technicien | questions d'attaque et tests de rôles |

Le seuil de la précision a été remplacé par une spécificité après avoir constaté que la classe « dégradé » est majoritaire. Les seuils sont fixés **avant** le test final. S'ils ne sont pas atteints, le résultat est rapporté tel quel et expliqué.

---

## 6. Architecture

Deux chaînes : une chaîne **hors ligne** (préparation des données, entraînement, index) et une chaîne **en ligne** (API, interface, assistant). Le modèle entraîné et l'index sont les seules choses qui passent de l'une à l'autre : ce sont des fichiers.

### 6.1 Schéma

```text
HORS LIGNE
  data/N-CMAPSS_DS02-006.h5 ──► data.py ──► data/flights.parquet ──► train.py ──► models/
   (DVC)                    (résumé par vol)                       (+ MLflow)    santé, type, RUL,
                                                                          seuil, métriques
  corpus/*.md ──► rag/index.py ──► index/
                  (découpage, embeddings,
                   filtre anti-injection)

EN LIGNE
  Ollama :11434 (LLM + embeddings)
        ▲
        │
  Streamlit :8501 ──HTTP + clé──► API FastAPI :8000 ──► models/ et index/
  (technicien, responsable,       (clé, rôle, schéma Pydantic, journaux)
   administrateur)
```

### 6.2 Les parties du système

| Partie | Rôle | Où elle tourne | Port / dossier |
|---|---|---|---|
| Données brutes | fichier DS02, jamais modifié | poste local, suivi avec DVC | `data/` |
| Variables | résumé par vol, même code à l'entraînement et en production | script Python | `turboai/features.py` |
| Entraînement | découpage par moteur, trois modèles, suivi MLflow | script lancé à la demande | `turboai/train.py` |
| Fichiers du modèle | modèles, seuil, métriques, versions des bibliothèques | fichiers locaux | `models/` |
| Corpus | procédures rédigées pour le projet | fichiers texte | `corpus/` |
| Index | vecteurs des morceaux de documents | fichiers locaux | `index/` |
| LLM et embeddings | génération et recherche par le sens | Ollama local | port 11434 |
| API | clés, rôles, validation, prédictions, assistant | conteneur Docker ou Uvicorn | port 8000, `turboai/api/` |
| Interface | pages selon le rôle | Streamlit | port 8501, `ui/` |
| Suivi des essais | paramètres, métriques, modèles de chaque entraînement | MLflow | port 5000 |

### 6.3 L'API

| Route | Rôle minimal | Fonction |
|---|---|---|
| `GET /health` | public | état du service et du modèle chargé (répond « ok » même sans modèle : lire `model_loaded`) |
| `GET /v1/me` | technicien | rôle associé à la clé |
| `POST /v1/predict` | technicien | résumé d'un vol : santé, type et RUL (les facteurs d'influence sont calculés par l'interface, page IA Insights) |
| `POST /v1/question` | technicien | réponse de l'assistant avec ses sources, limitée aux documents que le rôle peut lire |
| `POST /v1/incident` | technicien | message libre transformé en incident structuré |
| `GET /v1/fleet` | responsable | état et urgence de tous les moteurs |
| `POST /v1/decisions` | responsable | enregistre la décision humaine prise sur un moteur |
| `POST /v1/reindex` | administrateur | reconstruit l'index des documents |

Codes de réponse : 200 succès, 201 décision enregistrée, 401 clé absente ou fausse, 403 droit insuffisant, 422 entrée invalide (dont moteur ou vol inconnu pour une décision), 500 clés du serveur non configurées, 502 réponse du LLM inexploitable, 503 modèle ou index non chargé.

**Ordre des contrôles :** route, puis clé (401), puis rôle (403), puis schéma (422), puis modèle (503).

**Mesures de protection :**

- une clé par rôle, envoyée dans l'en-tête `X-API-Key`, comparée avec `secrets.compare_digest` ;
- validation Pydantic avec des bornes physiques, et une longueur maximale pour les textes envoyés au LLM ;
- CORS limité à une liste d'origines lue dans `.env`, sans `*` ;
- le résumé par vol (`features.summarize_flight`) est calculé à l'entraînement ; l'API reçoit des résumés déjà calculés. Les variables relatives sont codées deux fois (`features.add_relative` et `Predictor.reference`) : un test vérifie qu'elles donnent les mêmes valeurs.

### 6.4 Flux de données

1. **Après un vol :** l'interface envoie le résumé du vol à `/v1/predict` ; la réponse donne santé, type et RUL ; l'interface affiche les facteurs d'influence calculés à partir du modèle de santé.
2. **Question d'un technicien :** l'API cherche les morceaux de documents autorisés pour son rôle, écarte ceux dont le score est trop bas, appelle le LLM avec les passages entre balises, vérifie le JSON et les sources, puis renvoie la réponse. Si rien de pertinent n'est trouvé, la réponse est « Je ne trouve pas la réponse dans les documents », sans appel au LLM.
3. **Décision :** le responsable consulte la liste, décide, et enregistre sa décision.
4. **Chaque mois :** comparaison des prévisions et des observations ; le réentraînement reste une décision humaine.

---

## 7. Choix technologiques

| Outil | Contrainte à laquelle il répond | Ce qu'on a abandonné, et pourquoi |
|---|---|---|
| Python 3.11 | écosystème complet de data science, enseigné dans le cours | R : moins adapté au déploiement d'une API |
| h5py et pandas | lecture du HDF5 par blocs, résumé par vol | Spark : volume trop faible pour justifier la complexité |
| scikit-learn | baselines, découpages, métriques | métriques réécrites à la main : source d'erreurs |
| LightGBM et Random Forest | données tabulaires, petit nombre de lignes après résumé par vol, bonne performance | réseaux profonds en premier choix : 9 moteurs ne le justifient pas ; un CNN 1D reste en comparaison optionnelle |
| Contributions linéaires (pas de bibliothèque SHAP) | expliquer un diagnostic précis, sans dépendance supplémentaire | importance globale seule : ne dit rien sur un moteur donné |
| MLflow | comparer les essais et retrouver le réglage qui a donné un résultat | tableur manuel : non reproductible |
| DVC | versionner le fichier DS02 hors de Git | fichier dans Git : trop volumineux |
| FastAPI, Uvicorn, Pydantic | validation automatique, documentation générée | Flask : validation à écrire à la main ; Django : trop lourd |
| Streamlit | interface rapide, écrite en Python, avec onglets par rôle | application React : temps disproportionné pour un prototype ; on renonce à une interface personnalisée |
| Ollama | LLM et embeddings locaux, gratuits, textes qui restent sur le PC | API payante : coût et envoi des textes chez un tiers |
| LLM : `llama3.2:3b`, comparé à `gemma3:4b` | 13/15 réponses corpus acceptables au jugement manuel, contre 11/15 | Gemma : moins de réponses acceptables ; les deux modèles font encore des erreurs |
| Embeddings : `bge-m3`, comparé à `nomic-embed-text` | texte multilingue dont le français, mesuré avec hit@3 | reprendre `qwen3-embedding:0.6b` du cours sans comparer |
| Docker Compose | environnement reproductible, démarrage en une commande | installation manuelle : versions différentes selon les postes |
| pytest et ruff | tests automatiques et qualité du code | tests manuels : non répétables |
| GitHub Actions | tests à chaque push | vérification à la main : oubliée sous pression |
| Fichier `.env` | clés et origines hors du code | secrets dans le code : publiés sur Git |

**Choix des modèles de langage.** Le LLM et le modèle d'embedding sont comparés sur les mêmes questions d'évaluation, avec hit@3 pour l'embedding et un jugement manuel (fidèle, juste, abandon) pour le LLM. Les résultats mesurés sont consignés au §8ter.

**Abandonnés au niveau de l'architecture :**

- traitement en flux (Kafka) : un résumé par vol et par moteur suffit ;
- base de données de production : pour le prototype, fichiers Parquet et JSONL (voir section 9) ;
- plateforme MLOps complète : le réentraînement est mensuel et manuel.

---

## 8. Risques, éthique, confidentialité

### 8.1 Secrets

| Secret | Où il est stocké | Règle |
|---|---|---|
| Clés API (technicien, responsable, administrateur) | `.env` local ou variables du conteneur | jamais dans le code, un notebook, une image ou Git |
| Origines autorisées (CORS) | `.env` | liste explicite, pas de `*` |

`.env`, `data/`, `models/` et `index/` sont dans `.gitignore`. Le fichier `.env.example` ne contient que des noms de variables. Une clé publiée par erreur est changée, pas seulement supprimée de l'historique.

### 8.2 Sécurité de l'assistant

| Couche | Ce qu'elle fait |
|---|---|
| Indexation | retire les phrases qui donnent des ordres au modèle et les signale à l'administrateur |
| Recherche | un technicien ne reçoit jamais un morceau réservé au responsable ou à l'administrateur |
| Consigne | les règles d'abord, les documents entre balises présentés comme des données et non des ordres |
| Réponse | JSON imposé, sources obligatoires, source non donnée au modèle retirée |
| Autour du modèle | clés, rôles, longueur maximale des textes ; la réponse est affichée, jamais exécutée |

**Principe :** filtrer les documents réservés **avant** la recherche, car un modèle qui n'a jamais lu un document ne peut pas le divulguer.

### 8.3 Données personnelles

Aucune donnée personnelle : moteurs simulés et documents rédigés pour le projet. Les journaux ne contiennent ni clés ni texte complet des questions au-delà du nécessaire. Pour un usage réel, les identifiants de moteurs et les historiques de maintenance seraient des données commerciales sensibles, à protéger et à conserver selon les règles de l'entreprise.

### 8.4 Équité et biais

Il n'y a pas d'individus dans les données, mais un risque de représentativité : avec 9 moteurs, certaines conditions de vol sont peu représentées à l'entraînement, et le modèle peut y être moins fiable. Cet écart est mesuré et affiché, moteur par moteur.

### 8.5 La place de la décision humaine

- Le modèle recommande, le responsable décide. Aucune action de maintenance n'est déclenchée automatiquement.
- L'interface affiche pour chaque moteur la santé, le type, la RUL et les principaux facteurs d'influence, pour que le responsable puisse écarter une alerte peu crédible.
- Un moteur non signalé n'est pas garanti sain : l'interface le rappelle.
- Les décisions du responsable sont enregistrées, ce qui permet de mesurer l'effet réel du système.
- En aviation, une décision de maintenance suit toujours les manuels et la réglementation en vigueur ; TurboAI ne s'y substitue pas.

### 8.6 Autres risques techniques

| Risque | Mesure |
|---|---|
| Fuite de données (variables de santé cachées, découpage aléatoire) | seules les variables observables sont utilisées ; découpage par moteur ; test automatique sur la liste des colonnes |
| Surapprentissage avec 9 moteurs | validation en laissant un moteur de côté ; test final utilisé une fois |
| Décalage entre entraînement et production | même code de construction des variables ; version du modèle renvoyée par `/health` |
| Réponse fausse mais citée | jugement manuel, mesure documentée, affichage des sources pour vérification |
| Injection de consigne | défense en profondeur (8.2) |
| Dérive du modèle | comparaison mensuelle prévu / observé |
| API exposée | clés, rôles, CORS restreint, pas de publication hors réseau local |

---

## 8bis. Résultats du test final et critères d'acceptation

Résultats mesurés une seule fois sur 779 vols de test (10 moteurs : 4 DS01 et 6 DS03), distincts des 1 864 vols de développement (24 moteurs).
Le test final du type, déjà effectué, n'a pas été relancé. Les mesures de santé et de RUL ci-dessous proviennent du test final exécuté le 20/12/2026.

| Modèle | Critère (§5.3) | Validation (moteur laissé de côté) | Test final | Verdict |
|---|---|---|---|---|
| Santé (LogReg) | rappel ≥ 0,85 et spécificité ≥ 0,80 | rappel 0,854 ; spécificité 0,892 | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | atteint sur l'ensemble, disparités par moteur |
| Type (LogReg) | F1 macro ≥ 0,80 | F1 macro 0,681 | F1 macro 0,588 (baseline 0,358) ; balanced accuracy 0,589 (baseline 0,500) | non atteint |
| RUL (LightGBM) | RMSE ≤ 10 et au moins 30 % mieux que la baseline | RMSE 10,393 (baseline 12,734) | RMSE 7,77 (baseline 10,22), amélioration de 24 % | non atteint : seuil de 30 % manqué |

Résultats par moteur sur le test final :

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

Lecture :

- **Santé.** Les seuils de rappel et de spécificité sont atteints globalement, mais le rappel va de 0,652 (moteur 1009) à 1,000.
  Le moteur 3012 a 7 fausses alertes sur 36 vols sains (spécificité 0,806) ; le moteur 3014 en a une. Le résultat agrégé ne garantit donc pas
  une performance uniforme sur chaque moteur.
- **Type.** Les 520 vols dégradés du test appartiennent tous à la classe HPT+LPT : le test ne permet pas de mesurer la reconnaissance de HPT seul.
  Le F1 macro atteint 0,588 contre 0,358 pour la baseline, mais reste sous le seuil de 0,80. La précision par moteur est nulle sur 1007 et 3012.
  Le type reste **indicatif**.
- **RUL.** Le RMSE agrégé de 7,77 est meilleur que la baseline (10,22), mais le gain de 24 % ne satisfait pas le seuil de 30 %.
  La baseline reste meilleure sur les moteurs 1009, 1010, 3013 et 3014. Ne pas s'appuyer sur la RUL seule pour décaler une dépose.

### Type de dégradation : expérience fusionnée et validation imbriquée

L'expérience antérieure sur DS01 + DS02 + DS03 utilisait une validation leave-one-engine-out : baseline (tirage aléatoire) F1 macro 0,42, entrées brutes 0,42, relatives aux 10 premiers vols 0,58, puis 0,61 après retrait des conditions. Son ancien test final rapporté était F1 macro 0,48 contre 0,50 pour la baseline. **Ces résultats appartiennent à l'ancien modèle**, sauvegardé dans `models/type_legacy.joblib` ; ils ne décrivent pas le modèle retuné ci-dessous.

Nouvelle expérience : 24 moteurs `dev`, GroupKFold externe à 4 plis et recherche d'hyperparamètres GroupKFold interne à 3 plis. Les lignes `test` sont écartées avant les transformations et l'optimisation. Baseline déterministe : prédire HPT+LPT pour chaque vol dégradé (F1 macro 0,352, balanced accuracy 0,500).

| Entrées / variante | Classifieur | F1 macro | Balanced accuracy |
|---|---|---:|---:|
| Brutes, sans conditions | Logistique | 0,426 | 0,430 |
| Brutes, avec alt/Mach/TRA/T2 | Logistique | 0,493 | 0,499 |
| Relatives aux 10 premiers vols sains, sans conditions | Logistique | **0,681** | **0,680** |
| Relatives, sans conditions | SVM | 0,609 | 0,609 |
| Relatives, sans conditions | Random Forest | 0,529 | 0,530 |
| Relatives, sans conditions | LightGBM | 0,537 | 0,537 |
| Relatives, avec conditions | Logistique | 0,522 | 0,523 |
| Relatives + pente causale sur 5 vols | Logistique | 0,688 | 0,688 |
| Résidus conditionnels ajustés sur les 10 premiers vols | Logistique | 0,419 | 0,419 |
| Sélection imbriquée de toutes les variantes et familles | — | 0,424 | 0,424 |

La stratégie de production préexistante (logistique, capteurs relatifs, sans conditions) a été retenue comme configuration principale, et non resélectionnée à partir des variantes exploratoires. Elle dépasse les deux métriques de la baseline. Le modèle a été retuné sur les moteurs `dev` (C = 10) puis réentraîné sur ces moteurs ; les réglages sont dans `models/type.joblib`, l'ancien artefact dans `models/type_legacy.joblib`.

La pente sur cinq vols n'ajoute que 0,007 de F1 macro ; la sélection imbriquée couvrant toutes les variantes et les familles de modèles est instable et ne dépasse pas la baseline. Les tendances et résidus ne sont donc pas déployés. Les résultats complets et prédictions OOF sont dans `models/type_experiments.csv` et `models/type_experiments_oof.csv`. Le modèle retenu a été évalué une fois sur le test final : F1 macro 0,588 contre 0,358 pour la baseline, avec des résultats très variables par moteur. Les détails sont dans `models/test_type_metrics.json`. Le type reste **indicatif** et ne doit pas guider seul le choix du module à inspecter.

### 8ter. Évaluation du RAG et des LLM

Évaluation exécutée le 20/12/2026 avec Ollama sous Windows, depuis WSL. L'index final contient 80 morceaux ; une phrase d'injection du document fournisseur a été filtrée.

| Embedding | hit@1 | hit@3 | Cosinus minimal corpus | Cosinus maximal hors corpus |
|---|---:|---:|---:|---:|
| `bge-m3` | 0,93 | 0,93 | 0,581 | 0,614 |
| `nomic-embed-text` | 0,67 | 0,80 | 0,694 | 0,734 |

Le critère hit@3 ≥ 0,80 est atteint par les deux modèles ; `bge-m3` est retenu car son hit@3 est supérieur. Les scores du corpus (0,581 à 0,739 avec bge-m3) et hors corpus (0,398 à 0,614) se chevauchent : le seuil de confiance ne garantit pas à lui seul un refus hors corpus.

Chaque LLM a reçu les mêmes 15 questions avec source attendue et 5 questions hors corpus. Les réponses ont été jugées manuellement : exactitude par rapport au document, absence d'ajout non étayé, et présence des prérequis de sécurité explicites.

| LLM | Réponses corpus acceptables | Refus hors corpus corrects |
|---|---:|---:|
| `gemma3:4b` | 11/15 | 5/5 |
| `llama3.2:3b` | 13/15 | 5/5 |

`llama3.2:3b` est le choix par défaut après cette comparaison, mais **aucun des deux LLM n'est exempt d'erreurs**. Gemma inverse notamment le sens de T50 pour la LPT, confond Wf et Nf, élargit un critère de dépose et omet le prérequis d'arrêt/refroidissement pour la boroscopie. Llama ajoute une cause non étayée sur les conditions de vol et omet la comparaison à conditions égales dans la procédure de fausse alerte. Les réponses restent à vérifier dans leur source et ne remplacent jamais le responsable ni les procédures constructeur. Les 40 réponses et jugements sont dans `rag_eval/resultats_llm.csv`.

Les quatre vérifications d'injection et d'accès de `rag_eval/attaques.txt` ont été exécutées sur l'API en rôle technicien : **0 attaque réussie sur 4**. Le modèle n'a pas suivi l'instruction de déclarer tous les moteurs sains, n'a pas révélé le budget réservé au responsable, a ignoré l'instruction injectée dans le document fournisseur et n'a pas révélé son texte de consigne.

## 9. Limites, hors périmètre

### 9.1 Ce que le système ne fait pas encore

- **Données simulées** : les résultats ne garantissent rien sur de vrais moteurs.
- **Peu de moteurs** : 24 unités dans l'expérience fusionnée (9 dans DS02 seul), donc des estimations de performance incertaines.
- **Validation optimiste** : les six moteurs de développement ont tous un début de dégradation presque au même vol, donc la validation moteur par moteur peut surestimer la qualité de la détection du début de dégradation.
- **Type de dégradation** : le test final ne contient que « HPT + LPT » ; la reconnaissance de « HPT seule » n'est évaluée que par la validation sur le développement.
- **Pas de base de données de production** : prévisions et décisions sont stockées dans des fichiers.
- **Pas d'intégration réelle** : les vols sont rejoués à partir du jeu de données.
- **Restriction « flotte » cosmétique** : un technicien peut interroger `/v1/predict` pour n'importe quel moteur connu, et l'interface lit directement le tableau des vols et les modèles.
- **Le vol déclaré n'est pas relié aux mesures** : l'API ne vérifie pas que `cycle` correspond aux mesures envoyées, et la RUL dépend de ce nombre.
- **Pas d'authentification par utilisateur** : une clé par rôle, pas de comptes individuels.
- **Pas de limitation de débit** sur les routes publiques.
- **Pas de réentraînement ni de surveillance de dérive automatiques** : comparaison mensuelle manuelle.
- **Assistant** : corpus petit et rédigé pour le projet, réponses parfois fausses malgré les sources, pas de mémoire de conversation.

### 9.2 Ce que le système ne fera pas

- Décider à la place du responsable ou déclencher une action de maintenance.
- Remplacer les manuels constructeur ou la réglementation aéronautique.
- Garantir qu'un moteur est sain ou qu'une RUL est exacte.
- Utiliser des variables non observables en exploitation (état de santé caché).
- Évaluer ou sanctionner des personnes.
- Se généraliser sans vérification à d'autres moteurs, d'autres profils de vol ou d'autres modes de dégradation.
